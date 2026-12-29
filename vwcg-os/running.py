# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Module 13: the running of the company. Work, weekly actions, exceptions, agendas, calendar and the chain."""
import datetime as dt, html, json, os, re
from toolkit import *
W = lambda n: os.path.join(DATA, n + ".json")
def get(n): return json.load(open(W(n), encoding="utf-8")) if os.path.exists(W(n)) else []
def put(n, x):
    os.makedirs(DATA, exist_ok=True); t = W(n) + ".tmp"
    with open(t, "w", encoding="utf-8") as f: json.dump(x, f, indent=1, ensure_ascii=False)
    os.replace(t, W(n))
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
                if q["signal"] == s["signal"] and q["to"] != r["module"] and (s["value"] not in ("red", "amber") or q["cond"].startswith(str(s["value"]))): out.append({"from": r["module"], "signal": s["signal"], "why": s["why"], "to": q["to"], "does": re.sub(r"\s*\((?:spine )?RT-[^)]*\)", "", q["does"]), "pb": q["pb"]})
    return out
# Which later run uses a stored result, and for what
USES = {"M02": [("M09", "who covers the work that only one person can do")], "M03": [("M06", "a red sales number"), ("M11", "a red people number"), ("M09", "proof that the company runs on numbers")], "M04": [("M03", "which numbers come from a bad source"), ("M07", "which AI uses read bad data"), ("M12", "which systems still need a data check"), ("M09", "data questions a buyer will ask")], "M05": [("OWED", "which of these clients pay late"), ("M09", "concentration in one client"), ("M06", "who may be sold more")], "OWED": [("M05", "which good clients pay late"), ("M08", "how long the cash lasts")],
        "M06": [("M08", "whether projects that depend on sales may grow"), ("M09", "proof of pipeline discipline")], "M07": [("M08", "money for AI projects that must wait"), ("M12", "AI uses with no data recorded"), ("M09", "proof of AI control")], "M08": [("M09", "proof of spending control"), ("M10", "people affected when a project stops")], "M10": [("M11", "launches nobody uses")], "M11": [("M08", "projects that wait for a hire"), ("M10", "whether more surveys are allowed")], "M12": [("M04", "what may not go live yet"), ("M09", "proof of compliance")], "M01": [("M07", "what AI may do"), ("M10", "how long a change needs"), ("M06", "how strict the stage limits are")]}
FILES = {"M01": "Answers on the 14 dimensions", "M02": "List of procedures", "M03": "Weekly scorecard", "M04": "Two customer exports", "M05": "Clients with revenue", "OWED": "Unpaid invoices or an aging report", "M06": "Deals from the CRM", "M07": "List of AI tools in use", "M08": "Projects with budgets", "M09": "Earnings lines", "M10": "Changes with go-live dates", "M11": "Survey results or open roles", "M12": "List of data and where it lives"}
def chain(mods):
    rs = results(); L = ["# How one finding moves through the company", ""]
    if not rs: raise Err("no module has run yet. Give the first file with: vwcg.py look FILE")
    fx = effects(mods); reads = [(x["module"], r["module"], x["what"]) for r in rs for x in r["reads"] if x["module"] != r["module"]]
    if fx:
        L += ["## Published routes that fired", "", "| Found in | What | Now changes | How |", "| --- | --- | --- | --- |"] + ["| %s %s | %s | %s %s | %s |" % (e["from"], mods[e["from"]]["name"], cell(e["why"]), e["to"], mods[e["to"]]["name"], cell(e["does"])) for e in fx] + [""]
    if reads: L += ["## Results that used another module's finding", "", "| Came from | Used in | What it changed |", "| --- | --- | --- |"] + ["| %s %s | %s %s | %s |" % (a, mods[a]["name"], b, mods[b]["name"], cell(w)) for a, b, w in dict.fromkeys(reads)] + [""]
    have = {r.get("slot") or r["module"] for r in rs}; nxt = [("M05" if m == "OWED" else m, "M05" if t == "OWED" else t, w) for m in sorted(have) for t, w in USES.get(m, []) if t not in have]
    if nxt: L += ["## Run these next, because they will use what you just found", "", "| Found in | Used by | For |", "| --- | --- | --- |"] + ["| %s %s | %s %s | %s |" % (m, mods[m]["name"], t, mods[t]["name"], w) for m, t, w in nxt] + [""]
    n = len({(e["from"], e["to"]) for e in fx} | {(a, b) for a, b, _ in reads}); L.insert(2, "Modules with results: %d. Places where one changes another: %d." % (len(rs), n)); L.insert(3, ""); return "\n".join(L)

