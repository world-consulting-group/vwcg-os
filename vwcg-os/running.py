# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Module 13: the running of the company. Work, weekly actions, exceptions, agendas, calendar and the chain."""
import datetime as dt, html, json, os, re
from toolkit import *
W = lambda n: os.path.join(DATA, n + ".json")
def get(n): return rd(W(n)) if os.path.exists(W(n)) else []
def put(n, x): wr(W(n), x)
def day(s, what="date"):
    try: return dt.date.fromisoformat(str(s))
    except ValueError: raise Err("%s must look like 2027-01-31" % what)
def same(a, b): return norm(a) == norm(b)
def find(xs, i):
    for x in xs:
        if str(x["id"]) == str(i): return x
    raise Err("nothing with number %s" % i)

def results(): return [r for r in (load(x) for x in SLOTS) if r]
SLOTS = ["M%02d" % i for i in range(1, 6)] + ["OWED"] + ["M%02d" % i for i in range(6, 14)]
def effects(mods):
    """Every signal on file, passed through the published routes."""
    out = []
    for r in results():
        for s in r["signals"]:
            for q in mods[r["module"]]["routes"]:
                if q["signal"] == s["signal"] and q["to"] != r["module"] and (s["value"] not in ("red", "amber", "green") or q["cond"].startswith(str(s["value"]))): out.append({"from": r["module"], "signal": s["signal"], "why": s["why"], "to": q["to"], "does": re.sub(r"\s*\((?:spine )?RT-[^)]*\)", "", q["does"]), "pb": q["pb"]})
    return out
# Which later run uses a stored result, and for what
USES = {"M02": [("M09", "who covers the work that only one person can do")], "M03": [("M11", "a red people number, if you have one"), ("M09", "proof that the company runs on numbers")], "M04": [("M03", "which numbers come from a bad source"), ("M07", "which AI uses read bad data"), ("M12", "whether every tool on the software list has its data recorded"), ("M09", "data questions a buyer will ask")], "M05": [("OWED", "which of these clients pay late"), ("M09", "concentration in one client")], "OWED": [("M05", "which good clients pay late"), ("M08", "how long the cash lasts"), ("M09", "money that may never be paid")],
        "M06": [("M08", "whether projects that depend on sales may grow"), ("M09", "proof of pipeline discipline")], "M07": [("M08", "money for projects that carry the name of an AI use"), ("M12", "AI uses with no data recorded"), ("M09", "proof of AI control")], "M08": [("M09", "proof of spending control")], "M10": [("M11", "launches that too few people use")], "M11": [("M08", "projects that wait for a hire"), ("M10", "whether more surveys are allowed")], "M12": [("M09", "proof of compliance")], "M01": [("M02", "whether AI may draft procedures"), ("M04", "whether clean data comes before AI"), ("M05", "how far AI may act on a flag"), ("M07", "what AI may do"), ("M08", "who signs an exception"), ("M10", "how long a change needs"), ("M06", "how strict the stage limits are"), ("M11", "what to ask in the next survey"), ("M12", "how strictly customer data is handled")]}
FILES = {"M01": "Answers on the 14 dimensions", "M02": "List of procedures", "M03": "Weekly scorecard", "M04": "Two customer exports", "M05": "Clients with revenue", "OWED": "Unpaid invoices or an aging report", "M06": "Deals from the CRM", "M07": "List of AI tools in use", "M08": "Projects with budgets", "M09": "Earnings lines", "M10": "Changes with go-live dates", "M11": "Survey results or open roles", "M12": "List of data and where it lives"}
MARK = {"example": "EXAMPLE. These results belong to an invented company, so nothing below is about a real one. Its days are counted to a fixed date."}
def uses(m):
    """Which files would use this result. A customer list and a list of software are both module 4, and they answer different questions."""
    f = (load(m) or {}).get("facts", {}) if m == "M04" else {}
    return [(t, w) for t, w in USES.get(m, []) if m != "M04" or ("tools" in f if t == "M12" else "checked_systems" in f or t == "M09")]
def nm(mods, slot): return "%s%s" % (mods["M05" if slot == "OWED" else slot]["name"], ", money owed" if slot == "OWED" else "")
def why_used(m, t): return next((w for x, w in USES.get(m, []) if x == t), "what it says now")
def stale():
    """Results that rest on another module whose findings have changed since. Only facts that are really read count."""
    rs = {r.get("slot") or r["module"]: r for r in results()}
    return [(m, t, why_used(m, t)) for t in rs for m in READS.get(t, {}) if "saw" in rs[t] and (rs[t]["saw"].get(m) != said(m, t))]
def unknown_age():
    """Results from before 1.3 that used another module. They hold no mark, so nobody can say whether they are out of date."""
    return [r.get("slot") or r["module"] for r in results() if "saw" not in r and any(x["module"] != r["module"] for x in r.get("reads", []))]
def marks(mods, today=None, only=None):
    """What a reader must know before any stored result: invented, not final, out of date, or resting on old scores."""
    rs = [r for r in results() if only is None or (r.get("slot") or r["module"]) in only]; L = [MARK["example"], ""] if example() else []
    nf = [nm(mods, r.get("slot") or r["module"]) for r in rs if r.get("not_final")]
    if nf: L += ["NOT FINAL: %s. The numbers from there can still change. Settle the open points in that result and run it again." % "; ".join(nf), ""]
    old = [x for x in stale() if only is None or x[1] in only]
    if old: L += ["OUT OF DATE: %s. Run %s again before you act on it." % ("; ".join("%s, because %s changed" % (nm(mods, t), " and ".join(nm(mods, m) for m, t2, _ in old if t2 == t)) for t in dict.fromkeys(x[1] for x in old)), "it" if len({x[1] for x in old}) == 1 else "them"), ""]
    ua = [x for x in unknown_age() if only is None or x in only]
    if ua: L += ["CANNOT BE CHECKED: %s. An older version saved this, so nobody can tell whether it is out of date. Run %s once more." % ("; ".join(nm(mods, x) for x in ua), "it" if len(ua) == 1 else "them"), ""]
    aged = [(r.get("slot") or r["module"], r["date"]) for r in rs if today and (today - day(r["date"])).days >= 28]
    if aged: L += ["FOUR WEEKS OLD OR MORE: %s. Load a new export before you act on it." % "; ".join("%s, from %s" % (nm(mods, x), d) for x, d in aged), ""]
    if today and gate_age(today) > 92: L += ["The scores that decide what AI may do are %d days old. The published rhythm is every quarter, so score Module 1 again." % gate_age(today), ""]
    return L
