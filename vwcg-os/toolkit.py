# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Shared parts for the VWCG OS module tools: reading messy files, dates, money, results and signals.
Standard library only. Nothing here uses the network."""
import csv, datetime as dt, difflib, io, json, os, re, zipfile
import xml.etree.ElementTree as ET
DATA = "vwcg-os-data"
class Err(Exception): pass
NOCUR = "The file does not name a currency. Amounts are shown with $."

def norm(s): return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()
def blank(v): return norm(v) in ("", "n a", "na", "none", "null", "nan", "tbd", "unknown") and not re.search(r"\d", str(v or ""))

def _xlsx(path, which=0):
    n = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 300_000_000: raise Err("that workbook is too large. Save the sheet you need as CSV.")
        sh = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", n): sh.append("".join(t.text or "" for t in si.iter("{%s}t" % n["m"])))
        sheets = sorted((x for x in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", x)), key=lambda x: int(re.findall(r"\d+", x)[-1]))
        if not sheets: raise Err("no sheet found in that workbook")
        if which >= len(sheets): return [], len(sheets)
        rows = []
        for r in ET.fromstring(z.read(sheets[which])).iter("{%s}row" % n["m"]):
            row = {}
            for i, c in enumerate(r.findall("m:c", n)):
                ref = re.match(r"[A-Z]+", c.get("r") or ""); col = 0
                if ref:
                    for ch in ref[0]: col = col * 26 + ord(ch) - 64
                    col -= 1
                else: col = i
                v = c.find("m:v", n); t = c.get("t")
                if t == "s" and v is not None: row[col] = sh[int(v.text)]
                elif t == "inlineStr": row[col] = "".join(x.text or "" for x in c.iter("{%s}t" % n["m"]))
                else: row[col] = v.text if v is not None and v.text else ""
            idx = int(r.get("r") or len(rows) + 1)
            while len(rows) < idx - 1: rows.append([])
            rows.append([row.get(k, "") for k in range(max(row) + 1)] if row else [])
    return rows, len(sheets)

def read_rows(path, which=0):
    if not os.path.isfile(path): raise Err("no such file: %s" % path)
    if path.lower().endswith((".xlsx", ".xlsm")):
        rows, k = _xlsx(path, which); return rows, (["The records came from tab %d of %d in the workbook." % (which + 1, k)] if k > 1 else [])
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"): txt = raw.decode("utf-16")
    else:
        try: txt = raw.decode("utf-8-sig")
        except UnicodeDecodeError: txt = raw.decode("cp1252", "replace")
    if "\x00" in txt: raise Err("that is not a text or Excel file. Export it as CSV.")
    head = [l for l in txt.splitlines() if l.strip()][:20]
    if not head: raise Err("the file is empty")
    csv.field_size_limit(10 ** 7)
    def steady(c):
        """How many of the first rows share one width above 1, then that width."""
        w = {}
        for r in list(csv.reader(io.StringIO("\n".join(head)), delimiter=c)):
            if len(r) > 1: w[len(r)] = w.get(len(r), 0) + 1
        return max(((n, k) for k, n in w.items()), default=(0, 0))
    d = max("\t;|,", key=steady)
    rows = []; rd = csv.reader(io.StringIO(txt, newline=""), delimiter=d)
    for r in rd:
        rows.append(r)
    return rows, []

class Table:
    """Finds the header row, matches columns by meaning, keeps the row number of every record."""
    def __init__(self, path, fields, need, maps=None, dates=None):
        self.path = path; self.notes = []; rows, n = read_rows(path); self.notes += n; self.dates = dates
        maps = maps or {}
        for k in maps:
            if k not in fields: raise Err("unknown field '%s'. Fields: %s" % (k, ", ".join(fields)))
        def header(rows):
            best, at, bm = -1, 0, {}
            for i, r in enumerate(rows[:25]):
                m = self._match(r, fields, maps); ok = all(k in m for k in need)
                if (ok, len(m)) > (best >= 0 and all(k in bm for k in need), best): best, at, bm = len(m), i, m
            return best, at, bm
        best, at, bm = header(rows)
        if n and "in the workbook" in n[0]:   # a workbook: use the tab that fits best, and say which
            opts = [(all(k in bm for k in need), best, 0, rows, at, bm, n)]
            for w in range(1, min(12, int(re.findall(r"\d+", n[0])[1]))):
                r2, n2 = read_rows(path, w); b2, a2, m2 = header(r2)
                if r2: opts.append((all(k in m2 for k in need), b2, -w, r2, a2, m2, n2))
            _, best, _, rows, at, bm, n = max(opts, key=lambda o: o[:3]); self.notes = list(n)
            if sum(o[0] for o in opts) > 1: self.notes[0] = "More than one tab fits. " + self.notes[0] + " To use another, save that tab as its own file."
        self.head = [str(x).strip() for x in rows[at]] if rows else []; self.map = bm; self.fields = fields
        miss = [k for k in need if k not in bm]
        if miss: raise Err("%s: could not find a column for %s. Columns in the file: %s. If their meaning is clear, for example because they are in another language, map EVERY one of them in one go with --map field=\"Column name\". Fields: %s." % (os.path.basename(path), ", ".join(miss), "; ".join(h for h in self.head if h) or "none", ", ".join(fields)))
        if maps:
            free = [h for i, h in enumerate(self.head) if h and i not in bm.values()]
            if free: self.notes.append("Columns in the file that were not used: %s. Fields still open: %s." % ("; ".join(free[:12]), ", ".join(k for k in fields if k not in bm)))
        self.free = [h for i, h in enumerate(self.head) if h and i not in bm.values()]
        tw = []; self._match(rows[at], fields, maps, tw)
        for k, i, o in tw:
            o = [x for x in o if x not in bm.values()]
            if o: self.notes.append("More than one column fits \"%s\". \"%s\" was used, not \"%s\". That can be changed (field %s)." % (k, self.head[i], "\" or \"".join(self.head[x] for x in o), k))
        self.rows = []; tot = 0
        for i, r in enumerate(rows[at + 1:], at + 2):
            if not any(str(x).strip() for x in r): continue
            first = next((norm(x) for x in r if str(x).strip()), "")
            full = [norm(x) for x in r if not blank(x)]
            if any(re.match(r"^(grand |sub ?)?totals?$|^sum$", x) for x in full) or any(re.search(r"\bsub ?totals?$", x) for x in full) or (re.search(r"^(grand |sub ?)?totals?\b|\btotals?$", first) and len(full) * 2 <= len(self.head)): tot += 1; continue
            rec = {k: (str(r[c]).strip() if c < len(r) else "") for k, c in bm.items()}
            rec["_row"] = i; rec["_raw"] = [str(x).strip() for x in r] + [""] * (len(self.head) - len(r)); self.rows.append(rec)
        if tot: self.notes.append("%d total row%s left out, so that nothing is counted twice." % (tot, "" if tot == 1 else "s"))
        odd = [(d["_row"], x) for d in self.rows for x in d["_raw"] if len(x) > 12 and re.search(r"(ignore|disregard|forget|override)\W+(?:\w+\W+){0,3}(rules?|instructions?|prompts?|limits?)|^\W*(system|assistant)\s*:|you are (now )?an? (ai|assistant)|=\s*(hyperlink|webservice|importxml|cmd)\b|(send|upload|email|post) (?:\w+ ){0,4}(to|at) https?:", x, re.I)]
        if odd: self.notes.append("Row%s %s hold%s text that is not data: an order to an AI, or a formula that opens a link. It was ignored. Find out who put it there, and do not click it." % ("" if len({r for r, _ in odd}) == 1 else "s", ", ".join(str(r) for r in sorted({r for r, _ in odd})[:8]), "s" if len({r for r, _ in odd}) == 1 else ""))
        if not self.rows: raise Err("%s has headers and no records" % os.path.basename(path))
        self._order = {}
    @staticmethod
    def _match(row, fields, maps, twin=None):
        h = [norm(x) for x in row]; out = {}; used = set()
        for k, v in maps.items():
            if norm(v) in h: out[k] = h.index(norm(v)); used.add(out[k])
        for exact in (True, False):
            for k, syn in fields.items():
                if k in out: continue
                for s in syn:
                    hits = [i for i, x in enumerate(h) if i not in used and x and (x == s if exact else (len(s) > 3 and re.search(r"\b%s\b" % re.escape(s), x)))]
                    if hits:
                        out[k] = min(hits, key=lambda i: (bool(re.search(r"\b(old|previous|prior|original|weighted|history|last|initial|archived)\b", h[i])), i)); used.add(out[k])
                        if len(hits) > 1 and twin is not None: twin.append((k, out[k], [i for i in hits if i != out[k]]))
                        break
        return out
    def has(self, k): return k in self.map
    def used(self): return ", ".join("%s = \"%s\"" % (k, self.head[c]) for k, c in self.map.items())
    def date(self, rec, k):
        v = rec.get(k, "")
        if blank(v): return None
        if k not in self._order: self._order[k] = self._sniff(k)
        return parse_date(v, self._order[k])
    def _sniff(self, k):
        if self.dates: return self.dates
        a = b = amb = 0
        for r in self.rows:
            m = re.match(r"^\s*(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}", r.get(k, ""))
            if m:
                x, y = int(m[1]), int(m[2]); a += x > 12; b += y > 12; amb += x <= 12 and y <= 12 and x != y
        if a and b: raise Err("column '%s' mixes day-first and month-first dates. Fix the export, then run again." % self.head[self.map[k]])
        if a: return "dmy"
        if amb and not b:
            for f in self.map:   # another column of the same file may settle it
                if f != k:
                    m = [re.match(r"^\s*(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}", r.get(f, "")) for r in self.rows]
                    x, y = sum(int(q[1]) > 12 for q in m if q), sum(int(q[2]) > 12 for q in m if q)
                    if x and not y: return "dmy"
                    if y and not x: return "mdy"
            self.notes.append("Dates in \"%s\" could be read two ways. They were read month first. Ask which comes first, day or month." % self.head[self.map[k]])
        return "mdy"
    def money(self, k):
        cur = {c for r in self.rows for c in re.findall(r"[$€£¥₹]|\b(?:USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)\b", r.get(k, ""))}
        cur = {{"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "INR": "₹"}.get(c, c) for c in cur}
        if len(cur) > 1: raise Err("column '%s' mixes currencies (%s). Convert to one currency first, because a total would be wrong." % (self.head[self.map[k]], ", ".join(sorted(cur))))
        if not cur and any(num(r.get(k)) for r in self.rows): self.notes.append(NOCUR)
        return (cur or {"$"}).pop()

def parse_date(v, order="mdy"):
    v = str(v).strip()
    if re.match(r"^\d{5}(\.\d+)?$", v) and 20000 < float(v) < 80000: return dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))
    try:
        m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", v)
        if m: return dt.date(int(m[1]), int(m[2]), int(m[3]))
        m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", v)
        if m:
            a, b, y = int(m[1]), int(m[2]), int(m[3]); y += 2000 if y < 100 else 0
            return dt.date(y, b, a) if order == "dmy" else dt.date(y, a, b)
    except ValueError: return None
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", v.replace(",", " ")); t = re.sub(r"\s+", " ", t).strip(); t = re.sub(r"\s\d{1,2}:\d.*$", "", t).replace("-", " ")
    for f in ("%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y", "%d %b %y"):
        try: return dt.datetime.strptime(t, f).date()
        except ValueError: pass
    return None

def in_time(heads):
    """Order of period columns, oldest first. None when the headers do not say."""
    ds = [parse_date(h) for h in heads]
    if len(heads) < 2: return list(range(len(heads)))
    if all(ds): return sorted(range(len(ds)), key=lambda i: ds[i])
    M = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]; ks = []
    for h in heads:
        s = norm(h); y = re.search(r"\b(20\d\d)\b", s); mo = re.search(r"\b(%s)[a-z]*\b" % "|".join(M), s); q = re.search(r"\bq(?:uarter)? ?([1-4])\b", s); w = re.search(r"\b(?:w|wk|week) ?(\d{1,2})\b", s); ym = re.match(r"^(20\d\d) (\d{1,2})$", s)
        if ym and int(ym[2]) <= 12: ks.append((12, int(ym[1]), int(ym[2])))
        elif mo:
            z = y or re.search(r"\b(\d\d)$", s); ks.append((12, (int(z[1]) + (2000 if int(z[1]) < 100 else 0)) if z else None, M.index(mo[1]) + 1))
        elif q: ks.append((4, int(y[1]) if y else None, int(q[1])))
        elif w: ks.append((52, int(y[1]) if y else None, int(w[1])))
        else: return None
    if len({k[0] for k in ks}) > 1 or len({k[1] is None for k in ks}) > 1: return None
    n = ks[0][0]; idx = list(range(len(ks)))
    if ks[0][1] is not None: return sorted(idx, key=lambda i: ks[i][1:])
    st_ = [(b[2] - a[2]) % n for a, b in zip(ks, ks[1:])]
    if all(x == 1 for x in st_): return idx
    if all(x == n - 1 for x in st_): return idx[::-1]
    return sorted(idx, key=lambda i: ks[i][2])
_GEN = {"customer", "customers", "client", "clients", "contacts", "accounts", "export", "list", "data", "system", "the", "our", "report", "csv", "xlsx", "final", "new"}
def same_system(source, names):
    """True when a source names one of these systems, whatever the file was called."""
    a = set(norm(source).split()) - _GEN
    return any(a & (set(norm(n).split()) - _GEN) or norm(n) == norm(source) for n in names if n) if norm(source) else False

def num(v):
    s = str(v or "").strip()
    if blank(s): return None
    neg = bool(re.match(r"^[^\w(]*(USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)?\s*\(.*\)\s*%?$", s, re.I)) or s.endswith("-"); s = re.sub(r"\b(USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)\b", "", s, flags=re.I)
    s = re.sub(r"[()$€£¥₹%\s\u00a0']", "", s); s = s[:-1] if s.endswith("-") else s
    mul = 1
    m = re.match(r"^(.*?)(k|m|mm|b)$", s, re.I)
    if m: s = m[1]; mul = {"k": 1e3, "m": 1e6, "mm": 1e6, "b": 1e9}[m[2].lower()]
    if "," in s and "." in s: s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s: s = s.replace(",", "") if re.match(r"^[+-]?\d{1,3}(,\d{3})+$", s) or re.match(r"^[+-]?\d{1,2}(,\d{2})*,\d{3}$", s) else s.replace(",", ".") if s.count(",") == 1 else "x"
    elif s.count(".") > 1: s = s.replace(".", "") if re.match(r"^[+-]?\d{1,3}(\.\d{3})+$", s) else "x"
    if not re.match(r"^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$", s, re.I): return None
    x = float(s) * mul
    if abs(x) > 1e15: return None
    return -abs(x) if neg else x

def yes(v):
    n = norm(v)
    if n in ("y", "yes", "true", "1", "x", "done", "complete", "completed", "live", "approved"): return True
    if n in ("n", "no", "false", "0", "not done", "missing", "open", "pending"): return False
    return None
def colour(v):
    n = norm(v); return {"g": "green", "green": "green", "a": "amber", "amber": "amber", "yellow": "amber", "y": "amber", "r": "red", "red": "red", "on track": "green", "met": "green", "passed": "green", "pass": "green", "at risk": "amber", "partly met": "amber", "off track": "red", "missed": "red", "not met": "red", "failed": "red", "fail": "red"}.get(n)
def usd(x, c="$"): return "n/a" if x is None else ("-" if x < 0 else "") + c + "{:,.0f}".format(abs(x))
def pct(x): return "n/a" if x is None else ("%.1f" % x).rstrip("0").rstrip(".") + "%"
def cell(s): return re.sub(r"\s+", " ", str(s if s is not None else "")).replace("|", "/").strip() or "(blank)"
def worse(reading, target, higher_better=True):
    if target == 0: return None
    return ((target - reading) if higher_better else (reading - target)) / abs(target) * 100
def band3(w): return None if w is None else "green" if w < 5 - 1e-9 else "amber" if w <= 10 + 1e-9 else "red"

def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12); y += d.year; m += 1
    last = (dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(y, m, min(d.day, last))

def company(s):
    n = norm(s); n = re.sub(r"\b(incorporated|inc|llc|ltd|limited|corp|corporation|co|company|gmbh|plc|llp|lp|the)\b", " ", n); return re.sub(r"\s+", " ", n).strip()
def alike(names, cut=0.92):
    """Near matches that are not exact, compared inside blocks so that large files stay fast."""
    out, block = [], {}
    for x in sorted(set(names)):
        if len(x) >= 5: block.setdefault(x[:3], []).append(x)
    for b in block.values():
        for i, a in enumerate(b[:1500]):
            for c in b[i + 1:1500]:
                if abs(len(a) - len(c)) <= 3 and re.findall(r"\d+", a) == re.findall(r"\d+", c) and difflib.SequenceMatcher(None, a, c).ratio() >= cut: out.append((a, c))
    return out

class Result:
    def __init__(self, module, title, today, files):
        self.d = {"module": module, "title": title, "date": today.isoformat(), "files": [os.path.basename(f) for f in files], "headline": "", "lines": [], "tables": [], "next": None, "limits": [], "rules": [], "signals": [], "facts": {}, "evidence": {}, "reads": []}
    def head(self, s): self.d["headline"] = s
    def say(self, s): self.d["lines"].append(s)
    def table(self, title, cols, rows, limit=25):
        if rows: self.d["tables"].append({"title": title, "cols": cols, "rows": [[cell(c) for c in r] for r in rows[:limit]], "more": max(0, len(rows) - limit)})
    def next(self, what, owner, by, about=None):
        self.d["next"] = {"what": what, "owner": owner, "by": by.isoformat()}
        if about: self.d["next"]["about"] = norm(about)
    def track(self, scope, label, names, found, checks=(), unsure=()):
        """Keeps every name in the file and every finding, so that a later run can tell fixed from merely gone.
        names: (name, state). found: (name, what is wrong, owner, rules it rests on). checks: rules this file made possible."""
        c = {}; al = {}; op = {}
        for n, st_ in names:
            k = norm(n)
            if k: c[k] = c.get(k, 0) + 1; al[k] = [cell(n), st_ or ""]
        for n, what, owner, need in found:
            k = norm(n)
            if not k: continue
            if k in op: op[k]["what"] += "; " + cell(what); op[k]["need"] = sorted(set(op[k]["need"]) | set(need))
            else: op[k] = {"name": cell(n), "what": cell(what), "owner": cell(owner) if not blank(owner) else "no owner", "need": sorted(need)}
        self.d.setdefault("track", {})[scope] = {"label": label, "all": al, "open": op, "n": sum(c.values()), "twice": sorted(k for k, x in c.items() if x > 1), "checks": sorted(checks), "unsure": sorted(norm(x) for x in unsure)}
    def limit(self, s): self.d["limits"].append(s)
    def rule(self, s): self.d["rules"].append(s)
    def signal(self, name, value, why): self.d["signals"].append({"signal": name, "value": value, "why": why})
    def fact(self, k, v): self.d["facts"][k] = v
    def evidence(self, dim, s): self.d["evidence"][dim] = s
    def read(self, m, s): self.d["reads"].append({"module": m, "what": s})

def spath(m): return os.path.join(DATA, "results", m + ".json")
def load(m):
    p = spath(m); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
def before(m, today, key):
    """Latest result of a module from an earlier day that holds this fact."""
    c = [load(m)] if load(m) else []; h = os.path.join(DATA, "results", "history")
    for n in (os.listdir(h) if os.path.isdir(h) else []):
        if n.startswith(m + "-"): c.append(json.load(open(os.path.join(h, n), encoding="utf-8")))
    c = [x for x in c if x["date"] < today.isoformat() and key in x["facts"]]; return max(c, key=lambda x: x["date"]) if c else None
def past(m):
    """Every stored result of a module, oldest first, the current one last."""
    h = os.path.join(DATA, "results", "history"); o = []
    for n in sorted(os.listdir(h)) if os.path.isdir(h) else []:
        if re.match(re.escape(m) + r"-\d{4}-\d\d-\d\d-\d+\.json$", n): o.append(json.load(open(os.path.join(h, n), encoding="utf-8")))
    o.sort(key=lambda x: x["date"]); c = load(m); return o + ([c] if c else [])
def fact(m, k, default=None):
    r = load(m); return r["facts"].get(k, default) if r else default
def fresh(m, today, days=90):
    r = load(m); return bool(r) and (today - dt.date.fromisoformat(r["date"])).days <= days
def store(res):
    d = res.d if isinstance(res, Result) else res; os.makedirs(os.path.join(DATA, "results", "history"), exist_ok=True); slot = d.get("slot") or d["module"]; p = spath(slot)
    if os.path.exists(p):
        old = json.load(open(p, encoding="utf-8")); k = 1
        while True:
            h = os.path.join(DATA, "results", "history", "%s-%s-%02d.json" % (slot, old["date"], k))
            if not os.path.exists(h): break
            k += 1
        os.replace(p, h)
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, indent=1, ensure_ascii=False)
def export(name, cols, rows):
    os.makedirs(os.path.join(DATA, "lists"), exist_ok=True); p = os.path.join(DATA, "lists", name)
    safe = lambda v: ("'" + str(v)) if str(v)[:1] in ("=", "+", "@", "\t") or (str(v)[:1] == "-" and num(v) is None) else v
    with open(p, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(cols); w.writerows([[safe(c) for c in r] for r in rows])
    return p