# ---- what changed since an earlier run
NUMS = {"M02": [("coverage", "Core processes written", "%", 1)], "M04": [("parity_gap_pct", "Gap between the two customer lists", "%", 0)], "M05": [("revenue_at_risk", "Revenue with clients in red or amber", "$", 0), ("top_share", "Largest client's share of revenue", "%", 0)], "OWED": [("late", "Money past due", "$", 0), ("over90", "Money more than 90 days late", "$", 0)], "M06": [("clean_pipeline", "Pipeline that passes the rules", "$", 1), ("hygiene", "Pipeline hygiene", "%", 1), ("win_rate", "Win rate", "%", 1), ("pv2", "Pipeline velocity a day", "$", 1)], "M08": [("frozen_money", "Money in frozen projects", "$", 0), ("runway", "Months of cash", "", 1)], "M09": [("open_questions", "Buyer questions with no answer", "", 0)], "M11": [("pulse_rate", "Survey response", "%", 1)]}
def changes(slot, start=None):
    """The latest run of one module against an earlier day. None when there is nothing to compare."""
    ps = past(slot)
    if not ps: return None
    cur = ps[-1]; old = [p for p in ps if p["date"] < cur["date"] and (not start or p["date"] <= start.isoformat())]
    if not old: return None
    o = {"slot": slot, "module": cur["module"], "title": cur["title"], "now": cur["date"], "then": old[-1]["date"], "cleared": [], "open": [], "new": [], "gone": [], "unsure": [], "nums": [], "warn": [], "same": 0}; b = old[-1]
    for k, lab, u, up in NUMS.get(slot, []):
        x, y = b["facts"].get(k), cur["facts"].get(k)
        if x is None or y is None: continue
        c0, c1 = b["facts"].get("cur"), cur["facts"].get("cur")
        if u == "$" and (c0 or "$") != (c1 or "$"): o["warn"].append("%s was in %s and is now in %s, so the two were not compared." % (lab, c0 or "$", c1 or "$")); continue
        f = (lambda v: usd(v, c1 or "$")) if u == "$" else pct if u == "%" else (lambda v: "%g" % v); o["nums"].append([lab, f(x), f(y), "no change" if abs(x - y) < 1e-9 else "better" if (y > x) == bool(up) else "worse"])
    tr = cur.get("track") or {}; seen = False
    for sc, n in tr.items():
        prev = [p for p in old if sc in (p.get("track") or {})]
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
            elif k in n["unsure"]: row["why"] = "the new file does not have enough to judge it"; o["unsure"].append(row)
            elif [c for c in f["need"] if c in lost]: row["why"] = "the new file has no column for: " + ", ".join(c for c in f["need"] if c in lost); o["unsure"].append(row)
            else: row["state"] = n["all"][k][1]; o["cleared"].append(row)
        if lost: o["warn"].append("The new file has no column for %s, so that rule was not checked this time." % " and ".join(lost))
        o["new"] += [{"name": f["name"], "what": f["what"], "owner": f["owner"], "label": n["label"], "known": k in p["all"]} for k, f in n["open"].items() if k not in p["open"]]
        g = {norm(x["name"]) for x in o["gone"]}; w = {norm(x["name"]) for x in o["new"] if not x["known"]}
        for x, y in alike(g | w):
            if (x in g) != (y in g): o["warn"].append("\"%s\" and \"%s\" may be one record that was renamed." % (cell(p["all"].get(x, n["all"].get(x, [x]))[0]), cell(p["all"].get(y, n["all"].get(y, [y]))[0])))
    if tr and not seen: o["warn"].append("The earlier run was made with version 1.0, which did not keep each finding. Only numbers can be compared. Single findings can be followed from this run on.")
    if any("partial export" in w or "was not checked this time" in w for w in o["warn"]): o["nums"] = [n[:3] + ["not comparable"] for n in o["nums"]]
    o["open"].sort(key=lambda x: (x["promised"] or "9999", -x["days"])); return o