def example(): return os.path.basename(DATA).endswith("-example")
def choices(d):
    """What was chosen when a result was made, so that the next run can be made the same way."""
    return "; ".join("%s = %s" % (k, "; ".join("%s is %s" % q for q in v.items()) if isinstance(v, dict) else v) for k, v in (d.get("options") or {}).items())
def chain(mods):
    rs = results(); L = ["# How one finding moves through the company", ""]
    if not rs: raise Err("no module has run yet. Give the first file with: vwcg.py look FILE")
    L += marks(mods); at = len(L)
    fx = effects(mods); reads = [(x["module"], r["module"], x["what"]) for r in rs for x in r["reads"] if x["module"] != r["module"]]
    old = stale()
    if old: L += ["## Out of date: run these again", "", "The module on the left has new findings since the one on the right ran. Until you run it again, the lines below may repeat something that is already fixed.", "", "| New findings in | Run again | For |", "| --- | --- | --- |"] + ["| %s %s | %s %s | %s |" % (m, mods["M05" if m == "OWED" else m]["name"], t, mods["M05" if t == "OWED" else t]["name"], w) for m, t, w in old] + [""]
    ch = [(t, choices(load(t))) for t in dict.fromkeys(x[1] for x in old) if choices(load(t))]
    if ch: L += ["Make the same choices as last time:", ""] + ["- %s %s: %s." % (t, nm(mods, t), c) for t, c in ch] + [""]
    if fx:
        L += ["## Published routes that fired", "", "| Found in | What | Now changes | How |", "| --- | --- | --- | --- |"] + ["| %s %s | %s | %s %s | %s |" % (e["from"], mods[e["from"]]["name"], cell(e["why"]), e["to"], mods[e["to"]]["name"], cell(e["does"])) for e in fx] + [""]
    if reads: L += ["## Results that used another module's finding", "", "| Came from | Used in | What it changed |", "| --- | --- | --- |"] + ["| %s %s | %s %s | %s |" % (a, mods[a]["name"], b, mods[b]["name"], cell(w)) for a, b, w in dict.fromkeys(reads)] + [""]
    have = {r.get("slot") or r["module"] for r in rs}; nxt = [("M05" if m == "OWED" else m, "M05" if t == "OWED" else t, w) for m in sorted(have) if m != "M01" or gate_round() for t, w in uses(m) if t not in have]
    if nxt: L += ["## Run these next, because they will use what you just found", "", "| Found in | Used by | For |", "| --- | --- | --- |"] + ["| %s %s | %s %s | %s |" % (m, mods[m]["name"], t, mods[t]["name"], w) for m, t, w in nxt] + [""]
    n = len({(e["from"], e["to"]) for e in fx} | {(a, b) for a, b, _ in reads}); L.insert(at, "Modules with results: %d. Pairs of modules where one changes the other: %d." % (len({r["module"] for r in rs}), n)); L.insert(at + 1, ""); return "\n".join(L)

