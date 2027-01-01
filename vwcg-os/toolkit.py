# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Shared parts for the VWCG OS module tools: reading messy files, dates, money, results and signals.
Standard library only. Nothing here uses the network."""
import csv, datetime as dt, difflib, functools, hashlib, io, json, os, re, unicodedata, zipfile
import xml.etree.ElementTree as ET
VERSION = "1.4"
DATA = "vwcg-os-data"
class Err(Exception): pass
NOCUR = "The file does not name a currency. Amounts are shown with $."
NOSIGN = "The amounts carry no currency sign, so they were read as US dollars. The limits may not fit another currency. Add the sign to the file and run it again."

def known(h, syn): return norm(h) in syn or "=" + norm(h) in syn
@functools.lru_cache(maxsize=200000)
def _norm(s):
    if not s.isascii(): s = "".join("".join(q for q in unicodedata.normalize("NFKD", c) if not unicodedata.combining(q)) if "LATIN" in unicodedata.name(c, "") else c for c in unicodedata.normalize("NFKC", s)).replace("\u00df", "ss").replace("\u0142", "l").replace("\u0141", "l")
    return re.sub(r"[\W_]+", " ", s.lower()).strip()
def norm(s): return _norm(str(s or ""))   # letters of every alphabet count
def old_norm(s): return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()   # how versions before 1.3 wrote a name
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

class Rows(list):
    """Rows of a sheet, and the places where a formula has no saved result."""
    empty = ()
    hidden = 0
def _xlsx(path, which=0):
    n = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 300_000_000: raise Err("that workbook is too large. Save the sheet you need as CSV.")
        sh = []; hidden = 0
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", n): sh.append("".join(t.text or "" for t in si.iter("{%s}t" % n["m"])))
        sheets = sorted((x for x in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", x)), key=lambda x: int(re.findall(r"\d+", x)[-1]))
        try:   # the order the person sees, which can differ from the order of the files inside
            wb = ET.fromstring(z.read("xl/workbook.xml")); R_ = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            pr = wb.find("m:workbookPr", n)
            if pr is not None and pr.get("date1904") in ("1", "true"): raise Err("%s counts its dates from 1904, as old Mac workbooks do, so every date would be read four years wrong. Save the sheet as CSV and run again." % os.path.basename(path))
            rel = {x.get("Id"): x.get("Target").lstrip("/") for x in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
            hidden = sum(x.get("state") not in (None, "visible") for x in wb.iter("{%s}sheet" % n["m"]))
            seen = [t if t.startswith("xl/") else "xl/" + t for x in wb.iter("{%s}sheet" % n["m"]) if x.get("state") in (None, "visible") for t in [rel.get(x.get(R_), "")]]
            seen = [t for t in seen if t in z.namelist() and "worksheets" in t]
            if seen: sheets = seen
        except (KeyError, ET.ParseError, AttributeError): pass
        if not sheets: raise Err("no sheet found in that workbook")
        if which >= len(sheets): return [], len(sheets), 0
        rows = Rows(); nov = 0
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
                    if (v is None or not v.text) and t != "str" and c.find("m:f", n) is not None: nov += 1; rows.empty = tuple(rows.empty) + ((int(r.get("r") or len(rows) + 1), col),)
            idx = int(r.get("r") or len(rows) + 1)
            while len(rows) < idx - 1: rows.append([])
            rows.append([row.get(k, "") for k in range(max(row) + 1)] if row else [])
    rows.hidden = hidden; return rows, len(sheets), nov

SCALED = "the file says that the amounts in \"%s\" are in thousands or millions. Nothing was read, because every limit would be wrong. Write the amounts in full and run it again."
NOHEAD = "the first row looks like a record and not like headings, so nothing from it is shown. Put one row with a name for each column on top, and run it again."
NOVALUE = "%d cells hold a formula without a saved result, so their numbers are missing. Open the file in Excel, save it, and run it again."
def read_rows(path, which=0):
    if not os.path.isfile(path): raise Err("no such file: %s" % path)
    raw = open(path, "rb").read()
    if raw[:4] == b"\xd0\xcf\x11\xe0": raise Err("%s is an old Excel file (.xls) or is protected with a password. Open it, save it as .xlsx or CSV without a password, and run again." % os.path.basename(path))
    if raw[:4] == b"%PDF": raise Err("%s is a PDF. Export the list as CSV or Excel from the system it came from." % os.path.basename(path))
    if path.lower().endswith((".xlsx", ".xlsm")) and raw[:2] != b"PK": raise Err("%s is not a real Excel file, whatever its name says. Open it and save it as .xlsx or CSV." % os.path.basename(path))
    if raw[:2] == b"PK":
        rows, k, nov = _xlsx(path, which); return rows, (["The records came from tab %d of %d in the workbook%s." % (which + 1, k, " that can be seen" if getattr(rows, "hidden", 0) else "")] if k > 1 else []) + (["Hidden tabs in the workbook that were not read: %d." % rows.hidden] if getattr(rows, "hidden", 0) else []) + ([NOVALUE % nov] if nov else [])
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
PLAIN = {"entered": "date the present stage began", "created": "date created", "closed": "date won or lost", "posted": "date the government request was posted", "lost": "lost reason", "sens": "data sensitivity, 1 to 5", "err": "error tolerance, 1 to 5", "ready": "data readiness, 1 to 5", "effort": "effort, 1 to 5", "state": "active, stopped or done", "name": ""}
def fieldlist(fields, only=None):
    """Every field with its meaning in plain words, so that nobody has to guess what a short name stands for."""
    o = []
    for k, xs in fields.items():
        if re.match(r"b\d$", k) or only is not None and k not in only: continue
        p = PLAIN.get(k, WANT.get(id(fields), {}).get(k, xs[0])); o.append(k + (" (%s)" % p if p and p != k else ""))
    return ", ".join(o)
PRIVATE = re.compile(r"(?<!score)(?<!score )card|cvv|cvc|\biban\b|\bbic\b|swift|sort code|account ?(?:no|num|#)|\bacct\b|bank|routing|passw|\bpwd\b|\bpin\b|secret|token|api.?key|ssn|social sec|national id|passport|licen[cs]e (?:no|num|nr|#)|driv\w*.{0,3} licen|\bni (?:no|num)|national ins|religio|ethnic|\brace\b|nationality|marital|\bstreet\b|post ?code|postal|\bzip\b|\btel\b|\bcomp\b|\bincome\b.{0,3}(?:person|employ)|\bnotes?\b|\bcomments?\b|\bremarks?\b|tax ?id|\bein\b|birth|\bdob\b|\bhealth\b(?! ?(score|colou?r|status|index))|medic|diagnos|patient|allerg|disab|e-?mail|phone|mobile|\bcell\b|address|salary|wage|\bpay\b|pay ?rate|hourly rate|compensation|bonus|konto|gehalt|lohn|steuer|geburt|telefon|handy|passwort|anschrift|krank|compte|salaire|naissance|adresse|mot de passe|cuenta|salario|sueldo|nacimiento|telefono|correo|contrasena|tarjeta|\bdni\b|\bnif\b", re.I)
_PAY = re.compile(r"payment|days|date|status|terms|open|balance|due|late", re.I)
_MONEY = re.compile(r"^[-(]?\s*(?:[$\u20ac\u00a3\u00a5\u20b9]|[A-Z]{3})?\s*-?\d{1,3}(?:([,. ])\d{3})(?:\1\d{3})*(?:[.,]\d{1,2})?\s*(?:[A-Z]{3})?\)?$|^[-(]?[$\u20ac\u00a3\u00a5\u20b9]?\d+[.,]\d{1,4}\)?$")
def secret(x):
    """A single value that looks private, whatever its heading says."""
    x = str(x).strip()
    if re.search(r"(?<!-)\baids\b", x, re.I) or re.search(r"\b(diabet\w*|diagnos\w*|cancer|pregnan\w*|hiv|disabilit\w*|depression|therapy|surgery|medication|medical (leave|condition|history)|sick (leave|note)|maternity leave)\b", x, re.I): return True   # health, whatever the heading says
    if "@" in x or re.fullmatch(r"\d{3}-\d{2}-\d{4}", x) or re.fullmatch(r"[A-Z]{2}\d{2} ?(?:[A-Z0-9]{4} ?){2,8}[A-Z0-9]{0,4}", x): return True
    return len(re.sub(r"\D", "", x)) >= 9 and not _MONEY.match(x) and parse_date(x) is None and not re.match(r"^\d{4}-\d\d-\d\dT", x)
def private(head, vals=()):
    h = "".join(c for c in unicodedata.normalize("NFKD", str(head)) if not unicodedata.combining(c)).replace("_", " "); v = [str(x) for x in vals if str(x).strip()][:400]
    if v and all(colour(x) is not None for x in v): return False
    if re.search(r"(account|acct)\W*$", h, re.I) and v and sum(bool(re.fullmatch(r"\d[\d -]{4,}\d", x.strip())) for x in v) * 2 >= len(v): return True   # account numbers under a plain heading
    return bool(PRIVATE.search(h)) and not (re.search(r"\bpay\b|account|\bacct\b", h, re.I) and _PAY.search(h) and not re.search(r"(account|acct)\W*(no|num|nr|#|id)\b|(account|acct)\W*number|(account|acct)\W*$", h, re.I)) or any(map(secret, v))
def shown(head, vals, n=4):
    """Values for an error text, or the reason why they are not shown."""
    v = sorted(set(str(x).strip()[:40] for x in vals if str(x).strip())); return "values that are not shown, because they may be private" if private(head, v) else ", ".join(v[:n])
def sample_of(head, vals, n=2):
    """Like sample, but a column that may hold private data shows no values: what a tool prints goes to the AI service."""
    v = [str(tame(x)) for x in vals if str(x).strip()]
    if v and all(re.fullmatch(r"\d{5}(\.0+)?", x.strip()) and 40000 < float(x) < 55000 for x in v) and re.search(r"\b(date|dates|added|close|closing|due|created|start|started|end|ends|renewal|review|reviewed|live|opened|changed|entered|day|by|when)\b", norm(head)): v = [parse_date(x).isoformat() if parse_date(x) else x for x in v]   # Excel keeps a date as a number of days
    return " (values not shown, they may be private)" if v and private(head, v) else sample(v, n)
def sample(vals, n=2):
    """A few values of a column. A heading can be wrong about what the column holds; the values are not."""
    v = list(dict.fromkeys(re.sub(r"\s+", " ", str(x)).strip()[:28] for x in vals if str(x).strip()))[:n]
    return " (such as %s)" % ", ".join(v) if v else ""
ODD = re.compile(r"(ignore|disregard|forget|override)\W+(?:\w+\W+){0,3}(rules?|instructions?|prompts?|limits?)|^\W*(system|assistant)\s*:|you are (now )?an? (ai|assistant)|=\s*(hyperlink|webservice|importxml|cmd)\b|(send|upload|email|post) (?:\w+ ){0,4}(to|at) https?:", re.I)   # text that is an order to an AI, or a formula that opens a link
def tame(x): return "(text removed)" if len(str(x)) > 12 and ODD.search(str(x)) else x
YN = {"y", "n", "yes", "no", "true", "false", "0", "1"}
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
IGNORE = []   # headings that the person said fit no field
DOT = None   # what the dot in 1.234 means, when the person said it
MULTI = False   # True while two files are read in one run, because a column may then stand in one of them only
QUIET = False   # True while an older file is read, so that it does not replace the lists of the newer one
class Sug(str): """A job title that the tool proposes, because the file names nobody."""
class Table:
    """Finds the header row, matches columns by meaning, keeps the row number of every record."""
    def __init__(self, path, fields, need, maps=None, dates=None):
        ignore = {norm(x) for x in IGNORE}; self.path = path; self.notes = []; rows, n = read_rows(path); self.notes += n; self.dates = dates
        maps = maps or {}
        syn = {}
        for f, xs in fields.items():
            for x in xs: syn.setdefault(norm(x.lstrip("=")), f)
        maps = {(k if k in fields else syn.get(norm(k), k)): v for k, v in maps.items()}   # "title" is understood as the name
        back = {k: v for k, v in maps.items() if k not in fields and v in fields and v not in maps}   # Column=field, written the wrong way round
        maps = {back.get(k, k): (k if k in back else v) for k, v in maps.items()} if len(set(back.values())) == len(back) else maps
        for k in maps:
            if k not in fields: raise Err("unknown field '%s'. Write --map field=\"Column name\", with one of these fields on the left: %s. Leave out a column that fits none of them, correct the command and run it again." % (k, fieldlist(fields)))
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
            for w in range(1, min(40, int(re.findall(r"\d+", n[0])[1]))):
                r2, n2 = read_rows(path, w); b2, a2, m2 = header(r2)
                if r2: opts.append((all(k in m2 for k in need), b2, -w, r2, a2, m2, n2))
            if not any(o[1] > 0 for o in opts): opts.sort(key=lambda o: max((sum(bool(str(x).strip()) for x in r) for r in o[3][:25]), default=0) < 2)   # nothing known: a tab with one column of notes is not the table
            _, best, _, rows, at, bm, n = max(opts, key=lambda o: o[:3]) if any(o[1] > 0 for o in opts) else opts[0]; self.notes = list(n)
            if sum(o[0] for o in opts) > 1: self.notes[0] = "More than one tab fits. " + self.notes[0] + " To use another, save that tab as its own file."
        self.head = [str(x).strip() for x in rows[at]] if rows else []; self.map = bm; self.fields = fields
        if any(map(secret, self.head)): raise Err("%s: %s" % (os.path.basename(path), NOHEAD))
        self.head = [parse_date(x).isoformat() if path.lower().endswith((".xlsx", ".xlsm")) and re.fullmatch(r"\d{5}(\.0+)?", x) and 40000 < float(x) < 55000 else tame(x) for x in self.head]   # Excel keeps a date as a number of days
        hn_ = [norm(x) for x in rows[at]] if rows else []; lost_ = [(k, v) for k, v in maps.items() if not MULTI and not any(norm(y) in hn_ for y in str(v).split("|"))]
        rec_ = [c for c, h in enumerate(self.head) if h and "metric" not in fields and (parse_date(h) is not None or "open" not in fields and num(h) is not None and not re.fullmatch(r"\s*(19|20)\d\d\s*", h))]
        if rec_ and (len(rec_) >= 2 and [k for k in need if k not in bm] or any(bm.get(k) in rec_ for k in maps)) and not any(known(h, x) for h in heads(rows[at]) for x in fields.values()): raise Err("%s: %s" % (os.path.basename(path), NOHEAD))
        if lost_: raise Err("no column is called %s. Nothing was read. Columns in the file: %s. Correct the name and run it again." % (" or ".join("\"%s\" (given for %s)" % (v, k) for k, v in lost_), "; ".join(h for h in self.head if h)))
        nohd = [x for x in IGNORE if norm(x) not in [norm(h) for h in self.head] + hn_] if not MULTI else []
        if nohd: self.notes.append("No column is called %s, so there was nothing to ignore there." % " or ".join("\"%s\"" % x for x in nohd))
        miss = [k for k in need if k not in bm]
        if miss: raise Err("%s: could not find a column for %s. Columns in the file: %s. If their meaning is clear, for example because they are in another language, map EVERY one of them in one go with --map field=\"Column name\". Fields: %s.%s" % (os.path.basename(path), ", ".join(miss), "; ".join(h + sample_of(h, [r[c] for r in rows[at + 1:at + 40] if c < len(r)]) for c, h in enumerate(self.head) if h) or "none", fieldlist(fields), " If a column that you gave to another field holds the %s, give it to %s instead and drop the other field." % (" or the ".join(miss), " or ".join(miss)) if maps else ""))
        if maps:
            free = [h for i, h in enumerate(self.head) if h and i not in bm.values()]
            if free and "metric" not in fields: self.notes.append("Columns in the file that were not used: %s. Fields still open: %s." % ("; ".join(free[:12]), ", ".join(k for k in fields if k not in bm)))
        lost_ = [(k, v) for k, v in maps.items() if k not in bm and not MULTI]
        if lost_: raise Err("no column is called %s. Nothing was read. Columns in the file: %s. Correct the name and run it again." % (" or ".join("\"%s\" (given for %s)" % (v, k) for k, v in lost_), "; ".join(h for h in self.head if h)))
        above = " ".join(str(x) for r in rows[:at] + rows[-3:] for x in r); big = re.search(r"\bin (thousands|millions)\b|\((thousands|millions)\)|\b(000s|000 omitted)\b|[$\u20ac\u00a3] ?(000s?|k|m)\b(?! ?\d)", above + " ", re.I)
        big = big and not re.search(r"\b(not|no longer|never)\b[^.;]{0,20}\b(thousands|millions|000s)\b", above, re.I)
        self.scale = lambda c: big or re.search(r"\([$\u20ac\u00a3]? ?'?000s?\)|[$\u20ac\u00a3] ?'?000s?\b|'000\b|\b000s\b|\bin (thousands|millions)\b|\((thousands|millions)\)", self.head[c], re.I)
        self.free = [h for i, h in enumerate(self.head) if h and i not in bm.values()]
        for k, v in TYPES.get(id(fields), {}).items():   # a column that was named by hand must hold at least something of the right kind
            vals = [str(r[bm[k]]).strip() for r in rows[at + 1:at + 400] if bm[k] < len(r) and not blank(r[bm[k]])] if k in maps and k in bm else []
            words = [h for c, h in enumerate(self.head) if h and c not in bm.values() and not SIDE.search(norm(h)) and looks([r[c] for r in rows[at + 1:at + 400] if c < len(r)], "x") and any(re.search(r"[^\W\d]{3}", str(r[c])) for r in rows[at + 1:at + 40] if c < len(r))] if v == "x" else []; digits = v == "x" and len(vals) > 3 and all(num(x) is not None for x in vals)
            if digits and not words: self.notes.append("The names in \"%s\" are numbers. They were used as they are." % self.head[bm[k]])
            if v in "tx" and len(vals) > 1 and (all(norm(x) in YN for x in vals) or digits and words): raise Err("\"%s\" was given for %s, and it holds only %s. Choose the column that holds %s, whatever its heading says. Columns: %s." % (self.head[bm[k]], k, shown(self.head[bm[k]], vals, 3), "the names" if k == "name" else "the " + WANT.get(id(fields), {}).get(k, k), "; ".join(h + sample_of(h, [r[c] for r in rows[at + 1:at + 40] if c < len(r)]) for c, h in enumerate(self.head) if h)))
            if v == "w" and len(vals) > 1 and all(norm(x) in ("red", "amber", "yellow", "green") for x in vals): raise Err("\"%s\" was given for %s, and it holds only colours. Colours belong to: %s." % (self.head[bm[k]], k, fieldlist(fields, [f for f, z in TYPES[id(fields)].items() if z == "c"]) or "no field of this module"))
            if vals and v in "ndyck":
                if len(vals) > 3 and not any(looks([x], v) for x in vals): raise Err("\"%s\" was given for %s, and none of its values fit: %s. Choose another column or leave this field out.%s" % (self.head[bm[k]], k, shown(self.head[bm[k]], vals), (lambda q: " Values like these fit: %s." % fieldlist(fields, q[:8]) if q else "")([f for f, z in TYPES[id(fields)].items() if z in "ndyck" and f != k and all(looks([x], z) for x in vals)])))
        tw = []; self._match(rows[at], fields, maps, tw, fit(rows, at))
        for k, i, o in tw:
            o = [x for x in o if x not in bm.values()]
            if o: self.notes.append("More than one column fits \"%s\". \"%s\" was used, not \"%s\". That can be changed (field %s)." % (k, self.head[i], "\" or \"".join(self.head[x] for x in o), k))
        if len(set(bm.values())) < len(bm): raise Err("one column was given for two fields. Give each column to the one field that it means. %s.%s" % ("; ".join("\"%s\" was given for %s" % (self.head[c], " and ".join(k for k in bm if bm[k] == c)) for c in sorted(set(bm.values())) if list(bm.values()).count(c) > 1), " This file cannot be read without: %s. Keep that one." % ", ".join(need) if need else ""))
        want = ["%s (field %s)" % (w, k) for k, w in WANT.get(id(fields), {}).items() if k not in bm and not (k in ("entered", "days") and ("days" in bm or "entered" in bm))]; cols_ = lambda h: (lambda v: len(v) > 1 and all(colour(x) is not None for x in v))([r[c] for r in rows[at + 1:at + 400] for c, x in enumerate(self.head) if x == h and c < len(r) and not blank(r[c])]); odd_ = [re.sub(r"\s+", " ", h) for h in self.free if (not SIDE.search(norm(h)) or cols_(h)) and norm(h) not in ignore]
        if maps:   # named by hand: speak up only when a column is left whose values fit a field that is still open
            col_ = lambda h: next(([r[c] for r in rows[at + 1:at + 400] if c < len(r) and not blank(r[c])] for c, x in enumerate(self.head) if re.sub(r"\s+", " ", x) == h), [])
            numbers = lambda h: not re.search(r"probab|percent|%|\bpct\b|forecast|weighted|commission|margin|discount|\bqty\b.*\bitems?\b|quantity|\btax\b|\bscore\b(?!.*nps)", str(h), re.I) and len(col_(h)) > 1 and looks(col_(h), "n") and not looks(col_(h), "d")
            state_ = re.compile(r"\b(active|cancell?ed|stopped|killed|abandoned|done|complete|completed|finished|closed|delivered|on hold|paused|in progress|running|planned)\b")
            states = lambda h: len(col_(h)) > 1 and sum(bool(state_.search(norm(x))) for x in col_(h)) * 2 >= len(col_(h))
            hit = lambda h, z: numbers(h) if z == "n" else states(h) if z == "w" else [v for v in [[r[c] for r in rows[at + 1:at + 400] if c < len(r) and not blank(r[c])] for c, x in enumerate(self.head) if re.sub(r"\s+", " ", x) == h] if len(v) > 1 and (looks(v, "d") if z == "d" else all(looks([x], z) for x in v) and any(num(x) is None for x in v))]
            dk = [k for k in WANT.get(id(fields), {}) if k not in bm and not (k in ("entered", "days") and ("days" in bm or "entered" in bm)) and ty.get(k) in ("d", "y", "c", "k", "n", "w") and any(hit(h, ty[k]) for h in odd_)]; want = ["%s (field %s)" % (WANT[id(fields)][k], k) for k in dk]
            odd_ = [h for h in odd_ if any(hit(h, ty[k]) for k in dk)]
        if want and odd_: self.notes.append("Columns left unread: %s. If one of them holds %s, the numbers will change, so say which one and run it again." % ("; ".join(h + sample_of(h, [r[c] for r in rows[at + 1:at + 40] for c, x in enumerate(self.head) if re.sub(r"\s+", " ", x) == h and c < len(r)]) for h in odd_[:8]) + (" and %d more, listed at the end" % (len(odd_) - 8) if len(odd_) > 8 else ""), " or ".join(want[:5])))
        self.above = " ".join(str(x) for r in rows[:at] for x in r if str(x).strip())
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
        odd = [(d["_row"], x) for d in self.rows for x in d["_raw"] if len(x) > 12 and ODD.search(x)]
        for r_, x in odd:   # the text itself goes no further
            for d in self.rows:
                if d["_row"] == r_:
                    d["_raw"] = ["(text removed, row %d)" % r_ if y == x else y for y in d["_raw"]]
                    for k in d:
                        if not k.startswith("_") and d[k] == x: d[k] = "(text removed, row %d)" % r_
        if odd: self.notes.append("Row%s %s hold%s text that is not data: an order to an AI, or a formula that opens a link. That text was taken out and is not repeated here. Find out who put it there, and do not click it." % ("" if len({r for r, _ in odd}) == 1 else "s", ", ".join(str(r) for r in sorted({r for r, _ in odd})[:8]), "s" if len({r for r, _ in odd}) == 1 else ""))
        for k, kind in TYPES.get(id(fields), {}).items():
            if kind != "n" or k not in bm: continue
            v = [re.sub(r"[^\d.,]", "", d[k]) for d in self.rows]; dot = [x for x in v if re.match(r"^[1-9]\d{0,2}(\.\d{3})+$", x)]; com = [x for x in v if re.match(r"^[1-9]\d{0,2}(,\d{3})$", x)]
            euro = any(re.search(r"\d,\d{1,2}$", x) or re.match(r"^\d{1,3}(\.\d{3})+,\d+$", x) for x in v); us = any(re.search(r"\d\.\d{1,2}$", x) or re.match(r"^\d{1,3}(,\d{3})+\.\d+$", x) or re.match(r"^\d{4,}(\.\d+)?$", x) for x in v)
            if dot and DOT == "decimals": continue
            if dot and not us and (euro or not path.lower().endswith((".xlsx", ".xlsm"))):   # a number cell in Excel is never written this way
                if not euro and not DOT: self.notes.append("Amounts such as \"%s\" in \"%s\" were read as thousands (%s). Say whether the dot marks thousands or decimals (--dot thousands or --dot decimals)." % (dot[0], self.head[bm[k]], dot[0].replace(".", ",")))
                for d in self.rows:
                    if re.match(r"^[1-9]\d{0,2}(\.\d{3})+$", re.sub(r"[^\d.,]", "", d[k])): d[k] = d[k].replace(".", "")
            if com and euro and not us and any(re.search(r"\d,\d{1,2}$", x) for x in v) and not any(re.match(r"^\d{1,3}(,\d{3}){2,}$", x) for x in v):
                self.notes.append("\"%s\" mixes numbers such as \"%s\", which could be a thousand or a decimal. They were read as thousands." % (self.head[bm[k]], com[0]))
        if not self.rows: raise Err("%s has headers and no records" % os.path.basename(path))
        hole = set(getattr(rows, "empty", ())); real = {d["_row"] for d in self.rows}; every = "metric" in fields or "b0" in fields   # there the numbers stand in columns with free headings
        hit_ = sorted((r_, c_) for r_, c_ in hole if r_ in real and (every or c_ in bm.values()))
        if hit_: raise Err("%s: %s Look at row %d, column \"%s\"." % (os.path.basename(path), NOVALUE % len(hit_), hit_[0][0], self.head[hit_[0][1]] if hit_[0][1] < len(self.head) else hit_[0][1] + 1))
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
                    hits = [i for i, x in enumerate(h) if i not in used and x and (exact or k not in ("name", "metric") or not re.search(r"\b(reason|stage|status|activity|step|owner|source|dates?|notes?|comments?|type|amount|value)\b", x)) and (exact or not re.search(r"\bnext\b", x) or "next" in s) and (x == s or (len(s) > 4 and " " not in x and x == s.replace(" ", "")) if exact else ((len(s) > 3 or s in ("nps", "arr", "mrr", "kpi")) and re.search(r"\b%s\b" % re.escape(s), x) and not (re.search(r"\b(ids?|phone|fax|zip)\b", x) and not re.search(r"\bid\b|mail", s)) and (s != "status" or not set(x.split()) - _STAT) and (s in x.split()[-1:] or s in ("email", "e mail") or x.split()[-1] in s.split() or not re.search(r" (id|ids|number|no|phone|email|date|address|type|count|url|zip|city|code)$", x))) or (len(s) > 7 and " " not in x and x.endswith(s.replace(" ", ""))))]
                    if hits and fit and not exact: hits = [i for i in hits if fit(k, i)]
                    if hits:
                        out[k] = min(hits, key=lambda i: (bool(re.search(r"\b(old|previous|prior|original|weighted|history|last|initial|archived)\b", h[i])), i)); used.add(out[k])
                        if len(hits) > 1 and twin is not None: twin.append((k, out[k], [i for i in hits if i != out[k]]))
                        break
        return out
    def has(self, k): return k in self.map
    def used(self):
        s = ", ".join("%s = \"%s\"" % (k, self.head[c]) for k, c in self.map.items()); op = [k for k in self.fields if k not in self.map and not re.match(r"b\d$", k)]
        s = ", ".join(x for x in (s, getattr(self, "_more", "")) if x)
        if getattr(self, "_also", ""): return ", ".join(x for x in (s, self._also) if x)
        return s + ("." if self.free and op else "") + (" Columns not used: %s. Fields still open: %s." % ("; ".join(re.sub(r"\s+", " ", h) for h in self.free[:15]) + (" and %d more" % (len(self.free) - 15) if len(self.free) > 15 else ""), ", ".join(op)) if self.free and op else "")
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
        """The currency of a column: from its values, or else from its heading."""
        if self.scale(self.map[k]): raise Err(SCALED % self.head[self.map[k]])
        cur = {"$" if c in ("$", "US$", "US $") else {"CA": "CAD", "C$": "CAD", "C ": "CAD", "AU": "AUD", "A$": "AUD", "A ": "AUD", "NZ": "NZD", "HK": "HKD", "SG": "SGD", "S$": "SGD", "S ": "SGD", "MX": "MXN", "R$": "BRL", "R ": "BRL"}.get(c[:2], c) for r in self.rows for c in re.findall(r"\b(?:US|CA|AU|NZ|HK|SG|MX|A|C|S|R) ?\$|[$€£¥₹]|\b(?:USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)\b", r.get(k, ""))}
        cur = {{"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "INR": "₹"}.get(c, c) for c in cur}
        if not cur: cur = curs([self.head[self.map[k]]])
        if len(cur) > 1: raise Err("column '%s' mixes currencies (%s). Convert to one currency first, because a total would be wrong." % (self.head[self.map[k]], ", ".join(sorted(cur))))
        if not cur and any(num(r.get(k)) is not None for r in self.rows): self.notes.append(NOCUR)
        return (cur or {"$"}).pop()

def curs(xs):
    """Currencies named in some texts, as one sign each."""
    c = {x.upper() for y in xs for x in re.findall(r"[$\u20ac\u00a3\u00a5\u20b9]|\b(?:USD|EUR|GBP|CAD|AUD|INR|JPY|CHF)\b", str(y), re.I)}
    return {{"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3", "JPY": "\u00a5", "INR": "\u20b9"}.get(x, x) for x in c}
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

def _around(pos, size):
    """Order of positions in a year that may cross New Year. The order they stand in counts when it runs one way."""
    st_ = [(b - a) % size for a, b in zip(pos, pos[1:])]; idx = list(range(len(pos)))
    if all(0 < x <= size / 2 for x in st_): return idx
    if all(x > size / 2 for x in st_): return idx[::-1]
    return sorted(idx, key=lambda i: pos[i])
def in_time(heads):
    """Order of period columns, oldest first. None when the headers do not say."""
    ds = [parse_date(h) for h in heads]
    if len(heads) < 2: return list(range(len(heads)))
    if all(ds): return sorted(range(len(ds)), key=lambda i: ds[i])
    MO = "jan feb mar apr may jun jul aug sep oct nov dec".split(); hs = [re.sub(r"^(w ?e|week ending|week of|wk of|week) ", "", norm(h)) for h in heads]; dm = [re.match(r"^(%s)[a-z]* (\d{1,2})$|^(\d{1,2}) (%s)[a-z]*$" % ("|".join(MO), "|".join(MO)), h) for h in hs]
    if all(dm):   # "Nov 24" is a day, unless the headings run month by month, as "Nov 24", "Dec 24", "Jan 25" do
        ks = [(MO.index(m[1] or m[4]), int(m[2] or m[3])) for m in dm]; run = [(b[0] + 12 * b[1]) - (a[0] + 12 * a[1]) for a, b in zip(ks, ks[1:])]
        if not (all(x == 1 for x in run) or all(x == -1 for x in run) or any(k[1] > 31 for k in ks)): return _around([k[0] * 31 + k[1] for k in ks], 372)
    sl = [re.match(r"^(\d{1,2})[/.\-](\d{1,2})$", str(h).strip()) for h in heads]
    if all(sl):
        x, y = [int(m[1]) for m in sl], [int(m[2]) for m in sl]
        if max(x) <= 12 and max(y) <= 31: return _around([(a - 1) * 31 + b for a, b in zip(x, y)], 372)
        if max(y) <= 12 and max(x) <= 31: return _around([(b - 1) * 31 + a for a, b in zip(x, y)], 372)
    nn = [re.match(r"^(p|period|month|m|day|sprint|reading|r)? ?(\d{1,3})$", norm(h)) for h in heads]
    if all(nn) and len({m[1] for m in nn}) == 1 and len({m[2] for m in nn}) == len(nn): return sorted(range(len(nn)), key=lambda i: int(nn[i][2]))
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
_GEN = {"customer", "customers", "client", "clients", "contacts", "accounts", "export", "list", "data", "system", "the", "our", "report", "csv", "xlsx", "final", "new", "all", "active", "open", "old", "copy", "backup", "full", "main", "master", "clean", "current", "latest", "from", "of", "in", "and", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "january", "february", "march", "april", "june", "july", "august", "september", "october", "november", "december"}
_MAKER = set("google microsoft ms zoho adobe oracle sap intuit amazon aws apple meta facebook ibm".split()); _KIND = set("crm erp accounting books sheets sheet database db app online cloud pro suite tool software platform finance sales marketing support".split())
def sysname(s): return frozenset(x for x in norm(s).split() if x not in _GEN and not re.match(r"^(\d+|q[1-4]|w\d+)$", x))
def same_system(source, names):
    """True when a source names one of these systems, whatever the file was called."""
    a = sysname(source)
    def one(n):
        b = sysname(n); both = a & b
        if norm(n) == norm(source) or a and a == b: return True
        if not both or both <= _MAKER: return False   # a shared maker, such as Google, does not make two products one
        return a <= b or b <= a or bool(both - _KIND)   # "HubSpot CRM" and "Zoho CRM" share only the kind of system
    return any(one(n) for n in names if n) if norm(source) else False

def num(v):
    s = str(v or "").strip()
    if blank(s): return None
    s = re.sub(r"\b(US|CA|AU|NZ|HK|SG|MX|A|C|S|R)\s?(?=\$)", "", s)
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
def fig(x, like=""):
    """A reading written out in full, with the unit it has in the file."""
    s = str(like or ""); a = abs(x); t = "{:,.0f}".format(a) if a >= 1000 or a == int(a) else ("{:,.2f}".format(a) if a >= .01 else "%.4f" % a).rstrip("0").rstrip("."); m = re.search(r"[$\u20ac\u00a3\u00a5\u20b9]", s)
    return ("-" if x < 0 else "") + (m[0] if m else "") + t + ("%" if "%" in s else "")
def usd(x, c="$"): return "n/a" if x is None else ("-" if x < 0 else "") + c + "{:,}".format(int(round(abs(x), 6) + .5))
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

def who(n):
    """The owner of a next move. A job title that the file did not give is a suggestion, and says so."""
    return "%s (a suggestion, because no owner was read for it)" % n["owner"] if n.get("suggested") else n["owner"]
class Result:
    def __init__(self, module, title, today, files):
        self.d = {"version": VERSION, "module": module, "title": title, "date": today.isoformat(), "files": [os.path.basename(f) for f in files], "headline": "", "lines": [], "tables": [], "next": None, "limits": [], "rules": [], "signals": [], "facts": {}, "evidence": {}, "reads": []}
    def head(self, s): self.d["headline"] = s
    def say(self, s): self.d["lines"].append(s)
    def table(self, title, cols, rows, limit=25):
        full = "%s-%s.csv" % ((self.d.get("slot") or self.d["module"]).lower(), norm(re.sub(r" \([^)]*\)", "", title)).replace(" ", "-")[:60]); p = export(full, cols, rows if len(rows) > limit else [])
        if rows: self.d["tables"].append({"title": title, "cols": cols, "rows": [[cell(c) for c in r] for r in rows[:limit]], "more": max(0, len(rows) - limit), "full": p.replace(os.sep, "/")})
    def next(self, what, owner, by, about=None):
        self.d["next"] = {"what": what, "owner": owner, "by": by.isoformat()}
        if isinstance(owner, Sug): self.d["next"]["suggested"] = True
        if about: self.d["next"]["about"] = norm(about)
    def track(self, scope, label, names, found, checks=(), unsure=(), partly=()):
        """Keeps every name in the file and every finding, so that a later run can tell fixed from merely gone.
        names: (name, state). found: (name, what is wrong, owner, rules it rests on). checks: rules this file made possible.
        partly: (name, rule) for a record that this file does not allow to judge by that rule."""
        pt = {}
        for n, c_ in partly: pt.setdefault(norm(n), set()).add(c_)
        c = {}; al = {}; op = {}
        for n, st_ in names:
            k = norm(n)
            if k: c[k] = c.get(k, 0) + 1; al[k] = [cell(n), st_ or ""]
        for n, what, owner, need in found:
            k = norm(n)
            if not k: continue
            if k in op: op[k]["what"] += "; " + cell(what); op[k]["need"] = sorted(set(op[k]["need"]) | set(need))
            else: op[k] = {"name": cell(n), "what": cell(what), "owner": cell(owner) if not blank(owner) else "no owner", "need": sorted(need)}
        self.d.setdefault("track", {})[scope] = {"label": label, "all": al, "open": op, "n": sum(c.values()), "twice": sorted(k for k, x in c.items() if x > 1), "checks": sorted(checks), "unsure": sorted(norm(x) for x in unsure), "partly": {k: sorted(v) for k, v in pt.items() if k}}
    def limit(self, s): self.d["limits"].append(s)
    def rule(self, s): self.d["rules"].append(s)
    def signal(self, name, value, why): self.d["signals"].append({"signal": name, "value": value, "why": why})
    def fact(self, k, v): self.d["facts"][k] = v
    def evidence(self, dim, s): self.d["evidence"][dim] = s
    def read(self, m, s): self.d["reads"].append({"module": m, "what": s})

def spath(m): return os.path.join(DATA, "results", m + ".json")
def rd(p):
    """Reads one saved file. A damaged one is named, with the way out."""
    try:
        with open(p, encoding="utf-8") as f: d = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError): raise Err("the saved file %s is damaged. Move it out of the folder and run that file again. Earlier runs are still in %s." % (p, os.path.join(DATA, "results", "history")))
    return upgrade(d) if isinstance(d, dict) else d
def wr(p, d):
    """Writes beside the old file first, so that a run that is cut off never leaves half a file."""
    os.makedirs(os.path.dirname(p), exist_ok=True); t = "%s.%d.tmp" % (p, os.getpid())
    with open(t, "w", encoding="utf-8") as f: json.dump(d, f, indent=1, ensure_ascii=False)
    os.replace(t, p)
def upgrade(d):
    """Results saved before 1.3 wrote names without accents and other alphabets. Their keys are written the new way here."""
    if "version" in d or "module" not in d or "facts" not in d: return d
    for t in (d.get("track") or {}).values():
        ren = {k: norm(v[0]) or k for k, v in t.get("all", {}).items()}; ren.update({k: norm(v["name"]) or k for k, v in t.get("open", {}).items()})
        for x in ("all", "open"): t[x] = {ren.get(k, k): v for k, v in t.get(x, {}).items()}
        for x in ("twice", "unsure"): t[x] = [ren.get(k, k) for k in t.get(x, [])]
    for f in ("clients", "rev_by"):
        if isinstance(d["facts"].get(f), dict): d["facts"][f] = {company(v[0]) or norm(v[0]) or k: v for k, v in d["facts"][f].items()}
    return d
def load(m):
    p = spath(m); return rd(p) if os.path.exists(p) else None
OPEN = re.compile(r"^(?:[^:]{1,60}: )?(Columns left unread|These stages were counted as open|These stages have no age limit|Procedures were sorted into areas|\d+ procedures were sorted into areas|More than one column fits|The headings do not say which reading is the newest|Amounts such as .* were read as thousands .*Say whether|All NPS values are between 0 and 10, .*Say which)|could be read two ways")
def open_points(notes):
    """What must be settled before a result is final. Sample values are left out, so that two runs can be compared."""
    return sorted(re.sub(r" \((such as|values not shown)[^)]*\)", "", x) for x in notes if OPEN.search(x))
def like(x, now):
    """An unfinished result is compared only with one that has the same open points."""
    return not x.get("not_final") and not now or bool(now) and x.get("not_final") == now
def past(m):
    """Every stored result of a module, oldest first, the current one last."""
    h = os.path.join(DATA, "results", "history"); o = []
    for n in sorted(os.listdir(h)) if os.path.isdir(h) else []:
        if re.match(re.escape(m) + r"-\d{4}-\d\d-\d\d-\d+\.json$", n): o.append(rd(os.path.join(h, n)))
    o.sort(key=lambda x: x["date"]); c = load(m); return o + ([c] if c else [])
def before(m, today, key, now=None):
    """Latest result of a module from an earlier day that holds this fact and has the same open points as this run."""
    c = [x for x in past(m) if x["date"] < today.isoformat() and key in x["facts"] and like(x, now)]; return max(c, key=lambda x: x["date"]) if c else None
def fact(m, k, default=None):
    r = load(m); return r["facts"].get(k, default) if r else default
def fdate(r, k=None):
    """The day a fact was read from a file. A fact that was carried over keeps its own date."""
    return ((r.get("kept") or {}).get("facts") or {}).get(k, r["date"])
def ago(d, today):
    """Why a stored result was not used."""
    return "which is after the day of this file" if dt.date.fromisoformat(d) > today else "which is more than 45 days ago"
def fresh(m, today, days=90, k=None):
    r = load(m); return bool(r) and 0 <= (today - dt.date.fromisoformat(fdate(r, k))).days <= days
def keep(r, keys, scopes=(), signals=(), what=""):
    """Carries what an earlier run read from another kind of file, with its own date, so that one file does not erase the other."""
    old = load(r.d.get("slot") or r.d["module"])
    if not old: return
    ks = [k for k in keys if k in old["facts"] and k not in r.d["facts"]]; sc = [x for x in scopes if x in (old.get("track") or {}) and x not in (r.d.get("track") or {})]
    if not ks and not sc: return
    q = r.d.setdefault("kept", {"facts": {}, "scopes": [], "heads": {}}); on = fdate(old, ks[0]) if ks else ((old.get("kept") or {}).get("heads", {}).get(what) or [old["date"]])[0]
    for k in ks: r.d["facts"][k] = old["facts"][k]; q["facts"][k] = fdate(old, k)
    for x in sc: r.d.setdefault("track", {})[x] = old["track"][x]
    q["scopes"] += sc; r.d["signals"] += [x for x in old["signals"] if x["signal"] in signals and x not in r.d["signals"]]
    h = (old.get("kept") or {}).get("heads", {}).get(what) or [old["date"], (old.get("heads") or {}).get(what, "")]; q["heads"][what] = h
    if what: r.limit("The %s from %s stayed on file. They were not read again this time." % (what, on))

def latest_round():
    p = os.path.join(DATA, "rounds"); fs = sorted(f for f in os.listdir(p) if f.endswith(".json")) if os.path.isdir(p) else []
    return rd(os.path.join(p, fs[-1])) if fs else None
def gate_round():
    """The last scoring round that holds the AI gate. A round without Module 1 does not remove it."""
    p = os.path.join(DATA, "rounds"); fs = sorted(f for f in os.listdir(p) if f.endswith(".json")) if os.path.isdir(p) else []
    return next((x for x in (rd(os.path.join(p, f)) for f in reversed(fs)) if x.get("aeri")), None)
def gate_age(today):
    g = gate_round(); return (today - dt.date.fromisoformat(g["date"])).days if g else 0
# What each module really reads from another one. Only this decides whether a result is out of date.
def _dim(*ds): return lambda: {d: (((gate_round() or {}).get("cells") or {}).get("M01|" + d) or {}).get("band") for d in ds}
def _gate(*ds): return lambda: [((gate_round() or {}).get("aeri") or {}).get("band"), _dim(*ds)()]
def _late(): c = fact("OWED", "clients", {}) or {}; return {k: [v[5], 0 if v[4] <= 0 else 1 if v[4] <= 15 else 2 if v[4] <= 30 else 3 if v[4] <= 60 else 4] for k, v in c.items()}
def _offer():
    s = {norm(x) for x in fact("OWED", "slow", []) or []}; return sorted(norm(x) for x in (fact("M05", "expansion", []) or []) + [fact("M05", "top_client") or ""] if norm(x) in s)
def _sig(m, w): return lambda: sorted(x["why"] for x in (load(m) or {}).get("signals", []) if w in x["signal"])
F = lambda m, *ks: lambda: [fact(m, k) for k in ks]
def _have(m, *ks):
    """For the buyer questions: is the answer on file, and is it final. The first fact only has to be there. The value counts for people and for sources."""
    def f():
        d = load(m)
        if not d: return None
        x = d["facts"]; return {"there": [k for k in ks if k in x], "open": bool(d.get("not_final")), "value": [x.get(k) for k in ks if k in ("single_person", "untrusted_systems")]}
    return f
READS = {"M02": {"M01": _gate("Data Hygiene", "Process Clarity")}, "M03": {"M04": F("M04", "untrusted_systems")}, "M04": {"M01": _dim("Tool Stack Compatibility", "Data Hygiene")}, "M05": {"M01": _gate(), "OWED": _late}, "OWED": {"M05": _offer},
    "M06": {"M01": _dim("Pipeline and Forecast Reliability")}, "M07": {"M01": _gate("Data Hygiene", "Compliance Baseline"), "M04": F("M04", "untrusted_systems")}, "M08": {"M01": _dim("Financial Discipline"), "M06": F("M06", "pv2_band"), "M07": lambda: {k: v for k, v in fact("M07", "ai_uses", []) or [] if v in ("PAUSE", "WAIT")}, "M11": lambda: sorted(norm(x[0]) for x in fact("M11", "late_projects", []) or []), "OWED": F("OWED", "late", "over90", "cur")},
    "M09": {"M02": _have("M02", "single_person"), "M03": _have("M03", "huddle"), "M04": _have("M04", "tools", "untrusted_systems"), "M05": F("M05", "top_share", "top2_share"), "M06": _have("M06", "pv2"), "M07": _have("M07", "register"), "M08": _have("M08", "tracker"), "M12": _have("M12", "tiers"), "OWED": F("OWED", "over90")}, "M10": {"M01": _dim("Change Advocacy", "Communication Consistency"), "M11": F("M11", "pulse_ok")}, "M11": {"M01": _dim("Psychological Safety Provision", "Communication Consistency"), "M03": _sig("M03", "people metric"), "M10": F("M10", "failed_adoption")},
    "M12": {"M01": _dim("Compliance Baseline"), "M04": F("M04", "tools"), "M07": lambda: sorted(norm(x[0]) for x in fact("M07", "ai_uses", []) or [])}}
def said(m, reader):
    """A short mark of the facts of m that this reader uses. None when there is nothing to use."""
    f = READS.get(reader, {}).get(m); x = f() if f else None; e = lambda v: v is not False and v in (None, "", 0) or (isinstance(v, (list, dict)) and all(e(y) for y in (v.values() if isinstance(v, dict) else v)))
    return None if e(x) else hashlib.sha1(json.dumps(x, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
def store(res):
    d = res.d if isinstance(res, Result) else res; os.makedirs(os.path.join(DATA, "results", "history"), exist_ok=True); slot = d.get("slot") or d["module"]; p = spath(slot); old = rd(p) if os.path.exists(p) else None
    def aside(date):
        k = 1
        while True:
            h = os.path.join(DATA, "results", "history", "%s-%s-%02d.json" % (slot, date, k))
            if not os.path.exists(h): return h
            k += 1
    if old and old["date"] > d["date"] and old["date"] > (dt.date.today() + dt.timedelta(days=1)).isoformat() >= d["date"]: wr(aside(old["date"]), old); old = None; d["limits"].append("The result on file was dated in the future, so this one took its place.")
    if old and old["date"] > d["date"]: wr(aside(d["date"]), d); return False   # an earlier month that was loaded later goes behind the newer run
    if old: wr(aside(old["date"]), old)
    wr(p, d); d["saw"] = {m: said(m, slot) for m in READS.get(slot, {})}; wr(p, d); return True
def export(name, cols, rows):
    if QUIET: return os.path.join(DATA, "lists", name)
    if not rows:   # nothing to list now, so a list from an earlier run must not stay behind
        p = os.path.join(DATA, "lists", name)
        if os.path.exists(p): os.remove(p)
        return p
    os.makedirs(os.path.join(DATA, "lists"), exist_ok=True); p = os.path.join(DATA, "lists", name)
    first = lambda v: str(v).lstrip()[:1]; safe = lambda v: ("'" + str(v)) if first(v) in ("=", "+", "@") or str(v)[:1] in ("\t", "\r") or (first(v) == "-" and num(v) is None) else v
    with open(p, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(cols); w.writerows([[safe(c) for c in r] for r in rows])
    return p