def tally(o):
    z = sum(x["state"] == "closed lost" for x in o["cleared"]); a = [len(o["cleared"]) - z, len(o["open"]), z, len(o["gone"]), len(o["unsure"])]; n = sum(a)
    w = ["%d fixed", "%d still open", "%d off the list because the deal was lost, not fixed", "%d no longer on the list, so check that the money arrived" if o["slot"] == "OWED" else "%d no longer in the file, so nobody knows", "%d cannot be judged from this file, so do not say that it was or was not fixed"]
    return ("Of the %d problem%s found then: %s" % (n, "" if n == 1 else "s", "; ".join(t % x for t, x in zip(w, a) if x)) if n else "No problem was open then") + ". New: %d" % len(o["new"])
def lateness(x, today): return "" if not x["promised"] else "was due %s, %d days late" % (x["promised"], (today - day(x["promised"])).days) if x["promised"] < today.isoformat() else "due %s" % x["promised"]
def since(mods, today, start=None):
    if not results(): raise Err("nothing is loaded yet. Start with: vwcg.py look FILE")
    cs = [c for c in (changes(s, start) for s in SLOTS) if c]; alone = [r["title"] for r in results() if (r.get("slot") or r["module"]) not in {c["slot"] for c in cs}]
    if not cs: raise Err("there is only one day of results%s, so nothing can be compared yet. Run the same kind of file again after some time has passed." % (" up to that date" if start else ""))
    A = lambda k: [(c, x) for c in cs for x in c[k]]; op = sorted(A("open"), key=lambda q: (q[1]["promised"] or "9999", -q[1]["days"]))
    L = ["# What changed since the last run", "", "**%s.**" % ("; ".join("%s, %s against %s: %s" % (c["title"], c["now"], c["then"], tally(c)) for c in cs) if len(cs) < 3 else "Across %d checks: fixed or closed %d, still open %d, new %d, no longer in the file %d" % (len(cs), len(A("cleared")), len(op), len(A("new")), len(A("gone")))), ""]
    ws = [w for c in cs for w in c["warn"]]
    if ws: L += ["**Check this first.** " + " ".join(dict.fromkeys(ws)), ""]
    if op: L += ["## Still open", ""] + table(["What", "Problem", "Who can answer", "Found", "Days open", "Promise"], [[x["name"], x["what"], x["owner"], x["first"], (today - day(x["first"])).days, lateness(x, today) or "no date was set"] for _, x in op][:30])
    if A("cleared"): L += ["## Fixed or closed", ""] + table(["What", "Problem before", "Now"], [[x["name"], x["was"], x["state"] or "passes the check"] for _, x in A("cleared")][:30])
    if any(x["state"] == "closed lost" for _, x in A("cleared")): L += ["A deal that was lost is off the list. That is not the same as fixed.", ""]
    if A("gone"): L += ["## No longer in the file, which is not the same as fixed", ""] + table(["What", "Problem before", "Who can answer", "Note"], [[x["name"], x["was"], x["owner"], x["why"]] for _, x in A("gone")][:30])
    if A("unsure"): L += ["## Cannot tell", ""] + table(["What", "Problem before", "Why"], [[x["name"], x["was"], x["why"]] for _, x in A("unsure")][:30])
    if A("new"): L += ["## New", ""] + table(["What", "Problem", "Who can answer"], [[x["name"], x["what"], x["owner"]] for _, x in A("new")][:30])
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
def work_sync(run, wait):
    ws = get("work"); live = {w["pb"] for w in ws if w["state"] in ("proposed", "running", "escalated")}; n = 0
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
def act_set(i, state, who, note, today):
    xs = get("actions"); x = find(xs, i)
    if x["state"] == "done": raise Err("action %s is already done" % i)
    if state == "done" and (not who or same(who, x["owner"])): raise Err("someone other than %s must confirm it. Use --checked NAME" % x["owner"])
    if state == "carried" and not note: raise Err("a carried action needs a reason. Use --reason")
    x.update(state=state, note=note or "", closed=today.isoformat(), checked=who or ""); put("actions", xs); return x