# ---- what changed since an earlier run
NUMS = {"M02": [("coverage", "Core processes written", "%", 1)], "M04": [("parity_gap_pct", "Gap between the two customer lists", "%", 0)], "M05": [("revenue_at_risk", "Revenue with clients in red or amber", "$", 0), ("top_share", "Largest client's share of revenue", "%", 0)], "OWED": [("late", "Money past due", "$", 0), ("over90", "Money more than 90 days late", "$", 0)], "M06": [("clean_pipeline", "Pipeline that passes the rules", "$", 1), ("hygiene", "Pipeline hygiene", "%", 1), ("win_rate", "Win rate", "%", 1), ("pv2", "Pipeline velocity a day", "$", 1)], "M08": [("frozen_money", "Money in frozen projects", "$", 0), ("runway", "Months of cash", "", 1)], "M09": [("open_questions", "Buyer questions with no answer", "", 0)], "M11": [("pulse_rate", "Survey response", "%", 1)]}
def changes(slot, start=None):
    """The latest run of one module against an earlier day. None when there is nothing to compare."""
    ps = past(slot)
    if not ps: return None
    cur = ps[-1]; old = [p for p in ps if p["date"] < cur["date"] and (not start or p["date"] <= start.isoformat()) and like(p, cur.get("not_final"))]; kf = (cur.get("kept") or {}).get("facts", {}); ks = (cur.get("kept") or {}).get("scopes", [])
    if not old: return None
    o = {"slot": slot, "module": cur["module"], "title": cur["title"], "now": cur["date"], "then": old[-1]["date"], "cleared": [], "open": [], "new": [], "gone": [], "unsure": [], "nums": [], "warn": [], "same": 0}; b = old[-1]
    for k, lab, u, up in NUMS.get(slot, []):
        x, y = b["facts"].get(k), cur["facts"].get(k)
        if x is None or y is None or k in kf: continue
        c0, c1 = b["facts"].get("cur"), cur["facts"].get("cur")
        if u == "$" and (c0 or "$") != (c1 or "$"): o["warn"].append("%s was in %s and is now in %s, so the two were not compared." % (lab, c0 or "$", c1 or "$")); continue
        f = (lambda v: usd(v, c1 or "$")) if u == "$" else pct if u == "%" else (lambda v: "%g" % v); o["nums"].append([lab, f(x), f(y), "no change" if abs(x - y) < 1e-9 else "better" if (y > x) == bool(up) else "worse"])
    c0_, c1_ = b.get("options") or {}, cur.get("options") or {}; st0, st1 = ({norm(x): k for k in ("won", "lost", "early", "proposal", "open") for x in re.split(r"[;,]", str(o_.get(k) or "")) if x.strip()} for o_ in (c0_, c1_)); swap = sorted(x for x in st0 if x in st1 and st0[x] != st1[x]) or sorted(x for x in set(st0) ^ set(st1) if x in (b["facts"].get("stages") or []) and x in (cur["facts"].get("stages") or []))
    if swap: o["warn"].append("These stages were given another meaning than in the earlier run: %s. So nothing that left the list is called fixed. Run both files with the same meanings." % ", ".join("\"%s\"" % x for x in swap[:6]))
    if c0_ and c0_.get("goal") != c1_.get("goal"): o["warn"].append("The goal was %s in the earlier run and is %s now." % (c0_.get("goal") or "the usual 80", c1_.get("goal") or "the usual 80"))
    tr = cur.get("track") or {}; seen = False
    for sc, n in tr.items():
        if sc in ks: seen = True; continue   # not read from a file this time
        prev = [p for p in old if sc in (p.get("track") or {}) and sc not in (p.get("kept") or {}).get("scopes", [])]
        if not prev: continue
        seen = True; p = prev[-1]["track"][sc]; lost = [c for c in p["checks"] if c not in n["checks"]]
        if p["n"] >= 4 and n["n"] < p["n"] / 2: o["warn"].append("The new file holds %d %s and the earlier one held %d. It may be a partial export, so do not read anything that is missing as solved." % (n["n"], n["label"], p["n"]))
        for k, f in p["open"].items():
            row = {"name": f["name"], "was": f["what"], "owner": f["owner"], "label": n["label"]}
            if k in p["twice"] or k in n["twice"]: row["why"] = "the name appears more than once"; o["unsure"].append(row); continue
            if k in n["open"]:
                first = prev[-1]["date"]; pro = None
                for q in reversed(prev):
                    if k not in q["track"][sc]["open"]: break
                    first = q["date"]; nx = q.get("next") or {}
                    if nx.get("about") == k: pro = nx
                row.update(what=n["open"][k]["what"], owner=n["open"][k]["owner"], first=first, days=(day(cur["date"]) - day(first)).days, promised=pro["by"] if pro else ""); o["open"].append(row)
            elif k not in n["all"]: row["why"] = "no longer on the list. Check that the money arrived" if slot == "OWED" else "no longer in the file"; o["gone"].append(row)
            elif swap: row["why"] = "the stage names were read another way this time"; o["unsure"].append(row)
            elif k in n["unsure"]: row["why"] = "the new file does not have enough to judge it"; o["unsure"].append(row)
            elif [c for c in f["need"] if c in lost]: row["why"] = "the new file has no column for: " + ", ".join(c for c in f["need"] if c in lost); o["unsure"].append(row)
            elif set(f["need"]) & set((n.get("partly") or {}).get(k, [])) and n["all"][k][1] not in ("closed won",): row["why"] = "the new file does not say: " + ", ".join(sorted(set(f["need"]) & set(n["partly"][k]))); o["unsure"].append(row)
            else: row["state"] = n["all"][k][1] or ("target changed" if slot == "M03" and moved(prev[-1], cur, k) else ""); o["cleared"].append(row)
        if lost: o["warn"].append("The new file has no column for %s, so that rule was not checked this time." % " and ".join(lost))
        o["new"] += [{"name": f["name"], "what": f["what"], "owner": f["owner"], "label": n["label"], "known": k in p["all"]} for k, f in n["open"].items() if k not in p["open"]]
        g = {norm(x["name"]) for x in o["gone"]}; w = {norm(x["name"]) for x in o["new"] if not x["known"]}
        for x, y in alike(g | w):
            if (x in g) != (y in g): o["warn"].append("\"%s\" and \"%s\" may be one record that was renamed." % (cell(p["all"].get(x, n["all"].get(x, [x]))[0]), cell(p["all"].get(y, n["all"].get(y, [y]))[0])))
    if tr and not seen and not any(p.get("track") for p in old): o["warn"].append("The earlier run was made with version 1.0, which did not keep each finding. Only numbers can be compared. Single findings can be followed from this run on.")
    if any("partial export" in w or "was not checked this time" in w or "another meaning" in w for w in o["warn"]): o["nums"] = [n[:3] + ["not comparable"] for n in o["nums"]]
    off = [x for x in o["cleared"] if x["state"] in OFF]
    if off: o["nums"] = [n[:3] + ["changed, but not a gain, because %d %s off the list without being fixed" % (len(off), "is" if len(off) == 1 else "are") if n[3] == "better" else n[3]] for n in o["nums"]]
    o["open"].sort(key=lambda x: (x["promised"] or "9999", -x["days"])); return o
OFF = {"closed lost": "the deal was lost", "left": "the client left", "stopped": "the project was stopped", "finished": "the project was finished", "closed": "the deal was closed, and the file does not say won or lost", "retired": "it is no longer in use", "target changed": "the target was changed"}   # gone from the list without being fixed
def moved(b, c, k):
    """True when the target of a number is another one now. Results before 1.3 kept targets only for numbers in red or amber."""
    x = (b["facts"].get("targets") or {}).get(k); y = (c["facts"].get("targets") or {}).get(k)
    if x is None: x = next((q[4] for q in b["facts"].get("huddle", []) if norm(q[1]) == k), None)
    return x is not None and y is not None and abs(x - y) > 1e-9
def tally(o):
    z = sum(x["state"] in OFF for x in o["cleared"]); why = " or ".join(sorted({OFF[x["state"]] for x in o["cleared"] if x["state"] in OFF})); a = [len(o["cleared"]) - z, len(o["open"]), z, len(o["gone"]), len(o["unsure"])]; n = sum(a)
    w = ["%d fixed", "%d still open", "%d off the list because " + why + ", not fixed", "%d no longer on the list, so check that the money arrived" if o["slot"] == "OWED" else "%d no longer in the file, so nobody knows", "%d cannot be judged from this file, so do not say that it was or was not fixed"]
    return ("Of the %d problem%s found then: %s" % (n, "" if n == 1 else "s", "; ".join(t % x for t, x in zip(w, a) if x)) if n else "No problem was open then") + ". New: %d" % len(o["new"])
