# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Shared parts for the VWCG OS module tools: reading messy files, dates, money, results and signals.
Standard library only. Nothing here uses the network."""
import csv, datetime as dt, difflib, io, json, os, re, zipfile
import xml.etree.ElementTree as ET
DATA = "vwcg-os-data"
class Err(Exception): pass
NOCUR = "The file does not name a currency. Amounts are shown with $."

def known(h, syn): return norm(h) in syn or "=" + norm(h) in syn
def norm(s): return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()
def blank(v): return norm(v) in ("", "n a", "na", "none", "null", "nan", "tbd", "unknown") and not re.search(r"\d", str(v or ""))

FOOT = re.compile(r"^\W*(generated|printed|exported|downloaded|report (run|generated|date)|run date|confidential|copyright|\u00a9|accrual basis|cash basis|page \d+|(all )?(amounts?|figures|values) (are |shown )?in\b|end of (report|file|list)|source:|notes?:|(for )?internal use|prepared (by|for)|as (of|at) \w|filtered by|this report)", re.I)
def heads(row):
    """Headings made comparable: InvoiceAmountDue becomes three words, and a prefix that most headings share, such as "Deal - ", is dropped."""
    h = [re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(x)) if " " not in str(x).strip() else str(x)).strip() for x in row]
    pre = {}
    for x in h:
        m = re.match(r"^(\w+) [-:\u2013] (?=\S)", x)
        if m: pre[m[0]] = pre.get(m[0], 0) + 1
    top = max(pre, key=pre.get) if pre else None
    if top and pre[top] >= 3 and pre[top] * 2 > sum(bool(x) for x in h): h = [x[len(top):] if x.startswith(top) else x for x in h]
    return [norm(x) for x in h]

def _xlsx(path, which=0):
    n = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 300_000_000: raise Err("that workbook is too large. Save the sheet you need as CSV.")
        sh = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", n): sh.append("".join(t.text or "" for t in si.iter("{%s}t" % n["m"])))
        sheets = sorted((x for x in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", x)), key=lambda x: int(re.findall(r"\d+", x)[-1]))
        try:   # the order the person sees, which can differ from the order of the files inside
            wb = ET.fromstring(z.read("xl/workbook.xml")); R_ = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            pr = wb.find("m:workbookPr", n)
            if pr is not None and pr.get("date1904") in ("1", "true"): raise Err("%s counts its dates from 1904, as old Mac workbooks do, so every date would be read four years wrong. Save the sheet as CSV and run again." % os.path.basename(path))
            rel = {x.get("Id"): x.get("Target").lstrip("/") for x in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
            seen = [t if t.startswith("xl/") else "xl/" + t for x in wb.iter("{%s}sheet" % n["m"]) if x.get("state") in (None, "visible") for t in [rel.get(x.get(R_), "")]]
            seen = [t for t in seen if t in z.namelist() and "worksheets" in t]
            if seen: sheets = seen
        except (KeyError, ET.ParseError, AttributeError): pass
        if not sheets: raise Err("no sheet found in that workbook")
        if which >= len(sheets): return [], len(sheets), 0
        rows = []; nov = 0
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
                else:
                    row[col] = v.text if v is not None and v.text else ""
                    nov += v is None and c.find("m:f", n) is not None
            idx = int(r.get("r") or len(rows) + 1)
            while len(rows) < idx - 1: rows.append([])
            rows.append([row.get(k, "") for k in range(max(row) + 1)] if row else [])
    return rows, len(sheets), nov

def read_rows(path, which=0):
    if not os.path.isfile(path): raise Err("no such file: %s" % path)
    raw = open(path, "rb").read()
    if raw[:4] == b"\xd0\xcf\x11\xe0": raise Err("%s is an old Excel file (.xls) or is protected with a password. Open it, save it as .xlsx or CSV without a password, and run again." % os.path.basename(path))
    if raw[:4] == b"%PDF": raise Err("%s is a PDF. Export the list as CSV or Excel from the system it came from." % os.path.basename(path))
    if path.lower().endswith((".xlsx", ".xlsm")) and raw[:2] != b"PK": raise Err("%s is not a real Excel file, whatever its name says. Open it and save it as .xlsx or CSV." % os.path.basename(path))
    if raw[:2] == b"PK":
        rows, k, nov = _xlsx(path, which); return rows, (["The records came from tab %d of %d in the workbook." % (which + 1, k)] if k > 1 else []) + (["%d cells hold a formula without a saved result, so they were read as blank. Open the file in Excel, save it, and run it again." % nov] if nov else [])
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"): txt = raw.decode("utf-16")
    else:
        try: txt = raw.decode("utf-8-sig")
        except UnicodeDecodeError: txt = raw.decode("cp1252", "replace")
    if re.match(r"\s*<(!doctype|html|table|\?xml)", txt, re.I): raise Err("%s is a web page saved under another name. Open it in Excel, save it as .xlsx or CSV, and run again." % os.path.basename(path))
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

WANT = {}   # fields that change the answer, in plain words, per field list. Set in tools.py
SIDE = re.compile(r"\b(ids?|record|region|branch|tags?|comments?|notes?|created by|unnamed|phone|fax|e ?mail|address|city|state|zip|country|source|website|url|currency|type|description|industry|number|no|code|terms?|memo|po|reference|ref|class|row|modified|updated)\b|^\d*$")
TYPES = {}   # what the values of a field look like, per field list. Set in tools.py
def looks(vals, kind):
    """True unless the values clearly are not of this kind, so that a heading that only sounds right is not used."""
    v = [str(x).strip() for x in vals if not blank(x)][:200]
    if not v: return True
    share = lambda f: sum(1 for x in v if f(x)) / len(v)
    isnum = lambda x: num(re.sub(r"^[^\d(\-$\u20ac\u00a3.]+", "", x)) is not None and not re.search(r"[A-Za-z]{4,}", re.sub(r"\b(days?|weeks?|months?|hours?)\b", "", x)); plain = lambda x: num(x) is not None; isdate = lambda x: parse_date(x) is not None or parse_date(x, "dmy") is not None
    if kind == "n": return share(isnum) >= .6
    if kind == "s": return share(isnum) >= .6 and not any((num(x) or 0) < 0 for x in v)
    if kind == "d": return share(isdate) >= .6
    if kind == "y": return share(lambda x: yes(x) is not None) >= .6
    cls = lambda x: bool(re.match(r"^(tier ?\d|level ?\d|[0-4]|public|open|internal( use)?( only)?|confidential|restricted|secret|private|sensitive|regulated|low|medium|moderate|high|critical)$", norm(x)))
    if kind == "k": return share(cls) >= .5   # classification labels
    if kind == "x": return share(lambda x: isdate(x) or plain(x)) < .6 and share(cls) < .6   # words, not classification labels
    if kind == "c": return share(lambda x: colour(x) is not None or num(x) is not None) >= .6
    if kind == "w": return share(lambda x: colour(x) is not None or isdate(x) or plain(x)) < .6   # words, not colours
    return share(lambda x: isdate(x) or plain(x)) < .6   # words
_STAT = set("status deal opportunity client customer account invoice project lifecycle relationship current overall payment sop document documentation procedure policy record live usage written stage work progress collection engagement service in use the of go".split())
class Table:
    """Finds the header row, matches columns by meaning, keeps the row number of every record."""
    def __init__(self, path, fields, need, maps=None, dates=None):
        self.path = path; self.notes = []; rows, n = read_rows(path); self.notes += n; self.dates = dates
        maps = maps or {}
        syn = {}
        for f, xs in fields.items():
            for x in xs: syn.setdefault(norm(x.lstrip("=")), f)
        maps = {(k if k in fields else syn.get(norm(k), k)): v for k, v in maps.items()}   # "title" is understood as the name
        for k in maps:
            if k not in fields: raise Err("unknown field '%s'. Fields: %s" % (k, ", ".join(fields)))
        ty = TYPES.get(id(fields), {}); fit = lambda rows, i: (lambda k, c: k not in ty or looks([r[c] for r in rows[i + 1:i + 400] if c < len(r) and norm(r[c]) != norm(rows[i][c])], ty[k]))
        def header(rows):
            best, at, bm = -1, 0, {}; full = lambda r: sum(bool(str(x).strip()) for x in r); wide = max((full(r) for r in rows[:60]), default=0); seen = None
            for i, r in enumerate(rows[:25]):
                if seen is not None and i > seen and best > 0: break   # the first row that fills the table is the heading row, unless nothing in it is known
                if seen is None and full(r) >= max(2, wide * .6): seen = i
                m = self._match(r, fields, maps, None, fit(rows, i)); ok = all(k in m for k in need)
                if full(r) < max(1 if wide < 2 else 2, wide * .5): continue   # a title is not a heading row
                if seen is not None and i > seen and sum(known(h, fields[k]) for k, c in m.items() for h in [heads(r)[c]]) < 2: continue   # one lucky word in a record does not make it the heading row
                if (ok, len(m)) > (best >= 0 and all(k in bm for k in need), best): best, at, bm = len(m), i, m
            return best, at if best > 0 else (seen or 0), bm
        best, at, bm = header(rows)
        if n and " of " in n[0] and "in the workbook" in n[0]:   # a workbook: use the tab that fits best, and say which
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
            if free and "metric" not in fields: self.notes.append("Columns in the file that were not used: %s. Fields still open: %s." % ("; ".join(free[:12]), ", ".join(k for k in fields if k not in bm)))
        self.free = [h for i, h in enumerate(self.head) if h and i not in bm.values()]
        for k, v in TYPES.get(id(fields), {}).items():   # a column that was named by hand must hold at least something of the right kind
            if k in maps and k in bm and v in "ndyck":
                vals = [str(r[bm[k]]).strip() for r in rows[at + 1:at + 400] if bm[k] < len(r) and not blank(r[bm[k]])]
                if len(vals) > 3 and not any(looks([x], v) for x in vals): raise Err("\"%s\" was given for %s, and none of its values fit: %s. Choose another column or leave this field out." % (self.head[bm[k]], k, ", ".join(sorted(set(vals))[:4])))
        tw = []; self._match(rows[at], fields, maps, tw, fit(rows, at))
        for k, i, o in tw:
            o = [x for x in o if x not in bm.values()]
            if o: self.notes.append("More than one column fits \"%s\". \"%s\" was used, not \"%s\". That can be changed (field %s)." % (k, self.head[i], "\" or \"".join(self.head[x] for x in o), k))
        if len(set(bm.values())) < len(bm): raise Err("one column was given for two fields. Give each column to the one field that it means.")
        want = [w for k, w in WANT.get(id(fields), {}).items() if k not in bm]; odd_ = [re.sub(r"\s+", " ", h) for h in self.free if not SIDE.search(norm(h))]
        if maps:   # named by hand: speak up only when a column of dates is left and a date field is still open
            dk = [k for k in WANT.get(id(fields), {}) if k not in bm and ty.get(k) == "d"]; want = [WANT[id(fields)][k] for k in dk]
            odd_ = [h for h in odd_ if dk and any(re.sub(r"\s+", " ", x) == h and looks([r[c] for r in rows[at + 1:at + 400] if c < len(r)], "d") and any(not blank(r[c]) for r in rows[at + 1:at + 400] if c < len(r)) for c, x in enumerate(self.head))]
        if want and odd_: self.notes.append("Columns left unread: %s. If one of them holds %s, the numbers will change, so say which one and run it again." % ("; ".join(odd_[:8]), " or ".join(want[:5])))
        self.asof = next((d for r in rows[:at] for m in [re.search(r"\bas (?:of|at)[: ]+(.{6,30})", " ".join(str(x) for x in r if str(x).strip()), re.I)] if m for d in [parse_date(m[1].strip(' "'))] if d), None)
        self.rows = []; tot = left = 0; self.grouped = False; grp = None; hn = [norm(x) for x in rows[at]]; body = rows[at + 1:]; wide = sum(bool(x) for x in self.head)
        last = max([i for i, r in enumerate(body) if sum(bool(str(x).strip()) for x in r) > 1], default=-1); gcol = bool(self.head) and not self.head[0]
        for i, r in enumerate(rows[at + 1:], at + 2):
            if not any(str(x).strip() for x in r): continue
            if [norm(x) for x in r][:len(hn)] == hn: left += 1; continue   # the headings, printed again on a later page
            one = [(c, str(x).strip()) for c, x in enumerate(r) if str(x).strip()]
            if len(one) == 1 and wide >= 3:
                if FOOT.match(one[0][1]) or (i - at - 2 > last and i - at - 3 >= 0 and not any(str(x).strip() for x in body[i - at - 3])) or one[0][0] not in bm.values():
                    if gcol and one[0][0] == 0 and not FOOT.match(one[0][1]) and i - at - 2 <= last: grp = one[0][1]; self.grouped = True   # a report grouped by customer
                    else: left += 1
                    continue
            elif len(one) == 1 and FOOT.match(one[0][1]): left += 1; continue
            first = next((norm(x) for x in r if str(x).strip()), "")
            full = [norm(x) for x in r if not blank(x)]
            if any(re.match(r"^(grand |sub ?)?totals?$|^sum$", x) for x in full) and (wide <= 3 or len(full) < wide * .8 or re.match(r"^(grand |sub ?)?totals?$|^sum$", first)) or any(re.search(r"\bsub ?totals?$", x) for x in full) or (re.search(r"^(grand |sub ?)?totals?\b|\btotals?$", first) and len(full) * 2 <= len(self.head)): tot += 1; continue
            rec = {k: (str(r[c]).strip() if c < len(r) else "") for k, c in bm.items()}
            rec["_row"] = i; rec["_group"] = grp; rec["_raw"] = [str(x).strip() for x in r] + [""] * (len(self.head) - len(r)); self.rows.append(rec)
        if tot: self.notes.append("%d total row%s left out, so that nothing is counted twice." % (tot, "" if tot == 1 else "s"))
        if left: self.notes.append("%d line%s of notes or repeated headings left out." % (left, "" if left == 1 else "s"))
        odd = [(d["_row"], x) for d in self.rows for x in d["_raw"] if len(x) > 12 and re.search(r"(ignore|disregard|forget|override)\W+(?:\w+\W+){0,3}(rules?|instructions?|prompts?|limits?)|^\W*(system|assistant)\s*:|you are (now )?an? (ai|assistant)|=\s*(hyperlink|webservice|importxml|cmd)\b|(send|upload|email|post) (?:\w+ ){0,4}(to|at) https?:", x, re.I)]
        if odd: self.notes.append("Row%s %s hold%s text that is not data: an order to an AI, or a formula that opens a link. It was ignored. Find out who put it there, and do not click it." % ("" if len({r for r, _ in odd}) == 1 else "s", ", ".join(str(r) for r in sorted({r for r, _ in odd})[:8]), "s" if len({r for r, _ in odd}) == 1 else ""))
        for k, kind in TYPES.get(id(fields), {}).items():
            if kind != "n" or k not in bm: continue
            v = [re.sub(r"[^\d.,]", "", d[k]) for d in self.rows]; dot = [x for x in v if re.match(r"^[1-9]\d{0,2}(\.\d{3})+$", x)]; com = [x for x in v if re.match(r"^[1-9]\d{0,2}(,\d{3})$", x)]
            euro = any(re.search(r"\d,\d{1,2}$", x) or re.match(r"^\d{1,3}(\.\d{3})+,\d+$", x) for x in v); us = any(re.search(r"\d\.\d{1,2}$", x) or re.match(r"^\d{1,3}(,\d{3})+\.\d+$", x) or re.match(r"^\d{4,}(\.\d+)?$", x) for x in v)
            if dot and not us and (euro or not path.lower().endswith((".xlsx", ".xlsm"))):   # a number cell in Excel is never written this way
                if not euro: self.notes.append("Amounts such as \"%s\" in \"%s\" were read as thousands (%s). If they are decimals, change the column and run it again." % (dot[0], self.head[bm[k]], dot[0].replace(".", ",")))
                for d in self.rows:
                    if re.match(r"^[1-9]\d{0,2}(\.\d{3})+$", re.sub(r"[^\d.,]", "", d[k])): d[k] = d[k].replace(".", "")
            if com and euro and not us and any(re.search(r"\d,\d{1,2}$", x) for x in v) and not any(re.match(r"^\d{1,3}(,\d{3}){2,}$", x) for x in v):
                self.notes.append("\"%s\" mixes numbers such as \"%s\", which could be a thousand or a decimal. They were read as thousands." % (self.head[bm[k]], com[0]))
        if not self.rows: raise Err("%s has headers and no records" % os.path.basename(path))
        self._order = {}
    @staticmethod
    def _match(row, fields, maps, twin=None, fit=None):
        h = [norm(x) for x in row]; out = {}; used = set()
        for k, v in maps.items():
            v = next((y for y in str(v).split("|") if norm(y) in h), v)   # "Customer|Company" names the column in either of two files
            if norm(v) in h:
                out[k] = h.index(norm(v)); used.add(out[k])
                if h.count(norm(v)) > 1 and twin is not None: twin.append((k, out[k], [i for i, x in enumerate(h) if x == norm(v) and i != out[k]]))
        h = heads(row); every = {x.lstrip("="): k for k, syn in fields.items() for x in syn}
        h = [x[:-5] if x.endswith(" name") and x not in every and every.get(x[:-5]) not in (None, "name", "metric", "risk", "line", "role") else x for x in h]   # "owner name" is the owner
        for exact in (True, False):
            for k, syn in fields.items():
                if k in out: continue
                for s in syn:
                    if s[0] == "=":   # counts only when the whole heading matches
                        if not exact: continue
                        s = s[1:]
                    hits = [i for i, x in enumerate(h) if i not in used and x and (x == s or (len(s) > 4 and " " not in x and x == s.replace(" ", "")) if exact else ((len(s) > 3 or s in ("nps", "arr", "mrr", "kpi")) and re.search(r"\b%s\b" % re.escape(s), x) and not (re.search(r"\b(ids?|phone|fax|zip)\b", x) and not re.search(r"\bid\b|mail", s)) and (s != "status" or not set(x.split()) - _STAT) and (s in x.split()[-1:] or s in ("email", "e mail") or x.split()[-1] in s.split() or not re.search(r" (id|ids|number|no|phone|email|date|address|type|count|url|zip|city|code)$", x))) or (len(s) > 7 and " " not in x and x.endswith(s.replace(" ", ""))))]
                    if hits and fit and not exact: hits = [i for i in hits if fit(k, i)]
                    if hits:
                        out[k] = min(hits, key=lambda i: (bool(re.search(r"\b(old|previous|prior|original|weighted|history|last|initial|archived)\b", h[i])), i)); used.add(out[k])
                        if len(hits) > 1 and twin is not None: twin.append((k, out[k], [i for i in hits if i != out[k]]))
                        break
        return out
    def has(self, k): return k in self.map
    def used(self):
        s = ", ".join("%s = \"%s\"" % (k, self.head[c]) for k, c in self.map.items()); op = [k for k in self.fields if k not in self.map and not re.match(r"b\d$", k)]
        return s + ("." if self.free and op else "") + (" Columns not used: %s. Fields still open: %s." % ("; ".join(re.sub(r"\s+", " ", h) for h in self.free[:15]), ", ".join(op)) if self.free and op else "")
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
        cur = {"$" if c in ("$", "US$", "US $") else {"CA": "CAD", "C$": "CAD", "C ": "CAD", "AU": "AUD", "A$": "AUD", "A ": "AUD"}.get(c[:2], c) for r in self.rows for c in re.findall(r"\b(?:US|CA|AU|A|C) ?\$|[$€£¥₹]|\b(?:USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)\b", r.get(k, ""))}
        cur = {{"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "INR": "₹"}.get(c, c) for c in cur}
        if len(cur) > 1: raise Err("column '%s' mixes currencies (%s). Convert to one currency first, because a total would be wrong." % (self.head[self.map[k]], ", ".join(sorted(cur))))
        if not cur and any(num(r.get(k)) is not None for r in self.rows): self.notes.append(NOCUR)
        return (cur or {"$"}).pop()

def parse_date(v, order="mdy"):
    v = str(v).strip()
    if re.match(r"^\d{5}(\.\d+)?$", v) and 20000 < float(v) < 80000: return dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))
    try:
        m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[T ]\d{1,2}:.*)?$", v)
        if m: return dt.date(int(m[1]), int(m[2]), int(m[3]))
        m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?:[T ]+\d{1,2}:.*)?$", v)
        if m:
            a, b, y = int(m[1]), int(m[2]), int(m[3]); y += 0 if y > 99 else 2000 if y < 70 else 1900
            return dt.date(y, b, a) if order == "dmy" else dt.date(y, a, b)
    except ValueError: return None
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", v.replace(",", " ")); t = re.sub(r"\s+", " ", t).strip(); t = re.sub(r"\s\d{1,2}:\d.*$", "", t).replace("-", " ")
    for f in ("%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y", "%d %b %y", "%b %d %y", "%B %d %y", "%d %B %y"):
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
    s = re.sub(r"\b(US|CA|AU|NZ|A|C)\s?(?=\$)", "", s)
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
    if not rows:   # nothing to list now, so a list from an earlier run must not stay behind
        p = os.path.join(DATA, "lists", name)
        if os.path.exists(p): os.remove(p)
        return p
    os.makedirs(os.path.join(DATA, "lists"), exist_ok=True); p = os.path.join(DATA, "lists", name)
    safe = lambda v: ("'" + str(v)) if str(v)[:1] in ("=", "+", "@", "\t") or (str(v)[:1] == "-" and num(v) is None) else v
    with open(p, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(cols); w.writerows([[safe(c) for c in r] for r in rows])
    return p