# ---- exceptions
def exc_add(rule, reason, asked, approved, end, today, renew=None):
    e = day(end, "--end"); xs = get("exceptions")
    for v, n in ((rule, "--rule"), (reason, "--reason"), (asked, "--asked"), (approved, "--approved")):
        if not v: raise Err("an exception needs " + n)
    if same(asked, approved): raise Err("nobody can approve their own exception")
    if e <= today or (e - today).days > 90: raise Err("the end date must fall within the next 90 days")
    if re.search(r"\b(safety|ai gate|readiness gate|kill switch|incident limit|accuracy limit|privacy (impact|review)|classification|evidence rule)\b", norm(rule)): raise Err("no exception is possible for a safety limit")
    prior = [x for x in xs if same(x["rule"], rule)]
    if len(prior) >= 2: raise Err("this rule already had an exception and one renewal. Change the rule at the next quarterly review.")
    if prior and not same(prior[-1]["approved"], approved): raise Err("a renewal needs the same approver: %s" % prior[-1]["approved"])
    x = {"id": max([a["id"] for a in xs] or [0]) + 1, "rule": rule, "reason": reason, "asked": asked, "approved": approved, "from": today.isoformat(), "end": e.isoformat(), "renewal": bool(prior)}; xs.append(x); put("exceptions", xs); return x

def table(cols, rows): return ["| " + " | ".join(cols) + " |", "|" + " --- |" * len(cols)] + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows] + [""]
def monday(mods, today):
    if not results() and not get("work") and not get("actions"): raise Err("nothing is loaded yet, so there is no agenda. Start with: vwcg.py look FILE")
    meet = today + dt.timedelta(days=-today.weekday() % 7)   # the coming Monday, or today if it is one
    L = ["# Monday agenda, %s" % meet.isoformat(), "", "Say the number, the cause and the plan. One round of questions. Write down one owner and one deadline. Then move on.", ""]; k = load("M03"); n = 0
    old_ = sorted(((c, x) for c in (changes(s) for s in SLOTS) if c for x in c["open"] if (x["promised"] and x["promised"] < today.isoformat()) or x["days"] >= 14), key=lambda q: (q[1]["promised"] or "9999", -q[1]["days"]))
    if old_: L += ["## Promised before and still open", ""] + table(["What", "Problem", "Owner", "Open since", "Promise"], [[x["name"], x["what"], x["owner"], x["first"], lateness(x, today) or "no date was set"] for _, x in old_[:5]]) + (["%d more in the comparison with the last run." % (len(old_) - 5), ""] if len(old_) > 5 else []); n += len(old_)
    if k and k["facts"].get("huddle"):
        L += ["## Numbers", ""] + table(["Colour", "Number", "Owner", "Now", "Target", "Why", "Module that fixes it"], [[c.upper(), m, o, "%g" % x, "%g" % t, w, next((e["to"] + " " + mods[e["to"]]["name"] for e in effects(mods) if e["from"] == "M03" and e["why"] == m and e["to"] != "M03"), "owner")] for c, m, o, x, t, w in k["facts"]["huddle"]]); n += len(k["facts"]["huddle"])
        age = (today - dt.date.fromisoformat(k["date"])).days
        if age > 7: L += ["These readings are %d days old. Load this week's scorecard first." % age, ""]
    end = meet + dt.timedelta(days=7); due = [[r["module"], r["next"]["what"], r["next"]["owner"], r["next"]["by"], "LATE" if dt.date.fromisoformat(r["next"]["by"]) < today else ""] for r in results() if r.get("next") and dt.date.fromisoformat(r["next"]["by"]) <= end]
    if due: L += ["## Next moves due this week", ""] + table(["Module", "Move", "Owner", "By", ""], sorted(due, key=lambda x: x[3])); n += len(due)
    ws = [w for w in get("work") if w["state"] in ("running", "escalated")]; late = [w for w in ws if w["due"] <= end.isoformat() or w["state"] == "escalated"]
    if late: L += ["## Work due or missed", ""] + table(["No.", "Work", "Owner", "Due", "State"], [[w["id"], w["name"], w["owner"], w["due"], "LATE" if w["due"] < today.isoformat() else w["state"]] for w in late]); n += len(late)
    op = [a for a in get("actions") if a["state"] == "open"]
    if op: L += ["## Open actions", ""] + table(["No.", "Action", "Owner", "By", ""], [[a["id"], a["what"], a["owner"], a["by"], "LATE" if a["by"] < today.isoformat() else ""] for a in sorted(op, key=lambda a: a["by"])]); n += len(op)
    c = load("M10"); ch = [x for x in (c["facts"].get("dates", []) if c else []) if today.isoformat() <= x[0] <= end.isoformat()]
    if ch: L += ["## Change steps this week", ""] + table(["Date", "Change", "Do this"], ch); n += len(ch)
    ex = [x for x in get("exceptions") if today <= dt.date.fromisoformat(x["end"]) <= today + dt.timedelta(days=14)]
    if ex: L += ["## Exceptions that end within 14 days", ""] + table(["Rule", "Ends", "Asked by"], [[x["rule"], x["end"], x["asked"]] for x in ex]); n += len(ex)
    prop = [w for w in get("work") if w["state"] == "proposed" and w["safety"]]
    if prop: L += ["## Safety work not started", ""] + table(["No.", "Work", "Because"], [[w["id"], w["name"], ", ".join(w["why"])] for w in prop]); n += len(prop)
    if not n: L += ["Nothing is amber, red, late or due. Cancel the meeting.", ""]
    old = [r["module"] for r in results() if (today - dt.date.fromisoformat(r["date"])).days > 90]
    if old: L += ["Out of date, run again: %s." % ", ".join(old), ""]
    return "\n".join(L)