def lateness(x, today): return "" if not x["promised"] else "was due %s, %d days late" % (x["promised"], (today - day(x["promised"])).days) if x["promised"] < today.isoformat() else "due %s" % x["promised"]
def cut(L_, rows): return rows + (["%d more not shown here." % (L_ - 30), ""] if L_ > 30 else [])
def since(mods, today, start=None):
    if not results(): raise Err("nothing is loaded yet. Start with: vwcg.py look FILE")
    cs = [c for c in (changes(s, start) for s in SLOTS) if c]; alone = [r["title"] for r in results() if (r.get("slot") or r["module"]) not in {c["slot"] for c in cs}]
    if not cs: raise Err("there is only one day of results%s, so nothing can be compared yet. Run the same kind of file again after some time has passed." % (" up to that date" if start else ""))
    A = lambda k: [(c, x) for c in cs for x in c[k]]; op = sorted(A("open"), key=lambda q: (q[1]["promised"] or "9999", -q[1]["days"]))
    L = ["# What changed since the last run", "", "**%s.**" % ("; ".join("%s, %s against %s: %s" % (c["title"], c["now"], c["then"], tally(c)) for c in cs) if len(cs) < 3 else "Across %d checks: fixed or closed %d, still open %d, new %d, no longer in the file %d" % (len(cs), len([1 for _, x in A("cleared") if x["state"] not in OFF]), len(op), len(A("new")), len(A("gone")))), ""]; L[2:2] = marks(mods, today)
    left = [x for _, x in A("cleared") if x["state"] in OFF]; done = [x for _, x in A("cleared") if x["state"] not in OFF]
    skip = [r["title"] for r in results() if r.get("not_final") and (r.get("slot") or r["module"]) not in {c["slot"] for c in cs}]
    if skip: L += ["Not compared, because the result is not final and no earlier one has the same open points: %s." % ", ".join(skip), ""]
    ws = [w for c in cs for w in c["warn"]]
    if ws: L += ["**Check this first.** " + " ".join(dict.fromkeys(ws)), ""]
    if op: L += ["## Still open", ""] + cut(len(op), table(["What", "Problem", "Who can answer", "Found", "Days open", "Promise"], [[x["name"], x["what"], x["owner"], x["first"], (today - day(x["first"])).days, lateness(x, today) or "no date was set"] for _, x in op][:30]))
    if done: L += ["## Fixed or closed", ""] + cut(len(done), table(["What", "Problem before", "Now"], [[x["name"], x["was"], x["state"] or "passes the check"] for x in done][:30]))
    if left: L += ["## Off the list, which is not the same as fixed", ""] + cut(len(left), table(["What", "Problem before", "Now"], [[x["name"], x["was"], x["state"]] for x in left][:30]))
    if A("gone"): L += ["## No longer in the file, which is not the same as fixed", ""] + cut(len(A("gone")), table(["What", "Problem before", "Who can answer", "Note"], [[x["name"], x["was"], x["owner"], x["why"]] for _, x in A("gone")][:30]))
    if A("unsure"): L += ["## Cannot tell", ""] + cut(len(A("unsure")), table(["What", "Problem before", "Why"], [[x["name"], x["was"], x["why"]] for _, x in A("unsure")][:30]))
    if A("new"): L += ["## New", ""] + cut(len(A("new")), table(["What", "Problem", "Who can answer"], [[x["name"], x["what"], x["owner"]] for _, x in A("new")][:30]))
    ns = [[c["title"]] + n for c in cs for n in c["nums"]]
    if ns: L += ["## Numbers", ""] + table(["Check", "Number", "Before", "Now", ""], ns)
    meet = today + dt.timedelta(days=-today.weekday() % 7); L += ["## Next move", ""]
    if op: x = op[0][1]; L += ["Put \"%s\" first on the next agenda and ask what blocks it. **Owner:** %s. **By:** %s." % (x["name"], x["owner"] if x["owner"] != "no owner" else "name an owner first", meet.isoformat()), ""]
    elif A("gone"): x = A("gone")[0][1]; L += ["Find out why \"%s\" is no longer in the file. **Owner:** %s. **By:** %s." % (x["name"], x["owner"] if x["owner"] != "no owner" else "name an owner first", meet.isoformat()), ""]
    else: L += ["None needed from this comparison.", ""]
    L += ["## What this could not tell", "", "- Why something is still open. A name shows who can answer, not whose fault it is."] + (["- Not compared, because there is only one day of results: %s." % ", ".join(alone)] if alone else []) + ["", "General business information, provided as is. Not professional advice. Check it before you act. See DISCLAIMER.md.", ""]
    return "\n".join(L)

# ---- work: open, running, met, missed, escalated, closed
def weeks(own):
    m = re.search(r"(\d+)\s*week", own); return int(m[1]) if m else 4
def work_sync(run, wait, scored=()):
    """scored: every signal this round could judge. Proposed work whose cause was judged and is gone is withdrawn."""
    ws = get("work"); now = {e["pb"] for e in run + wait}
    for w in ws:
        if w["state"] == "proposed" and w["pb"] not in now and w["why"] and all(x in scored or x.startswith("AI Readiness") and "AI Readiness" in scored or any(x.startswith(y) for y in scored if y.endswith(" ")) for x in w["why"]): w["state"] = "withdrawn"; w["log"].append("withdrawn, because its cause is gone in the new scores")
    live = {w["pb"] for w in ws if w["state"] in ("proposed", "running", "escalated")}; n = 0
    for e in run + wait:
        if e["pb"] in live:
            w = next(w for w in ws if w["pb"] == e["pb"] and w["state"] in ("proposed", "running", "escalated")); new = [x for x in e["why"] if x not in w["why"]]
            if new: w["why"] += new; w["log"].append("also triggered by " + ", ".join(new))
            continue
        ws.append({"id": max([w["id"] for w in ws] or [0]) + 1, "pb": e["pb"], "name": e["name"], "why": list(e["why"]), "role": e["owner"], "owner": "", "weeks": weeks(e["own"]), "outcome": e["outcome"], "url": e["url"], "safety": e["safety"], "state": "proposed", "log": []}); n += 1
    put("work", ws); return n
def work_start(i, who, today):
    ws = get("work"); w = find(ws, i)
    if w["state"] != "proposed": raise Err("work %s is already %s" % (i, w["state"]))
    if not who: raise Err("name the person with --owner")
    busy = [x for x in ws if x["state"] in ("running", "escalated") and same(x["owner"], who) and not x["safety"]]
    if len(busy) >= 3 and not w["safety"]: raise Err("%s already runs three: %s. Finish one, or give this to someone else." % (who, "; ".join(x["name"] for x in busy)))
    w.update(state="running", owner=who, start=today.isoformat(), due=(today + dt.timedelta(weeks=w["weeks"])).isoformat()); w["log"].append("confirmed %s" % today); put("work", ws); return w
def work_drop(i, reason, today):
    ws = get("work"); w = find(ws, i)
    if w["state"] != "proposed": raise Err("work %s is %s. Only proposed work can be dropped" % (i, w["state"]))
    if not reason: raise Err("say why it is dropped with --reason")
    if w["safety"]: raise Err("safety work cannot be dropped. It goes away when a new score clears its cause")
    w["state"] = "withdrawn"; w["log"].append("dropped %s: %s" % (today, reason)); put("work", ws); return w
def work_close(i, result, by, today):
    ws = get("work"); w = find(ws, i)
    if w["state"] not in ("running", "escalated"): raise Err("work %s is %s, not running" % (i, w["state"]))
    if not by or same(by, w["owner"]): raise Err("someone other than %s must check the result. Use --by NAME" % w["owner"])
    if result == "met": w["state"] = "closed"; w["log"].append("met, checked by %s, %s" % (by, today))
    elif result == "missed": w["state"] = "escalated"; w["log"].append("missed, checked by %s, %s. Goes to the owner's manager and the next quarter plan." % (by, today))
    else: raise Err("--result must be met or missed")
    put("work", ws); return w

# ---- weekly actions
def act_add(what, owner, by, today):
    if not owner or not by: raise Err("an action needs --owner and --by")
    xs = get("actions"); d = day(by, "--by")
    if d < today: raise Err("the deadline is in the past")
    x = {"id": max([a["id"] for a in xs] or [0]) + 1, "what": what, "owner": owner, "by": d.isoformat(), "made": today.isoformat(), "state": "open", "note": ""}; xs.append(x); put("actions", xs); return x
def act_set(i, state, who, note, today, by=None):
    xs = get("actions"); x = find(xs, i)
    if x["state"] == "done": raise Err("action %s is already done" % i)
    if state == "done" and (not who or same(who, x["owner"])): raise Err("someone other than %s must confirm it. Use --checked NAME" % x["owner"])
    if state == "carried" and not note: raise Err("a carried action needs a reason. Use --reason")
    if state == "carried":
        if not by: raise Err("a carried action needs a new date. Use --by")
        if day(by, "--by") < today: raise Err("the new date is in the past")
        x.setdefault("was_by", x["by"]); x["by"] = day(by).isoformat()
    x.update(state=state, note=note or "", closed=today.isoformat(), checked=who or ""); put("actions", xs); return x

# ---- exceptions
def exc_add(rule, reason, asked, approved, end, today, renew=None):
    e = day(end, "--end"); xs = get("exceptions")
    for v, n in ((rule, "--rule"), (reason, "--reason"), (asked, "--asked"), (approved, "--approved")):
        if not v: raise Err("an exception needs " + n)
    if same(asked, approved): raise Err("nobody can approve their own exception")
    if e <= today or (e - today).days > 90: raise Err("the end date must fall within the next 90 days")
    if re.search(r"\b(safety|ai|a i|bots?|chatbots?|models?|machine learning|automation|assistant|gate|lock(ed)?|paused?|kill switch|incidents?|accuracy|privacy|personal data|patients?|medical|health|pia|impact assessment|confidential|sensitive|(customer|client|staff|employee) (data|files?|records?)|payroll|salar(y|ies)|chat ?gpt|gpt|copilot|claude|gemini|llms?|human|unreviewed|without (a |any )?(person|review|check\w*|approval)|restricted|classification|evidence rule|artificial intelligence|language models?|foundation models?|gen ?ai|generative|module 1|readiness|scoring|scores?)\b", norm(rule)): raise Err("no exception is possible for a safety limit. That covers what AI may do, pauses and locks, privacy reviews, incidents and restricted data. If this rule is about something else, name it without those words")
    prior = [x for x in xs if same(x["rule"], rule)]
    if len(prior) >= 2: raise Err("this rule already had an exception and one renewal. Change the rule at the next quarterly review.")
    if prior and not same(prior[-1]["approved"], approved): raise Err("a renewal needs the same approver: %s" % prior[-1]["approved"])
    x = {"id": max([a["id"] for a in xs] or [0]) + 1, "rule": rule, "reason": reason, "asked": asked, "approved": approved, "from": today.isoformat(), "end": e.isoformat(), "renewal": bool(prior)}; xs.append(x); put("exceptions", xs); return x