def friday(today):
    mon = today - dt.timedelta(days=today.weekday()); fri = mon + dt.timedelta(days=4); xs = [a for a in get("actions") if mon.isoformat() <= a["made"] <= fri.isoformat() and a["by"] <= fri.isoformat()]; dn = [a for a in xs if a["state"] == "done"]; ca = [a for a in xs if a["state"] == "carried"]; op = [a for a in xs if a["state"] == "open"]
    L = ["# Friday close-out, %s" % today.isoformat(), ""]
    if not xs: return "\n".join(L + ["No action was made this week with a deadline by Friday.", ""])
    L += ["Closed %d of %d (%s). Carried with a reason: %d. Silent: %d." % (len(dn), len(xs), pct(len(dn) / len(xs) * 100), len(ca), len(op)), ""]
    if op: L += ["## No answer yet", ""] + table(["No.", "Action", "Owner"], [[a["id"], a["what"], a["owner"]] for a in op])
    if ca: L += ["## Carried", ""] + table(["No.", "Action", "Owner", "Reason"], [[a["id"], a["what"], a["owner"], a["note"]] for a in ca])
    return "\n".join(L)
def month(mods, today):
    L = ["# Monthly reviews, %s" % today.strftime("%B %Y"), ""]; f = lambda m: load(m)
    L += ["## 1. Capital, 60 minutes", "", "10 minutes on all projects, 15 on the red ones, 20 to decide, 10 to assign, 5 to write it up. Stopping a project is always an option.", ""]; x = f("M08"); L += (table(["Project", "Decision to confirm"], x["facts"]["decisions"]) if x else ["Run Module 8 first.", ""])
    q = f("OWED"); L += [q["headline"], ""] if q else ["Load the unpaid invoices to see which money is late.", ""]
    q = f("M09"); L += ["Standing check: %s" % ("%d buyer questions still have no answer." % q["facts"]["open_questions"] if q else "run Module 9 to see whether the numbers would survive a buyer."), ""]
    L += ["## 2. Security", ""]; x = f("M12"); L += [x["headline"] if x else "Run Module 12 first.", ""]
    if x and x["facts"].get("incident_gaps"): L += ["Not named on the incident sheet: %s." % ", ".join(x["facts"]["incident_gaps"]), ""]
    L += ["## 3. AI", ""]; x = f("M07"); L += [x["headline"] if x else "Run Module 7 first.", ""]
    if x: L += table(["AI use", "Ruling"], x["facts"]["ai_uses"])
    L += ["Record every decision in one line. Module 9 needs that record.", ""]; return "\n".join(L)