def table(cols, rows): return ["| " + " | ".join(cols) + " |", "|" + " --- |" * len(cols)] + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows] + [""]
def monday(mods, today):
    if not results() and not get("work") and not get("actions"): raise Err("nothing is loaded yet, so there is no agenda. Start with: vwcg.py look FILE")
    meet = today + dt.timedelta(days=-today.weekday() % 7)   # the coming Monday, or today if it is one
    L = ["# Monday agenda, %s" % meet.isoformat(), "", "Say the number, the cause and the plan. One round of questions. Write down one owner and one deadline. Then move on.", ""]; L += marks(mods, today); k = load("M03"); n = 0; bs_ = fact("M04", "untrusted_systems", [])
    if bs_: L += ["Customer lists that failed their check: %s. Treat every number from there with care until that is settled." % ", ".join(cell(x) for x in bs_), ""]
    old_ = sorted(((c, x) for c in (changes(s) for s in SLOTS) if c for x in c["open"] if (x["promised"] and x["promised"] < today.isoformat()) or x["days"] >= 14), key=lambda q: (q[1]["promised"] or "9999", -q[1]["days"]))
    if old_: L += ["## Promised before and still open", ""] + table(["What", "Problem", "Owner", "Open since", "Promise"], [[x["name"], x["what"], x["owner"], x["first"], lateness(x, today) or "no date was set"] for _, x in old_[:5]]) + (["%d more in the comparison with the last run." % (len(old_) - 5), ""] if len(old_) > 5 else []); n += len(old_)
    if k and k["facts"].get("huddle"):
        L += ["## Numbers", ""] + table(["Colour", "Number", "Owner", "Now", "Target", "Why", "Module that fixes it"], [[c.upper(), m, o, sh[0] if sh else fig(x), sh[1] if sh else fig(t), w, next((e["to"] + " " + mods[e["to"]]["name"] for e in effects(mods) if e["from"] == "M03" and e["why"] == m and e["to"] != "M03"), "none")] for c, m, o, x, t, w, *sh in k["facts"]["huddle"]]); n += len(k["facts"]["huddle"])
        age = (today - dt.date.fromisoformat(k["date"])).days
        if age > 7: L += ["These readings are %d days old. Load this week's scorecard first." % age, ""]
    end = meet + dt.timedelta(days=7); due = [[r.get("slot") or r["module"], r["next"]["what"], who(r["next"]), r["next"]["by"], "LATE" if dt.date.fromisoformat(r["next"]["by"]) < today else ""] for r in results() if r.get("next") and dt.date.fromisoformat(r["next"]["by"]) <= end and not move_done(r)]
    later = sorted((r["next"]["by"], r.get("slot") or r["module"]) for r in results() if r.get("next") and dt.date.fromisoformat(r["next"]["by"]) > end and not move_done(r))
    if due: L += ["## Next moves due by %s" % end.isoformat(), ""] + table(["Module", "Move", "Owner", "By", ""], sorted(due, key=lambda x: x[3])); n += len(due)
    if later: L += ["Next moves that are due later: %s." % ", ".join("%s by %s" % (m, b) for b, m in later), ""]
    ws = [w for w in get("work") if w["state"] in ("running", "escalated")]; late = [w for w in ws if w["due"] <= end.isoformat() or w["state"] == "escalated"]
    if late: L += ["## Work due or missed", ""] + table(["No.", "Work", "Owner", "Due", "State"], [[w["id"], w["name"], w["owner"], w["due"], "LATE" if w["due"] < today.isoformat() else w["state"]] for w in late]); n += len(late)
    op = [a for a in get("actions") if a["state"] in ("open", "carried")]
    if op: L += ["## Open actions", ""] + table(["No.", "Action", "Owner", "By", ""], [[a["id"], a["what"], a["owner"], a["by"], "; ".join(x for x in ("LATE" if a["by"] < today.isoformat() else "", "carried: " + a["note"] if a["state"] == "carried" else "") if x)] for a in sorted(op, key=lambda a: a["by"])]); n += len(op)
    c = load("M10"); ch = [x for x in (c["facts"].get("dates", []) if c else []) if today.isoformat() <= x[0] <= end.isoformat()]
    if ch: L += ["## Change steps this week", ""] + table(["Date", "Change", "Do this"], ch); n += len(ch)
    gone_ = [x for x in get("exceptions") if today - dt.timedelta(days=14) <= dt.date.fromisoformat(x["end"]) < today and not any(same(y["rule"], x["rule"]) and y["end"] > x["end"] for y in get("exceptions"))]
    if gone_: L += ["## Exceptions that have ended, so the rule applies again", ""] + table(["Rule", "Ended", "Asked by"], [[x["rule"], x["end"], x["asked"]] for x in gone_]); n += len(gone_)
    ex = [x for x in get("exceptions") if today <= dt.date.fromisoformat(x["end"]) <= today + dt.timedelta(days=14)]
    if ex: L += ["## Exceptions that end within 14 days", ""] + table(["Rule", "Ends", "Asked by"], [[x["rule"], x["end"], x["asked"]] for x in ex]); n += len(ex)
    prop = [w for w in get("work") if w["state"] == "proposed" and w["safety"]]
    if prop: L += ["## Safety work not started", ""] + table(["No.", "Work", "Because"], [[w["id"], w["name"], ", ".join(w["why"])] for w in prop]); n += len(prop)
    more = [w for w in get("work") if w["state"] == "proposed" and not w["safety"]]
    if more: L += ["## Proposed work that waits for a yes", ""] + table(["No.", "Work", "Because"], [[w["id"], w["name"], ", ".join(w["why"])] for w in more[:5]]) + (["%d more on the work list." % (len(more) - 5), ""] if len(more) > 5 else []); n += len(more)
    if not n:
        still = [(r, sum(len(t["open"]) for t in (r.get("track") or {}).values())) for r in results()]; still = [(r, q) for r, q in still if q]
        if still: L += ["Nothing falls due this week. These findings are still open: %s. Pick one, or cancel the meeting." % "; ".join("%s %d" % (nm(mods, r.get("slot") or r["module"]), q) for r, q in still), ""]
        else: L += ["Nothing is amber, red, late or due in what was loaded. Cancel the meeting.", ""]
    old = [r["module"] for r in results() if (today - dt.date.fromisoformat(r["date"])).days > 90]
    if old: L += ["Out of date, run again: %s." % ", ".join(old), ""]
    return "\n".join(L)
def move_done(r):
    m = (get("moves") or {}).get(r.get("slot") or r["module"]); return bool(m) and m["what"] == r["next"]["what"] and m["by"] == r["next"]["by"]
def move_set(slot, who, today):
    """A next move that somebody else has confirmed as done. It leaves the agenda. The finding itself stays open until a new file shows it."""
    r = load(slot.upper())
    if not r or not r.get("next"): raise Err("no next move is on file for %s.%s" % (slot, "" if example() else " For the sample, add --example"))
    if not who or any(same(who, x) for x in [r["next"]["owner"]] + re.split(r"\s+and\s+", r["next"]["owner"], flags=re.I)): raise Err("someone other than %s must confirm it. Use --checked NAME" % r["next"]["owner"])
    x = get("moves") or {}; x[slot.upper()] = {"what": r["next"]["what"], "by": r["next"]["by"], "checked": who, "on": today.isoformat()}; put("moves", x)
def friday(today, mods=None):
    mon = today - dt.timedelta(days=today.weekday()); fri = mon + dt.timedelta(days=4); xs = [a for a in get("actions") if a.get("was_by", a["by"]) <= fri.isoformat() and (a.get("was_by", a["by"]) >= mon.isoformat() or a["state"] == "open" or (a.get("closed") or "") >= mon.isoformat())]; dn = [a for a in xs if a["state"] == "done"]; ca = [a for a in xs if a["state"] == "carried"]; op = [a for a in xs if a["state"] == "open"]
    L = ["# Friday close-out, %s" % today.isoformat(), ""] + (marks(mods, today) if mods else [])
    mv = [r for r in results() if r.get("next") and r["next"]["by"] <= fri.isoformat() and not move_done(r)]
    if mv: L += ["## Next moves due by this Friday and not confirmed as done", ""] + table(["Module", "Move", "Owner", "By"], [[r.get("slot") or r["module"], r["next"]["what"], who(r["next"]), r["next"]["by"]] for r in mv])
    if not xs: return "\n".join(L + ["No action from the action list was due by this Friday." if mv else "No action and no next move was due by this Friday.", ""])
    L += ["Closed %d of %d (%s). Carried with a reason: %d. Silent: %d." % (len(dn), len(xs), pct(len(dn) / len(xs) * 100), len(ca), len(op)), ""]
    if op: L += ["## No answer yet", ""] + table(["No.", "Action", "Owner"], [[a["id"], a["what"], a["owner"]] for a in op])
    if ca: L += ["## Carried", ""] + table(["No.", "Action", "Owner", "Reason", "New date"], [[a["id"], a["what"], a["owner"], a["note"], a["by"]] for a in ca])
    return "\n".join(L)
def month(mods, today):
    L = ["# Monthly reviews, %s" % today.strftime("%B %Y"), ""] + marks(mods, today, ("M07", "M08", "M09", "M12", "OWED")); f = lambda m: load(m)
    L += ["## 1. Capital, 60 minutes", "", "10 minutes on all projects, 15 on the red ones, 20 to decide, 10 to assign, 5 to write it up. Stopping a project is always an option.", ""]; x = f("M08"); L += (table(["Project", "Decision to confirm"], x["facts"]["decisions"]) if x else ["Run Module 8 first.", ""])
    q = f("OWED"); L += [q["headline"], ""] if q else ["Load the unpaid invoices to see which money is late.", ""]
    q = f("M09"); L += ["Standing check: %s" % ("%d buyer questions still have no answer." % q["facts"]["open_questions"] if q else "run Module 9 to see whether the numbers would survive a buyer."), ""]
    L += ["## 2. Security", ""]; x = f("M12"); L += [x["headline"] if x else "Run Module 12 first.", ""] + ["Still on file, %s from %s: %s" % (k, v[0], v[1]) for k, v in ((x or {}).get("kept") or {}).get("heads", {}).items() if v[1]] + [""]
    if x and x["facts"].get("incident_gaps"): L += ["Not named on the incident sheet: %s." % ", ".join(x["facts"]["incident_gaps"]), ""]
    L += ["## 3. AI", ""]; x = f("M07"); L += [x["headline"] if x else "Run Module 7 first.", ""]
    if x: L += table(["AI use", "Ruling"], x["facts"]["ai_uses"])
    L += ["Record every decision in one line. Module 9 needs that record.", ""]; return "\n".join(L)
def quarter(start):
    D = lambda n: (start + dt.timedelta(days=n - 1)).isoformat(); wk = lambda a, b: "%s to %s" % (D((a - 1) * 7 + 1), D(b * 7))
    return "\n".join(["# 90 days from %s" % start.isoformat(), ""] + table(["When", "What", "Who"], [["%s to %s" % (D(1), D(3)), "Score Module 1 again, all 14 dimensions", "COO with the CEO"], ["%s to %s" % (D(4), D(5)), "Compare with last quarter: vwcg.py compare", "COO"], ["%s to %s" % (D(6), D(8)), "Confirm or reject each proposed change, with a reason", "leadership team"], ["%s to %s" % (D(9), D(14)), "Set the quarter's priorities from red and worsened cells", "CEO"], [wk(3, 10), "Do the work. Agenda every Monday, close-out every Friday", "everyone"], ["Once a month", "Capital, security and AI reviews", "CFO, security lead, AI lead"], [wk(11, 12), "Clean the inputs: overdue procedures, data check, client scores, outside evidence for leadership scores", "module owners"], [wk(13, 13).split(" to ")[0], "Start again", "COO"]]))

def render(d, mods, notes=(), used=""):
    L = ["# %s: %s" % (mods[d["module"]]["name"], ""), "", "**%s**" % d["headline"], ""]; L[0] = "# Module %d, %s%s" % (int(d["module"][1:]), mods[d["module"]]["name"], ": money owed to you" if d.get("slot") == "OWED" else "")
    slot = d.get("slot") or d["module"]; newest = (load(slot) or d)["date"] == d["date"]; ch = changes(slot, None) if newest else None; notes = list(notes)
    amb = [x for x in notes if OPEN.search(x) or x.startswith("The file says it is from") or "text that is not data" in x or "NOT FINAL" in x]; notes = [x for x in notes if x not in amb]
    if ch: amb += ch["warn"]
    src = [nm(mods, m) for m in dict.fromkeys(x["module"] for x in d["reads"]) if m != d["module"] and (load(m) or {}).get("not_final")]
    if src: amb += ["This result uses %s, which is NOT FINAL. Settle that one first." % " and ".join(src)]
    if gate_age(day(d["date"])) > 92 and any(x["module"] == "M01" for x in d["reads"]): amb += ["The Module 1 scores used here are %d days old. Score again before you rely on what AI may do." % gate_age(day(d["date"]))]
    if not newest: amb += ["This file is from before the newest one on file (%s). It was stored behind it for comparison." % load(slot)["date"]]
    if d.get("example"): L.insert(2, "EXAMPLE. This file belongs to an invented company, so nothing below is about a real one."); L.insert(3, "")
    if d.get("not_final"): L.insert(2, "NOT FINAL. The numbers below can change. Settle what stands under \"Check this first\", run it again, and answer from that result."); L.insert(3, "")
    if amb: L += ["**Check this first.** " + " ".join(dict.fromkeys(amb)), ""]
    if ch and any(ch[k] for k in ("open", "cleared", "new", "gone", "unsure")):
        now = day(d["date"]); f = lambda xs, g: "; ".join(g(x) for x in xs[:8]) + (". And %d more" % (len(xs) - 8) if len(xs) > 8 else ""); lost_ = [x for x in ch["cleared"] if x["state"] in OFF]; ok = [x for x in ch["cleared"] if x not in lost_]
        L += ["## Compared with the run of %s" % ch["then"], "", "**%s.**" % tally(ch), ""]
        L += ["- Still open: %s" % f(ch["open"], lambda x: "%s, %s, %s, open %d days%s" % (x["name"], x["what"], x["owner"], x["days"], ", " + lateness(x, now) if x["promised"] else ""))] if ch["open"] else []
        L += ["- Fixed: %s" % f(ok, lambda x: x["name"] + (" (%s)" % x["state"] if x["state"] else ""))] if ok else []
        L += ["- Off the list because " + " or ".join(sorted({OFF[x["state"]] for x in lost_})) + ", which is not a fix: %s" % f(lost_, lambda x: x["name"])] if lost_ else []
        L += ["- No longer on the list. Check that the money arrived: %s" % f(ch["gone"], lambda x: x["name"])] if ch["gone"] and d.get("slot") == "OWED" else ["- No longer in the file, so nobody knows whether it was fixed. Ask why: %s" % f(ch["gone"], lambda x: "%s (%s)" % (x["name"], x["owner"]))] if ch["gone"] else []
        L += ["- Cannot tell: %s" % f(ch["unsure"], lambda x: "%s, because %s" % (x["name"], x["why"]))] if ch["unsure"] else []
        L += ["- New: %s" % f(ch["new"], lambda x: "%s, %s" % (x["name"], x["what"]))] if ch["new"] else []
        L += ["- %s: %s before, %s now, %s" % tuple(n) for n in ch["nums"]] + [""]
        if d["lines"]: L += ["## This file", ""]
    L += ["- " + x for x in d["lines"]] + ([""] if d["lines"] else [])
    for t in d["tables"]:
        L += ["## " + t["title"], ""] + table(t["cols"], t["rows"])
        if t["more"]: L += ["%d more not shown.%s" % (t["more"], " The full list: %s" % t["full"] if t.get("full") else ""), ""]
    if d["next"]: L += ["## Next move", "", "%s **Owner:** %s. **By:** %s." % (d["next"]["what"], who(d["next"]), d["next"]["by"]), ""]
    else: L += ["## Next move", "", "None needed from this file.", ""]
    mine = {(s["signal"], s["why"]) for s in d["signals"]}; fx = [e for e in effects(mods) if e["from"] == d["module"] and (e["signal"], e["why"]) in mine]
    if fx: L += ["## What this changes elsewhere", ""] + ["- %s: %s. Because: %s" % (mods[e["to"]]["name"], re.sub(r"\bM(\d\d)(?:\.\w+)?\b", lambda q: mods["M" + q[1]]["name"] if "M" + q[1] in mods else q[0], e["does"]).rstrip("."), e["why"].rstrip(".")) for e in fx] + [""]
    if d["reads"]: L += ["## What other modules changed here", ""] + ["- %s: %s" % (x["module"], x["what"]) for x in {x["module"] + x["what"]: x for x in d["reads"]}.values()] + [""]
    have = {r.get("slot") or r["module"] for r in results()}; nxt = [(t, w) for t, w in uses(d.get("slot") or d["module"]) if t not in have and (d["module"] != "M01" or gate_round())]
    if nxt: L += ["## Which file to give next, and why", ""] + ["- %s (%s): it will use this result for %s." % (FILES[t], mods["M05" if t == "OWED" else t]["name"], w) for t, w in nxt[:3]] + [""]
    old = [(t, w) for m, t, w in stale() if m == slot]
    if old: L += ["## Run these again, because this result is new to them", ""] + ["- %s %s: %s.%s" % (t, nm(mods, t), w, " Choices made last time: %s." % choices(load(t)) if choices(load(t)) else "") for t, w in old] + [""]
    if not any(p["date"] < d["date"] for p in past(slot)) and slot != "M01": notes += ["No run of this check from an earlier day is in the folder, so there is nothing to compare this one with."]
    if d["limits"] or notes: L += ["## What this could not tell", ""] + ["- " + x for x in list(d["limits"]) + list(notes)] + [""]
    L += ["## Rules used", ""] + ["- " + x for x in d["rules"]] + ["- Module page: " + mods[d["module"]]["url"], ""]
    if used: L += ["Columns read: %s." % used, ""]
    L += ["VWCG OS %s. Days are counted to %s." % (d.get("version", "before 1.3"), d["date"]), ""]
    return "\n".join(L + ["General business information, provided as is. Not professional advice. Check it before you act. See DISCLAIMER.md.", ""])