def quarter(start):
    D = lambda n: (start + dt.timedelta(days=n - 1)).isoformat(); wk = lambda a, b: "%s to %s" % (D((a - 1) * 7 + 1), D(b * 7))
    return "\n".join(["# 90 days from %s" % start.isoformat(), ""] + table(["When", "What", "Who"], [["%s to %s" % (D(1), D(3)), "Score Module 1 again, all 14 dimensions", "COO with the CEO"], ["%s to %s" % (D(4), D(5)), "Compare with last quarter: vwcg.py compare", "COO"], ["%s to %s" % (D(6), D(8)), "Confirm or reject each proposed change, with a reason", "leadership team"], ["%s to %s" % (D(9), D(14)), "Set the quarter's priorities from red and worsened cells", "CEO"], [wk(3, 10), "Do the work. Agenda every Monday, close-out every Friday", "everyone"], ["Once a month", "Capital, security and AI reviews", "CFO, security lead, AI lead"], [wk(11, 12), "Clean the inputs: overdue procedures, data check, client scores, outside evidence for leadership scores", "module owners"], [wk(13, 13).split(" to ")[0], "Start again", "COO"]]))

def render(d, mods, notes=(), used=""):
    L = ["# %s: %s" % (mods[d["module"]]["name"], ""), "", "**%s**" % d["headline"], ""]; L[0] = "# Module %d, %s%s" % (int(d["module"][1:]), mods[d["module"]]["name"], ": money owed to you" if d.get("slot") == "OWED" else "")
    ch = changes(d.get("slot") or d["module"], None); notes = list(notes)
    amb = [x for x in notes if "could be read two ways" in x or x.startswith(("More than one column fits", "Columns left unread", "These stages were counted as open", "The file says it is from")) or "text that is not data" in x]; notes = [x for x in notes if x not in amb]
    if ch: amb += ch["warn"]
    if amb: L += ["**Check this first.** " + " ".join(dict.fromkeys(amb)), ""]
    if ch and any(ch[k] for k in ("open", "cleared", "new", "gone", "unsure")):
        now = day(d["date"]); f = lambda xs, g: "; ".join(g(x) for x in xs[:8]) + (". And %d more" % (len(xs) - 8) if len(xs) > 8 else ""); lost_ = [x for x in ch["cleared"] if x["state"] == "closed lost"]; ok = [x for x in ch["cleared"] if x not in lost_]
        L += ["## Compared with the run of %s" % ch["then"], "", "**%s.**" % tally(ch), ""]
        L += ["- Still open: %s" % f(ch["open"], lambda x: "%s, %s, %s, open %d days%s" % (x["name"], x["what"], x["owner"], x["days"], ", " + lateness(x, now) if x["promised"] else ""))] if ch["open"] else []
        L += ["- Fixed: %s" % f(ok, lambda x: x["name"] + (" (%s)" % x["state"] if x["state"] else ""))] if ok else []
        L += ["- Off the list because the deal was lost, which is not a fix: %s" % f(lost_, lambda x: x["name"])] if lost_ else []
        L += ["- No longer on the list. Check that the money arrived: %s" % f(ch["gone"], lambda x: x["name"])] if ch["gone"] and d.get("slot") == "OWED" else ["- No longer in the file, so nobody knows whether it was fixed. Ask why: %s" % f(ch["gone"], lambda x: "%s (%s)" % (x["name"], x["owner"]))] if ch["gone"] else []
        L += ["- Cannot tell: %s" % f(ch["unsure"], lambda x: "%s, because %s" % (x["name"], x["why"]))] if ch["unsure"] else []
        L += ["- New: %s" % f(ch["new"], lambda x: "%s, %s" % (x["name"], x["what"]))] if ch["new"] else []
        L += ["- %s: %s before, %s now, %s" % tuple(n) for n in ch["nums"]] + [""]
        if d["lines"]: L += ["## This file", ""]
    L += ["- " + x for x in d["lines"]] + ([""] if d["lines"] else [])
    for t in d["tables"]:
        L += ["## " + t["title"], ""] + table(t["cols"], t["rows"])
        if t["more"]: L += ["%d more not shown." % t["more"], ""]
    if d["next"]: L += ["## Next move", "", "%s **Owner:** %s. **By:** %s." % (d["next"]["what"], d["next"]["owner"], d["next"]["by"]), ""]
    else: L += ["## Next move", "", "None needed from this file.", ""]
    fx = [e for e in effects(mods) if e["from"] == d["module"]]
    if fx: L += ["## What this changes elsewhere", ""] + ["- %s: %s. Because: %s" % (mods[e["to"]]["name"], re.sub(r"\bM(\d\d)(?:\.\w+)?\b", lambda q: mods["M" + q[1]]["name"] if "M" + q[1] in mods else q[0], e["does"]).rstrip("."), e["why"].rstrip(".")) for e in fx] + [""]
    if d["reads"]: L += ["## What other modules changed here", ""] + ["- %s: %s" % (x["module"], x["what"]) for x in {x["module"] + x["what"]: x for x in d["reads"]}.values()] + [""]
    have = {r.get("slot") or r["module"] for r in results()}; nxt = [(t, w) for t, w in USES.get(d.get("slot") or d["module"], []) if t not in have]
    if nxt: L += ["## Which file to give next, and why", ""] + ["- %s (%s): it will use this result for %s." % (FILES[t], mods["M05" if t == "OWED" else t]["name"], w) for t, w in nxt[:3]] + [""]
    if d["limits"] or notes: L += ["## What this could not tell", ""] + ["- " + x for x in list(d["limits"]) + list(notes)] + [""]
    L += ["## Rules used", ""] + ["- " + x for x in d["rules"]] + ["- Module page: " + mods[d["module"]]["url"], ""]
    if used: L += ["Columns read: %s." % used, ""]
    return "\n".join(L + ["General business information, provided as is. Not professional advice. Check it before you act. See DISCLAIMER.md.", ""])