def page(mods, rnd, mode_text, today):
    e = lambda x: html.escape(str(x)); col = {"red": "#b3261e", "amber": "#8a5a00", "green": "#1e6b3a"}; H = []
    if rnd:
        g_ = gate_round()
        if g_: H.append("<section><h2>What AI may do now</h2><p class='big %s'>%s</p><small>From the scores of %s</small></section>" % (g_["aeri"]["band"], e(mode_text[g_["aeri"]["band"]]), e(g_["date"])))
        H.append("<section><h2>Heat map</h2>")
        for m in mods:
            cs = [(k.split("|")[1], c) for k, c in rnd["cells"].items() if k.startswith(m + "|")]
            if cs: H.append("<h3>%s %s</h3><ul class=map>%s</ul>" % (m, e(mods[m]["name"]), "".join("<li class=%s><b>%s</b> %.1f <span>%s</span></li>" % (c["band"], e(d), c["score"], c["band"]) for d, c in cs)))
        H.append("</section>")
    rs = results(); mk = "".join("<p class=big>%s</p>" % e(x) for x in marks(mods, today) if x)
    if rs: H.append("<section><h2>Findings</h2>" + "".join("<article><h3>%s %s</h3><p>%s%s</p>%s<small>%s</small></article>" % (r["module"], e(nm(mods, r.get("slot") or r["module"])), "<b>NOT FINAL.</b> " if r.get("not_final") else "", e(r["headline"]), "<p><b>Next:</b> %s %s, by %s</p>" % (e(r["next"]["what"]), e(who(r["next"])), e(r["next"]["by"])) if r.get("next") else "", e(r["date"])) for r in rs) + "</section>")
    fx = effects(mods)
    if fx: H.append("<section><h2>What one finding changes elsewhere</h2><ul>" + "".join("<li><b>%s</b> %s <b>&rarr; %s</b> %s</li>" % (x["from"], e(x["why"]), x["to"], e(x["does"])) for x in fx) + "</ul></section>")
    if not H: raise Err("nothing to show yet")
    css = "body{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:0 auto;padding:24px;color:#1b1f24;background:#fff}h1{margin:0}h2{margin:32px 0 8px;border-bottom:2px solid #1b1f24}h3{margin:16px 0 4px;font-size:16px}.map{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px;padding:0;list-style:none}.map li{padding:8px;border-left:8px solid;background:#f5f6f7}.map span{float:right;text-transform:uppercase;font-size:12px}article{border:1px solid #ccd;padding:8px 16px;margin:8px 0}.big{font-size:19px;font-weight:600}" + "".join(".map li.%s{border-left-color:%s}.map .%s span,.big.%s{color:%s}" % (k, v, k, k, v) for k, v in col.items()) + "footer{margin-top:32px;font-size:13px;color:#555}@media print{body{padding:0}}"
    p = os.path.join(DATA, "company-page.html")
    with open(p, "w", encoding="utf-8") as f: f.write("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s, VWCG OS</title><style>%s</style><h1>%s</h1><p>VWCG OS, %s</p>%s<footer>General business information, provided as is. Not professional advice. AI makes mistakes, so check every result. VWCG OS by Kamyar Shah, World Consulting Group. Built with AI tools. <a href='https://phdblog.com/wcgos/'>phdblog.com/wcgos</a></footer></html>" % (e(rnd["company"] if rnd else "Company"), css, e(rnd["company"] if rnd else "Company page"), today.isoformat(), mk + "".join(H)))
    return p