def page(mods, rnd, mode_text, today):
    e = lambda x: html.escape(str(x)); col = {"red": "#b3261e", "amber": "#8a5a00", "green": "#1e6b3a"}; H = []
    if rnd:
        if rnd.get("aeri"): H.append("<section><h2>What AI may do now</h2><p class='big %s'>%s</p></section>" % (rnd["aeri"]["band"], e(mode_text[rnd["aeri"]["band"]])))
        H.append("<section><h2>Heat map</h2>")
        for m in mods:
            cs = [(k.split("|")[1], c) for k, c in rnd["cells"].items() if k.startswith(m + "|")]
            if cs: H.append("<h3>%s %s</h3><ul class=map>%s</ul>" % (m, e(mods[m]["name"]), "".join("<li class=%s><b>%s</b> %.1f <span>%s</span></li>" % (c["band"], e(d), c["score"], c["band"]) for d, c in cs)))
        H.append("</section>")
    rs = results()
    if rs: H.append("<section><h2>Findings</h2>" + "".join("<article><h3>%s %s</h3><p>%s</p>%s<small>%s</small></article>" % (r["module"], e(mods[r["module"]]["name"]), e(r["headline"]), "<p><b>Next:</b> %s %s, by %s</p>" % (e(r["next"]["what"]), e(r["next"]["owner"]), e(r["next"]["by"])) if r.get("next") else "", e(r["date"])) for r in rs) + "</section>")
    fx = effects(mods)
    if fx: H.append("<section><h2>What one finding changes elsewhere</h2><ul>" + "".join("<li><b>%s</b> %s <b>&rarr; %s</b> %s</li>" % (x["from"], e(x["why"]), x["to"], e(x["does"])) for x in fx) + "</ul></section>")
    if not H: raise Err("nothing to show yet")
    css = "body{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:0 auto;padding:24px;color:#1b1f24;background:#fff}h1{margin:0}h2{margin:32px 0 8px;border-bottom:2px solid #1b1f24}h3{margin:16px 0 4px;font-size:16px}.map{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px;padding:0;list-style:none}.map li{padding:8px;border-left:8px solid;background:#f5f6f7}.map span{float:right;text-transform:uppercase;font-size:12px}article{border:1px solid #ccd;padding:8px 16px;margin:8px 0}.big{font-size:19px;font-weight:600}" + "".join(".map li.%s{border-left-color:%s}.map .%s span,.big.%s{color:%s}" % (k, v, k, k, v) for k, v in col.items()) + "footer{margin-top:32px;font-size:13px;color:#555}@media print{body{padding:0}}"
    p = os.path.join(DATA, "company-page.html")
    with open(p, "w", encoding="utf-8") as f: f.write("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s, VWCG OS</title><style>%s</style><h1>%s</h1><p>VWCG OS, %s</p>%s<footer>General business information, provided as is. Not professional advice. AI makes mistakes, so check every result. VWCG OS by Kamyar Shah, World Consulting Group. Built with AI tools. <a href='https://phdblog.com/wcgos/'>phdblog.com/wcgos</a></footer></html>" % (e(rnd["company"] if rnd else "Company"), css, e(rnd["company"] if rnd else "Company page"), today.isoformat(), "".join(H)))
    return p
