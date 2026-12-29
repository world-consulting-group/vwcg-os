# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""The module tools of VWCG OS. Each one takes a file the company already has and returns a Result.
Rules marked "Published" come from the module page. Rules marked "Starting value" are ours and can be tuned."""
import datetime as dt, json, os, re, statistics as st
from toolkit import *

def latest_round():
    p = os.path.join(DATA, "rounds")
    fs = sorted(f for f in os.listdir(p) if f.endswith(".json")) if os.path.isdir(p) else []
    return json.load(open(os.path.join(p, fs[-1]), encoding="utf-8")) if fs else None
def dimband(d, m="M01"):
    r = latest_round(); return (r or {}).get("cells", {}).get(m + "|" + d, {}).get("band")
def aeri():
    r = latest_round(); return ((r or {}).get("aeri") or {}).get("band")

# ---------------------------------------------------------------- Module 6
DEALS = {"name": ["deal name", "opportunity name", "deal", "opportunity", "name", "title"], "amount": ["amount", "deal value", "value", "deal amount", "opportunity amount", "price", "revenue"],
    "stage": ["stage", "deal stage", "pipeline stage", "stage name"], "created": ["created", "create date", "created date", "date created", "created on", "created at", "open date", "opened"],
    "close": ["close date", "expected close date", "closing date", "expected close", "closed date", "close"], "closed": ["actual close date", "won date", "closed on", "won time", "date closed"],
    "next": ["next step", "next activity", "next action", "next steps", "next activity date"], "entered": ["stage entered", "date entered stage", "stage change date", "last stage change date", "last stage change", "stage since", "time in stage since"],
    "days": ["days in stage", "time in stage", "stage duration", "age in stage"], "status": ["status", "deal status", "is won", "outcome"], "lost": ["lost reason", "loss reason", "closed lost reason", "reason lost", "lost reason code"], "owner": ["owner", "deal owner", "opportunity owner", "rep", "sales rep", "account executive"]}
def stagedays(v):
    """12, 12.4, "12 days", "2 weeks 3 days", "3 months" as days. None when unreadable."""
    x = num(v)
    if x is not None: return x
    p = re.findall(r"(\d+(?:\.\d+)?)\s*(years?|yrs?|y|months?|mos?|weeks?|wks?|w|days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)\b", str(v or "").lower())
    return sum(float(n) * {"y": 365, "mo": 30, "w": 7, "d": 1, "h": 1 / 24, "m": 1 / 1440, "s": 1 / 86400}["mo" if u.startswith("mo") else u[0]] for n, u in p) if p else None
def m06(files, a, today):
    t = Table(files[0], DEALS, ["name", "amount", "stage"], a["map"], a["dates"]); cur = t.money("amount"); r = Result("M06", "Sales Velocity Engine", today, files)
    hard = dimband("Pipeline and Forecast Reliability") == "red"
    if hard: r.read("M01", "Pipeline and Forecast Reliability is red, so the first stage limit is 10 days, not 14, and the hygiene alert is tighter.")
    lim1, lim2 = (10 if hard else 14), 21
    disc = [norm(x) for x in (a.get("early") or "").split(",") if x.strip()]; prop = [norm(x) for x in (a.get("proposal") or "").split(",") if x.strip()]
    known = {norm(d["stage"]) for d in t.rows}; saidwon, saidlost = ([norm(x) for x in (a.get(k) or "").split(",") if x.strip()] for k in ("won", "lost"))
    for x in disc + prop + saidwon + saidlost:
        if x not in known: raise Err("no stage called '%s'. Stages in the file: %s" % (x, ", ".join(sorted({d["stage"] for d in t.rows}))))
    def group(s):
        n = norm(s)
        if n in disc: return 1
        if n in prop: return 2
        if re.search(r"\bclosed\b|^(no|not|did not|never)\b|\b(ended|archived|finished|complete[d]? job|job complete[d]?)\b", n): return 0   # may be over, so ask
        if re.search(r"proposals?\b|quote|negotiat|estimate|\bbids?\b|contract|decision|commit|verbal|pricing (review|presented|sent|discuss\w*|approval|meeting)|price (given|sent)", n): return 2
        if re.search(r"discover|qualif|appoint|demo\b|meeting|needs|\bleads?\b|prospect|intro|presentation|inquiry|site visit|walkthrough|assessment|consultation|inspection", n): return 1
        return 0
    def status(d):
        for v in (d.get("status"), d["stage"]):
            n = norm(v)
            if not n: continue
            if n in saidlost: return "lost"
            if n in saidwon: return "won"
            if n in disc + prop: return "open"
            if re.search(r"\b(not won|lost|closedlost|dead|abandoned|declined|disqualified|unqualified|not awarded|not a fit|not moving forward|cancell?ed|rejected|no ?show|no sale|ghosted)\b", n): return "lost"
            if re.search(r"\b(won|closedwon|sold|contract signed|signed (the )?contract|agreement signed|deposit (received|paid)|(work|purchase) order (received|approved))\b", n) or re.search(r"\bbooking confirmed|confirmed booking|(job|event|project) booked$", n) or n in ("booked", "signed", "accepted"): return "won"
        n = norm(d["stage"]); 
        return "closed" if n == "closed" else "open"
    opens, won, lost, odd, badamt, seen, dup = [], [], [], 0, 0, {}, 0
    for d in t.rows:
        d["_amt"] = num(d["amount"]); badamt += d["_amt"] is None; d["_st"] = status(d); d["_c"], d["_cl"] = t.date(d, "created"), t.date(d, "close")
        k = (norm(d["name"]), d["_amt"], norm(d["stage"]))
        if k in seen and k[0]: dup += 1
        seen[k] = 1
        {"open": opens, "won": won, "lost": lost}.get(d["_st"], []).append(d); odd += d["_st"] == "closed"
    breaks, clean, checked, stale = [], 0, 0, set(); aged = t.has("days") or t.has("entered")
    if opens and not (t.has("close") or t.has("next") or aged): raise Err("no close date (close), next step (next) or days in stage (days) column was recognised, so no published rule can be checked. Columns not used yet: %s. If one of them fits, add it with --map. Otherwise export at least one and run again." % ("; ".join(t.free) or "none"))
    if t.has("days"):
        sd = [(d, stagedays(d["days"])) for d in opens if not blank(d["days"])]
        if sd and sum(x is not None and x > 3650 for _, x in sd) * 2 > len(sd): raise Err("the numbers in \"%s\" are too large to be days. They may be milliseconds, seconds or minutes. Export the date on which each deal entered its present stage, or the number of days, and run again." % t.head[t.map["days"]])
        nr = [d for d, x in sd if x is None]
        if nr: r.limit("Time in stage could not be read for %d open deals (for example \"%s\" in row %d), so their age was not checked." % (len(nr), cell(nr[0]["days"]), nr[0]["_row"]))
    lack = [n for k, n in (("close", "close date"), ("next", "next step")) if not t.has(k)]
    if opens and lack: r.limit("No %s column was recognised. That rule was not checked and no deal was marked for it. Add it to the export, because the pipeline that is left may still be too high." % " and no ".join(lack))
    for d in opens:
        why = []; checks = []
        if t.has("close"): checks.append(d["_cl"] is not None); why += [] if checks[-1] else ["no close date"]
        if t.has("next"): checks.append(not blank(d.get("next"))); why += [] if checks[-1] else ["no next step"]
        g = group(d["stage"]); days = stagedays(d.get("days")) if t.has("days") else ((today - e).days if (e := t.date(d, "entered")) else None)
        if g and days is not None:
            ok = days <= (lim1 if g == 1 else lim2); checks.append(ok)
            if not ok: why.append("%d days in %s, limit %d" % (days, d["stage"], lim1 if g == 1 else lim2)); stale.add(d["_row"])
        past = d["_cl"] is not None and d["_cl"] < today
        clean += sum(checks); checked += len(checks); d["_why"] = why; d["_past"] = past
        if why or past: breaks.append((d, why + (["close date already passed"] if past else [])))
    odd_ = sorted({cell(d["stage"]) for d in opens if not group(d["stage"]) and not blank(d["stage"]) and not (t.has("status") and norm(d.get("status")) == "open")})
    if odd_: t.notes.append("These stages were counted as open deals, because their names do not say otherwise: %s. If one of them means won or lost, or is an early or a proposal stage, say so and run it again." % ", ".join(odd_[:12]))
    raw = sum(d["_amt"] or 0 for d in opens); bad = [d for d in opens if d["_why"]]; good = raw - sum(d["_amt"] or 0 for d in bad)
    if not opens: r.head("No open deals in this file, so there is no pipeline to check.")
    elif not raw: r.head("The pipeline value is unknown: none of the %d open deals has a readable amount. Deals that break a rule: %d." % (len(opens), len(bad)))
    else:
        r.head("Your open pipeline says %s. Take out the deals that break a rule (%d) and %s is left (%s)." % (usd(raw, cur), len(bad), usd(good, cur), pct(good / raw * 100 if raw else 0)) if bad else "No open deal breaks a rule that could be checked. Open deals: %d. Pipeline: %s." % (len(opens), usd(raw, cur)))
        hy = clean / checked * 100 if checked else 100; w = worse(hy, 90); amber = 5 if hard else 10
        r.say("Hygiene score: %s clean, target 90%%. %s" % (pct(hy), "Low enough that sales leadership should be told." if w >= amber - 1e-9 else "Under the target, but not low enough for an alert." if hy < 90 - 1e-9 else "On target."))
        r.rule("Published: hygiene is clean fields over total fields on open deals. Target 90 percent (starting value)."); r.fact("hygiene", round(hy, 1))
        r.evidence("Pipeline Hygiene Enforcement", "Hygiene score %s across %d open deals." % (pct(hy), len(opens)))
        r.table("Deals to fix, largest first", ["Row", "Deal", "Amount", "Stage", "Owner", "What is wrong"], [[d["_row"], d["name"], usd(d["_amt"], cur), d["stage"], d.get("owner", ""), "; ".join(w_)] for d, w_ in sorted(breaks, key=lambda x: -(x[0]["_amt"] or 0))])
        export("deals-that-break-a-rule.csv", ["row", "deal", "amount", "stage", "owner", "problem"], [[d["_row"], d["name"], d["_amt"], d["stage"], d.get("owner", ""), "; ".join(w_)] for d, w_ in breaks])
        if breaks: r.say("Full list: vwcg-os-data/lists/deals-that-break-a-rule.csv")
        past = [d for d in opens if d["_past"]]
        if past: r.say("Open deals whose close date already passed: %d, worth %s. This is our own check, not one of the four published rules." % (len(past), usd(sum(d["_amt"] or 0 for d in past), cur)))
        by = {}
        for d in bad: by.setdefault(d.get("owner") or "no owner", []).append(d["_amt"] or 0)
        if t.has("owner") and bad: r.table("Pipeline to repair by owner", ["Owner", "Deals", "Amount"], [[o, len(v), usd(sum(v), cur)] for o, v in sorted(by.items(), key=lambda x: -sum(x[1]))])
    r.rule("Published: every open deal needs a close date and a next step. Early stage limit %d days, proposal stage limit %d days. A lost deal needs a reason." % (lim1, lim2))
    res = len(won) + len(lost); wr = len(won) / res if res else None
    cyc = [(e - d["_c"]).days for d in won if d["_c"] and (e := (t.date(d, "closed") or d["_cl"])) and e >= d["_c"]]; cy = sum(cyc) / len(cyc) if cyc else None
    pv = None
    if res < 10: r.limit("Only %d won or lost deals in the file. Win rate and velocity need at least 10, so they are left out." % res)
    elif not cyc or cy <= 0: r.limit("Cycle length needs create and close dates on won deals, so velocity is left out.")
    else:
        pv = good * wr / cy; r.say("Win rate %s. Average cycle %d days. Pipeline velocity %s a day on the clean pipeline." % (pct(wr * 100), round(cy), usd(pv, cur)))
        if len(cyc) < len(won): r.limit("%d won deals had no usable dates and are not in the cycle length." % (len(won) - len(cyc)))
        r.rule("Published: velocity = pipeline value x win rate / cycle length."); r.fact("pv2", round(pv, 2)); r.fact("win_rate", round(wr * 100, 1)); r.fact("cycle", round(cy, 1)); r.fact("clean_pipeline", good)
        old = before("M06", today, "pv2"); tg = a.get("target"); base = tg if tg else (old["facts"]["pv2"] if old else None)
        if base:
            w = worse(pv, base); b = band3(w); r.say("Velocity is %s against %s of %s a day." % (b.upper(), "your target" if tg else "the run of " + old["date"], usd(base, cur))); r.fact("pv2_band", b)
            if b == "red": r.signal("PV2 signal", "red", "Velocity is %s worse than %s." % (pct(w), "target" if tg else "the last run"))
            if old and old["facts"].get("cycle") and not tg:
                drag = {"pipeline value": worse(good, old["facts"].get("clean_pipeline") or 0), "win rate": worse(wr * 100, old["facts"]["win_rate"]), "cycle length": worse(cy, old["facts"]["cycle"], False)}
                drag = {k: v for k, v in drag.items() if v is not None}; k = max(drag, key=drag.get)
                if drag[k] > 0: r.say("The part dragging it down most: %s, %s worse." % (k, pct(drag[k])))
        else: r.limit("Velocity has nothing to compare with yet. A target per day, or the same export next month, settles that.")
    noreason = [d for d in lost if blank(d.get("lost"))]
    if lost and t.has("lost"):
        if noreason: r.table("Lost deals with no reason", ["Row", "Deal", "Amount"], [[d["_row"], d["name"], usd(d["_amt"], cur)] for d in noreason], 10)
        c = {}
        for d in lost:
            if not blank(d.get("lost")): c.setdefault(d["lost"].strip(), []).append(d["_amt"] or 0)
        r.table("Why deals are lost", ["Reason", "Deals", "Amount"], [[k, len(v), usd(sum(v), cur)] for k, v in sorted(c.items(), key=lambda x: -sum(x[1]))], 8)
    elif lost: r.limit("No lost-reason column, so the reasons for %d lost deals are unknown." % len(lost))
    if not aged: r.limit("No stage date or days-in-stage column, so stuck deals could not be checked. Add it to the export, because it is the rule that finds the most.")
    un = sorted({d["stage"] for d in opens if not group(d["stage"])}); lim = ["%s %d days" % (cell(x), (10 if hard else 14) if group(x) == 1 else 21) for x in sorted({d["stage"] for d in opens}) if group(x)]
    if lim and aged: r.say("Age limit used for each stage: %s. They can be changed." % "; ".join(lim))
    if opens and not bad and not r.d["next"]: r.next("Add days in stage to the export and run it again." if not aged else "Keep the rule: no open deal without a close date and a next step.", "sales operations", today + dt.timedelta(days=7))
    if un and aged: r.limit("No age limit was applied to these stages: %s. Say which of them are early stages and which are proposal stages." % ", ".join(cell(x) for x in un))
    if badamt: r.limit("Deals with no readable amount, counted as zero: %d. The real total is probably higher." % badamt)
    r.fact("clean_pipeline", good); r.fact("cur", cur)
    r.track("deals", "deals", [(d["name"], {"won": "closed won", "lost": "closed lost", "closed": "closed"}.get(d["_st"], "")) for d in t.rows], [(d["name"], w, d.get("owner"), ["close date" if "close date" in w else "next step" if "next step" in w else "days in stage"]) for d, ws in breaks for w in ws], [n for n, k in (("close date", t.has("close")), ("next step", t.has("next")), ("days in stage", aged)) if k])
    if odd: r.limit("%d deals are \"closed\" without won or lost, and were left out." % odd)
    if dup: r.limit("%d deals look entered twice (same name, amount and stage)." % dup)
    if bad:
        top = max(bad, key=lambda d: d["_amt"] or 0); r.next("Fix or close the deals on the list (%d), starting with \"%s\" (row %d, %s)." % (len(bad), cell(top["name"]), top["_row"], usd(top["_amt"], cur)), top.get("owner") or "head of sales", today + dt.timedelta(days=7), top["name"])
    return r, t

# ---------------------------------------------------------------- Module 2
AREAS = [("Employee onboarding", "hiring onboarding new hire orientation", "Operations"), ("Employee offboarding", "offboarding exit termination leaver", "Operations"), ("Procurement and purchasing", "procurement purchasing purchase vendor supplier buying", "Operations"), ("Inventory management", "inventory stock warehouse reorder", "Operations"),
    ("Sales process", "sales quote quoting proposal lead pipeline order entry", "Customer"), ("Customer support", "support helpdesk ticket complaint service desk", "Customer"), ("Customer onboarding", "customer onboarding client onboarding customer setup kickoff implementation", "Customer"), ("Feedback collection", "feedback survey nps satisfaction review request", "Customer"),
    ("Invoicing and billing", "invoice invoicing billing collections receivable", "Finance"), ("Expense management", "expense reimbursement payable bills", "Finance"), ("Financial reporting", "reporting month end close financial statements budget", "Finance"),
    ("Quality review", "quality inspection qa check audit", "Quality"), ("Incident response", "incident outage breach emergency accident", "Quality"), ("Compliance checks", "compliance license permit safety policy", "Quality")]
WAITS = {"Employee onboarding": [10, 11, 13], "Employee offboarding": [11, 12], "Procurement and purchasing": [4, 8], "Inventory management": [3, 4], "Sales process": [3, 4, 6, 7, 9], "Customer support": [3, 4, 5], "Customer onboarding": [3, 5, 9], "Feedback collection": [3, 5], "Invoicing and billing": [3, 4, 5, 8, 9], "Expense management": [4, 8, 9], "Financial reporting": [1, 3, 8, 9], "Quality review": [3, 5], "Incident response": [7, 9, 12], "Compliance checks": [1, 7, 9, 12]}
SOPS = {"name": ["procedure", "sop", "process", "sop name", "title", "name", "document"], "area": ["area", "core process", "category", "department"], "owner": ["owner", "process owner", "responsible"], "review": ["last review", "last reviewed", "review date", "last review date", "last updated", "updated", "modified"], "code": ["code", "sop code", "id", "number"], "people": ["people who can do it", "people trained", "trained people", "backup count", "how many people can do it"], "written": ["written", "documented", "status", "exists"]}
def m02(files, a, today):
    t = Table(files[0], SOPS, ["name"], a["map"], a["dates"]); r = Result("M02", "SOP Codex", today, files); got = {}; over = []; undated = 0; single = []; nocode = []; noown = 0
    def area(d):
        for nm, _, _ in AREAS:
            if norm(d.get("area")) == norm(nm): return nm
        for src in (d["name"], d.get("area", "")):
            best = (0, None); w = " " + norm(src) + " "
            for nm, kw, _ in AREAS:
                if norm(nm) == w.strip(): return nm
                sc = sum((2 if len(k) > 5 else 1) for k in set(kw.split() + norm(nm).split()) - {"and", "process", "management", "customer", "employee", "new"} if " " + k + " " in w or (len(k) > 5 and " " + k[:6] in w))
                if nm.split()[0] in ("Customer", "Employee") and sc:
                    first = norm(nm.split()[0]); other = "employee hire staff" if first == "customer" else "customer client"
                    if any(" " + o + " " in w for o in other.split()): sc = 0
                    elif " " + first + " " in w or (first == "customer" and " client " in w): sc += 2
                if sc > best[0]: best = (sc, nm)
            if best[1]: return best[1]
        return None
    draft = 0; unplaced = []; pl = a.get("places"); byword = 0
    if pl is not None:
        ok = {norm(n): n for n, _, _ in AREAS}; pl = {norm(k): v for k, v in pl.items()}
        for k, v in pl.items():
            if v and norm(v) not in ok: raise Err("\"%s\" is not one of the 14 process areas: %s" % (v, "; ".join(ok.values())))
        lack = [d["name"] for d in t.rows if norm(d["name"]) not in pl]
        if lack: raise Err("the places file has no entry for: %s. Give every title an area, or null when none fits." % "; ".join(cell(x) for x in lack[:20]))
    for d in t.rows:
        w = yes(d.get("written")); w = False if norm(d.get("written")) in ("draft", "in progress", "planned", "to do", "missing", "outdated draft") else w
        if w is False: draft += 1; continue
        said = any(norm(d.get("area")) == norm(n) for n, _, _ in AREAS)
        if pl is not None and not said: ar = pl[norm(d["name"])]; ar = ok[norm(ar)] if ar else None
        else: ar = area(d); byword += not said
        d["_a"] = ar
        if ar: got.setdefault(ar, []).append(d)
        else: unplaced.append(d["name"])
        rv = t.date(d, "review") if t.has("review") else None
        if rv is None: undated += 1
        else:
            od = (today - rv).days - 90
            if od > 0: over.append((od, d))
        p = num(d.get("people"))
        if p is not None and p <= 1: single.append(d)
        if t.has("code") and not re.match(r"^[A-Z]{2}-[A-Z]{3}-\d{3}$", d.get("code", "").strip()): nocode.append(d)
        noown += t.has("owner") and blank(d.get("owner"))
    cov = len(got) / 14 * 100; missing = [n for n, _, _ in AREAS if n not in got]
    order = sorted(missing, key=lambda n: (-len(WAITS[n]), n))
    r.head("%d of the 14 core process areas have a written procedure (%s). The target is 80%%.%s" % (len(got), pct(cov), " Write %s first, because %d other modules wait on it." % (order[0].lower(), len(WAITS[order[0]])) if order else ""))
    g = aeri()
    if g == "red": r.say("AI drafting is off while the readiness gate is locked. Interview the person who does the work and write it down."); r.read("M01", "AI gate is locked, so procedures are written without AI drafts.")
    elif g: r.say("AI may draft a procedure. The person who does the work must correct and approve it."); r.read("M01", "AI gate is %s." % {"amber": "supervised", "green": "fully open"}[g])
    if dimband("Data Hygiene") == "red": r.say("Data hygiene is red. Write the rules for data entry, checking and ownership in the same sprint."); r.read("M01", "Data Hygiene is red, so data procedures move up.")
    if dimband("Process Clarity") == "red": r.read("M01", "Process Clarity is red, so written procedures are mandatory.")
    if byword: t.notes.append("%d procedures were sorted into areas by the words in their titles only, which is often wrong. Read the table of areas below, then run it again with the right area for every title." % byword)
    r.table("Where each procedure was placed", ["Row", "Procedure", "Process area"], [[d["_row"], d["name"], d.get("_a") or "none of the 14"] for d in t.rows if "_a" in d], 60)
    r.fact("coverage", round(cov, 1)); r.fact("missing_areas", missing); r.evidence("SOP Coverage", "%d of 14 core areas written." % len(got))
    r.table("Write these next, in this order", ["Order", "Process area", "Modules that wait on it"], [[i + 1, n, ", ".join("M%02d" % x for x in WAITS[n])] for i, n in enumerate(order)], 14)
    if t.has("review"):
        avg = sum(o for o, _ in over) / len(over) if over else 0; r.fact("avg_days_overdue", round(avg, 1)); r.fact("overdue", len(over)); r.evidence("Documentation Currency", "%d procedures past the 90-day review, %d days late on average." % (len(over), round(avg)))
        r.say("Past the 90-day review: %d of the %d procedures with a review date%s." % (len(over), len(t.rows) - draft - undated, ", %s days late on average" % ("%.1f" % avg).replace(".0", "") if over else ""))
        r.table("Most overdue for review", ["Row", "Procedure", "Owner", "Days late"], [[d["_row"], d["name"], d.get("owner", ""), o] for o, d in sorted(over, key=lambda x: -x[0])], 15)
        if undated: r.limit("%d procedures have no readable review date, so their age is unknown." % undated)
    else: r.limit("No review date column, so stale procedures could not be found.")
    if single: r.table("Only one person can do these", ["Row", "Procedure", "Owner"], [[d["_row"], d["name"], d.get("owner", "")] for d in single]); single = list({norm(d["name"]): d for d in single}.values()); r.fact("single_person", len(single)); r.say("Procedures that depend on one person: %d. A buyer asks about these, so Module 9 now lists them." % len(single))
    elif not t.has("people"): r.limit("No column for how many people can do each process, so one-person risk is unknown.")
    nm = {}
    for d in t.rows: nm.setdefault(norm(d["name"]), []).append(d)
    dd = [[v[0]["name"], v[1]["name"], "%d and %d" % (v[0]["_row"], v[1]["_row"])] for v in nm.values() if len(v) > 1] + [[nm[x][0]["name"], nm[y][0]["name"], "%d and %d" % (nm[x][0]["_row"], nm[y][0]["_row"])] for x, y in alike(nm)]
    if dd: r.table("Possible duplicates to merge", ["Procedure", "Looks like", "Rows"], dd, 10)
    if nocode or not t.has("code"): r.say("Codes in the published form, such as SA-ONB-004, are missing or wrong on %d procedures." % (len(nocode) if t.has("code") else len(t.rows)))
    if noown: r.say("Procedures without an owner: %d." % noown)
    if draft: r.say("Drafts and planned procedures were not counted: %d." % draft)
    if unplaced: r.limit("%d procedures did not fit any of the 14 areas and do not count toward coverage: %s." % (len(unplaced), "; ".join(cell(x) for x in unplaced[:6])))
    r.track("areas", "process areas", [(n, "") for n, _, _ in AREAS], [(n, "no written procedure", "", []) for n in missing])
    r.track("procedures", "procedures", [(d["name"], "") for d in t.rows], [(d["name"], "%d days past its review" % o, d.get("owner"), ["review date"]) for o, d in over] + [(d["name"], "only one person can do it", d.get("owner"), ["people who can do it"]) for d in single], [n for n, k in (("review date", t.has("review")), ("people who can do it", t.has("people"))) if k])
    r.rule("Published: 14 core areas, 80 percent target within two quarters, review every 90 days, codes by department, category and number."); r.rule("Starting value: which modules wait on each area.")
    if order: r.next("Record a 10 to 15 minute interview on %s and turn it into a procedure." % order[0].lower(), "SOP librarian", today + dt.timedelta(days=14), order[0])
    elif over: x = max(over, key=lambda x: x[0]); r.next("Review \"%s\" (row %d), %d days late." % (x[1]["name"], x[1]["_row"], x[0]), x[1].get("owner") or "SOP librarian", today + dt.timedelta(days=7), x[1]["name"])
    return r, t

# ---------------------------------------------------------------- Module 3
KPIS = {"metric": ["metric", "kpi", "measurable", "measure", "name"], "owner": ["owner", "who", "accountable", "metric owner"], "seat": ["seat", "role", "position"], "type": ["type", "indicator", "leading or lagging", "leading lagging"], "target": ["target", "goal"], "better": ["better", "direction", "higher or lower is better", "good direction"], "kind": ["kind", "area", "group", "category"], "source": ["source", "system", "data source"], "amber": ["amber at", "amber cut", "amber point"], "red": ["red at", "red cut", "red point"], "unit": ["unit", "units"]}
SWAP = [(r"proposal|quote", "Proposals that advance to negotiation"), (r"content|post|blog|article|page", "Inquiries from content that sales accepts as qualified"), (r"check in|email|call|touch|outreach|message", "Reviews or conversations the customer took part in"), (r"ticket", "Tickets the customer confirms as resolved"), (r"procedure|sop|document", "Procedure steps verified by an auditor outside the team"), (r"report", "Variances explained and approved by a named reviewer")]
def m03(files, a, today):
    t = Table(files[0], KPIS, ["metric", "target"], a["map"], a["dates"]); r = Result("M03", "KPI Precision Grid", today, files); mapped = set(t.map.values())
    rc = [i for i, h in enumerate(t.head) if i not in mapped and any(num(d["_raw"][i]) is not None for d in t.rows) and not re.search(r"note|comment|average|avg|total|trend", norm(h))]
    if not rc: raise Err("no columns with readings found. Put each week or month in its own column, oldest first.")
    t.free = [h for i, h in enumerate(t.head) if h and i not in mapped and i not in rc]   # the readings are read, so they are not "unused"
    od = in_time([t.head[i] for i in rc])
    if od and od != sorted(od): rc = [rc[i] for i in od]; t.notes.append("Reading columns were put in time order, from \"%s\" to \"%s\"." % (t.head[rc[0]], t.head[rc[-1]]))
    elif od is None: t.notes.append("Readings were taken as oldest to newest, from \"%s\" to \"%s\"." % (t.head[rc[0]], t.head[rc[-1]]))
    bad_sys = [norm(x) for x in fact("M04", "untrusted_systems", [])]; out = []; skipped = []; zero = []; nodir = 0
    for d in t.rows:
        v = [num(d["_raw"][i]) for i in rc]; v = [x for x in v if x is not None]; tg = num(d["target"]); b = norm(d.get("better")); hi = None
        if re.search(r"low|down|less|decrease|smaller", b): hi = False
        elif re.search(r"high|up|more|increase|greater", b): hi = True
        elif re.match(r"^\s*(<|≤|under|max|below)", d["target"], re.I): hi = False
        elif re.match(r"^\s*(>|≥|over|min|above)", d["target"], re.I): hi = True
        if tg is None: tg = num(re.sub(r"^[^\d(\-$€£.]+", "", d["target"]))
        if hi is None:
            hi = bool(re.search(r"\bon time\b|uptime|real time|savings?\b|backlog (value|orders|sold)|\bdays (without|since|of cash)", norm(d["metric"]))) or not re.search(r"churn|attrition|cost|days|\btime\b|downtime|overtime|error|defect|complaint|overdue|stockout|turnover|late|debt|scrap|rework|expense|incident|backlog|returns", norm(d["metric"])); nodir += 1; d["_guess"] = True
        if tg is None or not v: skipped.append(d["metric"]); continue
        x = v[-1]; w = worse(x, tg, hi); col = band3(w); am, rd = num(d.get("amber")), num(d.get("red"))
        if w is None:
            if (am is None or rd is None) and ((x > 0) if not hi else (x < 0)): am = rd = 0; zero.append(d["metric"])
            elif am is None or rd is None: skipped.append(d["metric"] + " (target is zero, so it needs an amber and a red cut point)"); continue
            q = (lambda y, c: y <= c) if hi else (lambda y, c: y >= c); q = (lambda y, c: True) if d["metric"] in zero else q; col = "red" if q(x, rd) else "amber" if q(x, am) else "green"
        mv = [(q - p) if not hi else (p - q) for p, q in zip(v[-4:], v[-3:])]; dec = len(v) >= 4 and all(m > 0 for m in mv)
        prev = band3(worse(v[-2], tg, hi)) if len(v) > 1 else None; why = ("%s worse than target" % pct(w) if w is not None and w > 0 else "at or better than target") if w is not None else "missed a target of zero" if d["metric"] in zero else "past its cut point" if col != "green" else "inside its cut points"
        if dec: why += ", three bad moves in a row"; col = "red"
        out.append(dict(d=d, v=v, x=x, tg=tg, w=w or 0, col=col, why=why, prev=prev, hi=hi, dec=dec))
    if not out: raise Err("no metric has both a readable target and a reading")
    bad = sorted((o for o in out if o["col"] != "green"), key=lambda o: (o["col"] != "red", o["d"]["metric"] not in zero, -o["w"])); red = [o for o in bad if o["col"] == "red"]; early = [o for o in red if o["dec"] and o["w"] < 5]
    r.head("Red: %d of %d numbers. Amber: %d.%s" % (len(red), len(out), len(bad) - len(red), " Fine against target, yet three bad moves in a row: %d. A plain scorecard would show those as green." % len(early) if early else ""))
    r.fact("red", [o["d"]["metric"] for o in red]); r.fact("amber", [o["d"]["metric"] for o in bad if o["col"] == "amber"]); r.fact("huddle", [[o["col"], o["d"]["metric"], o["d"].get("owner") or "no owner", o["x"], o["tg"], o["why"]] for o in bad])
    r.table("Talk about these on Monday", ["Row", "Colour", "Metric", "Owner", "Now", "Target", "Why"], [[o["d"]["_row"], o["col"].upper(), o["d"]["metric"], o["d"].get("owner") or "NO OWNER", "%g" % o["x"], "%g" % o["tg"], o["why"]] for o in bad])
    r.rule("Published: green up to 5 percent worse than target, amber 5 to 10, red over 10 or three bad moves in a row. The worse colour wins.")
    sent = set()
    for o in bad:
        k = norm(o["d"].get("kind")) + " " + norm(o["d"]["metric"])
        if o["col"] == "red" and re.search(r"pipeline|win rate|cycle length|velocity|pv2", k): sent.add(("Variance alert (pipeline metric)", "red", o["d"]["metric"]))
        if o["col"] == "red" and re.search(r"\b(engagement|pulse|turnover|people|absen|retention of staff)\b", k): sent.add(("Variance alert (people metric)", "red", o["d"]["metric"]))
        if re.search(r"\bgate\b", k) and o["col"] == "red" and o["prev"] == "red": sent.add(("Variance alert (gate KPI, two consecutive checkpoints)", "red", o["d"]["metric"]))
        if o["col"] == "red" and re.search(r"\bmttd\b|time to detect", k): sent.add(("MTTD security metric", "red", o["d"]["metric"]))
        if o["col"] == "amber": sent.add(("Variance alert (any metric)", "amber", o["d"]["metric"]))
    for s, c, m in sorted(sent): r.signal(s, c, m)
    seats = {}
    key = "seat" if t.has("seat") else "owner"
    for d in t.rows: seats.setdefault(d.get(key) or "", []).append(d)
    prob = []
    for s, ds_ in sorted(seats.items()):
        if not s: prob.append(["(nobody)", len(ds_), "no named owner: " + "; ".join(cell(d["metric"]) for d in ds_[:4])]); continue
        ty = [norm(d.get("type")) for d in ds_]; ld = sum("lead" in x for x in ty); lg = sum("lag" in x for x in ty); p = []
        if len(ds_) > 3: p.append("%d numbers, limit 3" % len(ds_))
        if t.has("type") and (ld != 1 or lg != 1): p.append("needs one leading and one lagging, has %d and %d" % (ld, lg))
        if p: prob.append([s, len(ds_), "; ".join(p)])
    if t.has("seat") or t.has("owner"): r.table("Seats that need a different set of numbers", ["Seat" if key == "seat" else "Owner", "Numbers", "Problem"], prob); r.evidence("Metric Ownership", "%d of %d %ss follow the three-per-seat rule." % (len([s for s in seats if s]) - len([p for p in prob if p[0] != "(nobody)"]), len([s for s in seats if s]), key))
    else: r.limit("No owner column, so nobody can be held to these numbers.")
    infl = []
    for d in t.rows:
        n = norm(d["metric"])
        if re.search(r"\b(sent|written|published|made|drafted|closed|produced|created|posted|logged|completed|number of|count)\b", n) and not re.search(r"revenue|deals? closed|closed won|rate|percent", n):
            for rx, sw in SWAP:
                if re.search(rx, n): infl.append([d["_row"], d["metric"], sw]); break
    r.table("AI can inflate these numbers without better results", ["Row", "Metric", "Count this in its place"], infl)
    if infl: r.fact("inflatable", [x[1] for x in infl])
    div = []
    if t.has("type"):
        for s, ds_ in seats.items():
            L = [o for o in out if o["d"] in ds_ and "lead" in norm(o["d"].get("type"))]; G = [o for o in out if o["d"] in ds_ and "lag" in norm(o["d"].get("type"))]
            if s and len(L) == 1 and len(G) == 1 and min(len(L[0]["v"]), len(G[0]["v"])) >= 6:
                def ch(o):
                    v = o["v"]; h = len(v) // 2; p, q = sum(v[:h]) / h, sum(v[-h:]) / h; return None if p == 0 else (q - p) / abs(p) * 100 * (1 if o["hi"] else -1)
                x, y = ch(L[0]), ch(G[0])
                if x is not None and y is not None and x >= 10 and y <= 0: div.append([s, L[0]["d"]["metric"], "+" + pct(x), G[0]["d"]["metric"], pct(y)])
    if div: r.table("The early number improved and the result did not", ["Seat", "Leading", "Change", "Lagging", "Change"], div); r.say("A gap like that is a reason to review the pair, not proof. Price, season or a time lag can also explain it.")
    if bad_sys and t.has("source"):
        hit = [d for d in t.rows if same_system(d["source"], bad_sys)]
        if hit: r.table("Do not trust these yet", ["Row", "Metric", "Source"], [[d["_row"], d["metric"], d["source"]] for d in hit]); r.read("M04", "Sources that failed the Module 4 data check: %s." % ", ".join(sorted({d["source"] for d in hit}))); r.fact("untrusted_metrics", [d["metric"] for d in hit]); r.evidence("Baseline Snapshot Integrity", "%d tracked numbers come from a source that failed its data check." % len(hit))
    if nodir: r.limit("%d metrics do not say whether higher or lower is better. It was judged from the name. Add a \"Better\" column to be sure." % nodir)
    r.limit("Readings show that a number moved, not why. The owner of the number has to say why.")
    if zero: r.rule("Our own rule: any miss against a target of zero is red, unless the file has amber and red cut points.")
    if skipped: r.limit("Not scored: %s." % "; ".join(cell(x) for x in skipped[:8]))
    if any(len(o["v"]) < 4 for o in out): r.limit("Some metrics have fewer than four readings, so three bad moves in a row cannot be seen yet.")
    r.track("numbers", "numbers", [(d["metric"], "") for d in t.rows], [(o["d"]["metric"], "%s, %s" % (o["col"], o["why"]), o["d"].get("owner"), []) for o in bad], (), [d["metric"] for d in t.rows if not any(o["d"] is d for o in out)])
    if bad: o = bad[0]; r.next("State the number, cause and plan for \"%s\", then write down one action and a deadline." % cell(o["d"]["metric"]), o["d"].get("owner") or "name an owner first", today + dt.timedelta(days=(7 - today.weekday()) % 7 or 7), o["d"]["metric"])
    return r, t

# ---------------------------------------------------------------- Module 4
CUST = {"name": ["company", "company name", "customer", "customer name", "account name", "client", "client name", "organization", "account", "name", "display name"], "email": ["email", "email address", "e mail", "primary email", "contact email"], "id": ["id", "customer id", "account id", "record id"], "updated": ["last modified", "last updated", "updated", "modified date", "last activity"]}
TOOLSF = {"name": ["tool", "system", "software", "app", "application", "name", "vendor"], "owner": ["owner", "system owner", "admin"], "api": ["api", "api access", "api available", "export"], "objects": ["data objects", "data", "data held", "objects", "what it holds"], "refresh": ["refresh", "refresh cadence", "sync", "sync frequency"], "cost": ["monthly cost", "cost per month", "cost", "price", "spend"], "use": ["used for", "purpose", "function", "category"]}
def _customers(path, a):
    t = Table(path, CUST, ["name"], a["map"], a["dates"])
    use = {}
    for d in t.rows:
        d["_n"] = company(d["name"]); d["_e"] = (d.get("email") or "").strip().lower(); d["_e"] = d["_e"] if "@" in d["_e"] and not re.match(r"(none|na|n/a|test|noemail|no-email|unknown|noreply|no-reply)@", d["_e"]) else ""
        if d["_e"]: use.setdefault(d["_e"], set()).add(d["_n"])
    many = {e for e, n in use.items() if len(n) > 4}
    if many: t.notes.append("%d email addresses are shared by five or more companies and were not used for matching." % len(many))
    for d in t.rows:
        if d["_e"] in many: d["_e"] = ""
    num_by = {}
    for d in t.rows:
        if d["_e"]: num_by.setdefault(d["_e"], set()).add(tuple(re.findall(r"\d+", d["_n"])))
    stores = {e for e, x in num_by.items() if len(x) > 1 and any(x)}   # one email, different numbers in the name: separate locations
    if stores: t.notes.append("Records that share an email and carry different numbers in the name were kept apart, because they look like separate locations.")
    for d in t.rows:
        if d["_e"] in stores: d["_e"] = ""
    return t
def _dups(t):
    par = {}
    def f(x):
        while par.get(x, x) != x: x = par[x]
        return x
    for i, d in enumerate(t.rows):
        for k in (("n", d["_n"]), ("e", d["_e"])):
            if k[1]:
                p, q = f(("r", i)), f(k)
                if p != q: par[p] = q
    g = {}
    for i, d in enumerate(t.rows): g.setdefault(f(("r", i)), []).append(d)
    return [v for v in g.values() if len(v) > 1], len(g)
def m04(files, a, today):
    r = Result("M04", "Integrated Tech Stack", today, files)
    if dimband("Tool Stack Compatibility") == "red": r.say("Tool stack is red in Module 1, so connect everything through one main system and give one person 10% of their time to run it."); r.read("M01", "Tool Stack Compatibility is red, so one main system is required.")
    if dimband("Data Hygiene") == "red": r.say("Data hygiene is red in Module 1, so finish this clean-up before any AI project starts."); r.read("M01", "Data Hygiene is red, so clean data comes before AI.")
    if a.get("inventory"):
        t = Table(files[0], TOOLSF, ["name"], a["map"], a["dates"]); need = [("owner", "owner"), ("api", "API or export"), ("objects", "data it holds"), ("refresh", "refresh"), ("cost", "monthly cost")]; gaps = []
        for d in t.rows:
            m = [lab for k, lab in need if blank(d.get(k))]; d["_m"] = m
            if m: gaps.append([d["_row"], d["name"], ", ".join(m)])
        cost = [num(d.get("cost")) for d in t.rows]; tot = sum(c for c in cost if c); cur = t.money("cost") if t.has("cost") else "$"; full = len(t.rows) - len(gaps)
        r.head("%d tools, %s a month known. %d have all five facts recorded, %d do not." % (len(t.rows), usd(tot, cur), full, len(gaps))); r.fact("tools", [d["name"] for d in t.rows]); r.fact("monthly_cost", tot); r.fact("inventory_complete_pct", round(full / len(t.rows) * 100, 1)); r.evidence("System Inventory Completeness", "%d of %d tools have all five fields." % (full, len(t.rows)))
        r.table("Facts missing per tool", ["Row", "Tool", "Missing"], gaps)
        no = [d["name"] for d in t.rows if "owner" in d["_m"]]
        if no: r.say("Nobody owns: %s." % ", ".join(cell(x) for x in no[:10]))
        if t.has("use"):
            u = {}
            for d in t.rows:
                if not blank(d["use"]): u.setdefault(norm(d["use"]), []).append(d)
            ov = [[v[0]["use"], ", ".join(cell(d["name"]) for d in v), usd(sum(num(d.get("cost")) or 0 for d in v), cur)] for v in u.values() if len(v) > 1]
            r.table("Tools that do the same job", ["Job", "Tools", "Together per month"], ov)
        if len(t.rows) > 5: r.say("Direct tool-to-tool links become unmanageable beyond five systems. The published default for 25 to 200 employees is one central hub.")
        if None in cost: r.limit("%d tools have no readable cost, so the real total is higher." % cost.count(None))
        r.track("tools", "tools", [(d["name"], "") for d in t.rows], [(d["name"], "nobody owns it", "", ["owner"]) for d in t.rows if "owner" in d["_m"]], ["owner"] if t.has("owner") else [])
        r.rule("Published: five facts per tool: owner, API access, data objects, refresh, monthly cost."); r.next("Name an owner for each tool without one, then fill the missing facts." if no else "Fill the missing facts, starting with the tools that hold customer data.", "Integration Steward", today + dt.timedelta(days=14)); old = load("M04")
        if old:
            for k, v in old["facts"].items(): r.d["facts"].setdefault(k, v)
        return r, t
    A = _customers(files[0], a); na = a.get("names") or [os.path.splitext(os.path.basename(f))[0] for f in files]; ga, ua = _dups(A); bad = []; tabs = [(na[0], A, ga, ua)]
    if len(files) > 1: B = _customers(files[1], a); gb, ub = _dups(B); tabs.append((na[1], B, gb, ub))
    rows = []; tot = 0
    for nm, t, g, u in tabs:
        extra = len(t.rows) - u; tot += extra; r.say("%s: records %d, separate customers %d, likely copies %d (%s)." % (nm, len(t.rows), u, extra, pct(extra / len(t.rows) * 100)))
        for v in sorted(g, key=lambda v: -len(v)):
            how = "same email" if len({d["_e"] for d in v if d["_e"]}) == 1 and all(d["_e"] for d in v) else "same company name" if len({d["_n"] for d in v}) == 1 else "linked by name and email"; rows.append([nm, "; ".join(dict.fromkeys(cell(d["name"]) for d in v)), ", ".join(str(d["_row"]) for d in v[:8]), how])
        if extra / len(t.rows) > 0.01: bad.append(nm)
        r.fact("duplicate_pct_" + norm(nm).replace(" ", "_"), round(extra / len(t.rows) * 100, 1))
    r.track("customers", "customers", [(d["name"], "") for d in {d["_n"] or norm(d["name"]): d for _, t_, _, _ in tabs for d in t_.rows}.values()], [(v[0]["name"], "%d likely copies in %s" % (len(v), nm), "", []) for nm, t_, g_, _ in tabs for v in g_])
    r.table("Likely duplicates, check before you merge", ["System", "Names", "Rows", "Why"], rows)
    export("duplicate-customers.csv", ["system", "names", "rows", "why"], rows)
    if len(files) > 1:
        ka = {d["_n"] for d in A.rows if d["_n"]}; kb = {d["_n"] for d in B.rows if d["_n"]}; ea = {d["_e"] for d in A.rows if d["_e"]}; eb = {d["_e"] for d in B.rows if d["_e"]}
        onlya = list({d["_n"]: d for d in A.rows if d["_n"] not in kb and not (d["_e"] and d["_e"] in eb)}.values()); onlyb = list({d["_n"]: d for d in B.rows if d["_n"] not in ka and not (d["_e"] and d["_e"] in ea)}.values())
        near = [(x, y) for x, y in alike({d["_n"] for d in onlya} | {d["_n"] for d in onlyb}) if (x in ka) != (y in ka)]
        gap = abs(len(A.rows) - len(B.rows)) / max(len(A.rows), len(B.rows)) * 100; r.fact("parity_gap_pct", round(gap, 1))
        if not onlya and not onlyb and not tot: r.head("No duplicates found, and both lists hold the same %d customers." % len(ka))
        else: r.head("In %s and not in %s: %d customers. In %s and not in %s: %d. Likely copies: %d." % (na[0], na[1], len(onlya), na[1], na[0], len(onlyb), tot))
        r.say("Record counts differ by %s. The published limit is 1%%, so the check %s." % (pct(gap), "FAILS" if gap > 1 else "passes"))
        if gap <= 1 and (onlya or onlyb): r.say("The counts look equal and hide a real mismatch. Matching the records one by one found it.")
        r.table("In %s, not in %s" % tuple(na[:2]), ["Row", "Customer", "Email"], [[d["_row"], d["name"], d["_e"]] for d in onlya], 15); r.table("In %s, not in %s" % (na[1], na[0]), ["Row", "Customer", "Email"], [[d["_row"], d["name"], d["_e"]] for d in onlyb], 15)
        export("customers-missing-from-one-system.csv", ["found in", "missing from", "row", "customer", "email"], [[na[0], na[1], d["_row"], d["name"], d["_e"]] for d in onlya] + [[na[1], na[0], d["_row"], d["name"], d["_e"]] for d in onlyb])
        r.table("Probably the same customer, spelled differently", ["One spelling", "Other spelling"], near, 15)
        if gap > 1: bad = list(dict.fromkeys(bad + na[:2]))
        r.limit("Some customers belong in only one system, such as leads that never bought. A person must judge the missing lists.")
    else: r.head("Likely copies: %d among %d customer records in %s." % (tot, len(A.rows), na[0])); r.limit("Give a second export, such as accounting, to find customers that are missing from one system.")
    r.fact("untrusted_systems", bad); r.evidence("Data Quality Monitor Performance", "; ".join("%s %s duplicates" % (n, pct((len(t.rows) - u) / len(t.rows) * 100)) for n, t, g, u in tabs) + ".")
    if bad: r.say("Until this is fixed, do not trust reports or AI that read from %s. Modules 3 and 7 now apply that." % " or ".join(bad))
    for nm, t, _, _ in tabs:
        if t.has("updated"):
            ages = [(today - x).days for d in t.rows if (x := t.date(d, "updated"))]
            if ages: r.say("%s: %s of dated records have not changed in a year." % (nm, pct(sum(x > 365 for x in ages) / len(ages) * 100)))
    r.rule("Published: match on email and company name, and flag a count gap above 1 percent."); r.rule("Starting value: a system with more than 1 percent likely copies counts as untrusted.")
    if tot: r.limit("Two firms with one name can be separate legal companies. Look at each pair before you merge it.")
    if tot or bad: r.next("Check each likely duplicate, merge the real ones, then load both exports again." if tot else "Find out why some customers are in one list only, add the ones that belong in both, then load both exports again.", "Integration Steward", today + dt.timedelta(days=14))
    if len(files) > 1: r.d["columns2"] = B.used()
    if len(files) > 1: A.notes += ["%s: %s" % (na[1], n) for n in B.notes]
    old = load("M04")
    if old:
        for k in ("tools", "monthly_cost", "inventory_complete_pct"):
            if k in old["facts"]: r.d["facts"].setdefault(k, old["facts"][k])
    return r, A

# ---------------------------------------------------------------- Module 5
CL = {"name": ["client", "customer", "account", "client name", "customer name", "company", "name"], "rev": ["revenue", "annual revenue", "trailing 12 month revenue", "ttm revenue", "revenue last 12 months", "sales", "contract value", "arr", "mrr", "monthly revenue", "monthly recurring revenue", "billed", "invoiced"], "u1": ["usage before", "usage prior", "previous usage", "usage last quarter", "orders before", "prior usage"], "u2": ["usage now", "current usage", "usage", "usage this quarter", "orders now", "orders"], "u0": ["usage two periods ago", "usage earlier"], "out": ["outcome", "results", "outcome score", "goal progress"], "nps": ["nps"], "sat": ["satisfaction", "csat", "relationship"], "late": ["days late", "days overdue", "invoice days late", "days past due", "invoice age"], "status": ["status", "active", "client status"], "start": ["start date", "start", "kickoff", "signed", "customer since"], "first": ["first value", "first value date", "go live", "first result date", "live date"], "renew": ["renewal", "renewal date", "contract end"], "owner": ["owner", "account owner", "account manager", "csm"]}
def m05(files, a, today):
    t = Table(files[0], CL, ["name", "rev"], a["map"], a["dates"]); cur = t.money("rev"); r = Result("M05", "Client Success Loop", today, files); W = {"usage": 30, "outcome": 30, "relationship": 20, "financial": 20}
    g = aeri()
    if g: r.say({"red": "The AI gate is locked. These flags only advise, and a person decides on every call.", "amber": "The AI gate is supervised. A person confirms each flag before anyone acts on it.", "green": "The AI gate is open. A red flag may start the call by itself."}[g]); r.read("M01", "AI gate is %s." % {"red": "locked", "amber": "supervised", "green": "fully open"}[g])
    m = {}; nv = [x for x in (num(d.get("nps")) for d in t.rows) if x is not None]; t._nps10 = bool(nv) and min(nv) >= 0 and max(nv) <= 10
    if t._nps10: t.notes.append("All NPS values are between 0 and 10, so they were read as single survey answers, not as scores from -100 to 100.")
    sv = sorted(x for x in (num(d.get("sat")) for d in t.rows) if x is not None); t._satmax = sv[int((len(sv) - 1) * .9)] if sv else 0
    if sv and sv[-1] > t._satmax and (t._satmax <= 5 < sv[-1] or t._satmax <= 10 < sv[-1]): t.notes.append("Satisfaction was read on a scale of %d. The highest value, %g, does not fit that scale, so check it." % (5 if t._satmax <= 5 else 10, sv[-1]))
    for d in t.rows: d["_r"] = num(d["rev"]); d["_gone"] = bool(re.search(r"churn|lost|inactive|cancel|former|ended|^no$|^false$", norm(d.get("status")))); m.setdefault(company(d["name"]) or norm(d["name"]), []).append(d)
    tot = sum(d["_r"] or 0 for d in t.rows)
    if tot <= 0: raise Err("total revenue is zero or unreadable, so shares cannot be worked out")
    share = sorted(((sum(x["_r"] or 0 for x in v), v[0]) for v in m.values()), key=lambda x: -x[0]); sh = {id(v[0]): 0 for v in m.values()}
    for s, d in share: sh[id(d)] = s / tot * 100
    ow = fact("OWED", "clients", {}) if fresh("OWED", today, 45) else {}; fed = 0
    out = []; thin = 0
    for v in m.values():
        d = v[0]
        if d["_gone"]: continue
        p = {}; u1, u2 = num(d.get("u1")), num(d.get("u2")); ch = None
        if u1 not in (None, 0) and u2 is not None: ch = (u2 - u1) / abs(u1) * 100; p["usage"] = 90 if ch >= 5 else 70 if ch > -5 else 40 if ch > -20 else 15
        o = colour(d.get("out")); on = num(d.get("out"))
        if o: p["outcome"] = {"green": 85, "amber": 55, "red": 20}[o]
        elif on is not None and 0 <= on <= 100: p["outcome"] = on
        n = num(d.get("nps")); s_ = num(d.get("sat")); sc = colour(d.get("sat"))
        if n is not None and -100 <= n <= 100 and t.has("nps"): p["relationship"] = n * 10 if t._nps10 else (n + 100) / 2
        elif sc: p["relationship"] = {"green": 85, "amber": 55, "red": 20}[sc]
        elif s_ is not None: p["relationship"] = min(100, s_ * 20) if t._satmax <= 5 else s_ * 10 if t._satmax <= 10 else min(100, s_)
        l = num(d.get("late")); ob = ow.get(company(d["name"]) or norm(d["name"]))
        if l is None and ob: l = ob[4]; fed += 1
        d["_slow"] = bool(ob and ob[5])
        if l is not None: p["financial"] = 90 if l <= 0 else 65 if l <= 15 else 45 if l <= 30 else 20 if l <= 60 else 5
        p = {k: max(0, min(100, x)) for k, x in p.items() if x is not None}
        if len(p) < 2: thin += 1; out.append((None, None, d, p, ch, sum(x["_r"] or 0 for x in v))); continue
        z = sum(p[k] * W[k] for k in p) / sum(W[k] for k in p); out.append((z, "red" if z < 40 else "amber" if z <= 70 else "green", d, p, ch, sum(x["_r"] or 0 for x in v)))
    sc = [o for o in out if o[0] is not None]; red = sum(o[5] for o in sc if o[1] == "red"); am = sum(o[5] for o in sc if o[1] == "amber"); top = share[0]; t1 = top[0] / tot * 100; t2 = sum(s for s, _ in share[:2]) / tot * 100
    r.head("%s of revenue sits with clients in the red, and %s with clients slipping into amber." % (usd(red, cur), usd(am, cur)) if sc else "Your largest client is %s of revenue. There is not enough else in the file to score client health." % pct(t1))
    reasons = lambda p, ch: "; ".join(x for x in [("usage %s%s" % ("+" if ch >= 0 else "", pct(ch)) if ch is not None and p.get("usage", 100) <= 40 else ""), "weak results" if p.get("outcome", 100) < 40 else "", "unhappy" if p.get("relationship", 100) < 50 else "", "paying late" if p.get("financial", 100) <= 45 else ""] if x) or "no part is bad alone. Lowest: " + " and ".join("%s %d of 100" % (k, round(p[k])) for k in sorted(p, key=p.get)[:2])
    r.table("Clients to call first", ["Row", "Client", "Revenue", "Health", "Why", "Owner"], [[o[2]["_row"], o[2]["name"], usd(o[5], cur), "%s %d" % (o[1].upper(), round(o[0])), reasons(o[3], o[4]), o[2].get("owner", "")] for o in sorted(sc, key=lambda o: ({"red": 0, "amber": 1, "green": 2}[o[1]], -o[5])) if o[1] != "green"], 15)
    r.say("Largest client: %s at %s of revenue.%s" % (cell(top[1]["name"]), pct(t1), " The top two are %s." % pct(t2) if len(share) > 1 else " It is the only client in the file.")); r.fact("top_client", top[1]["name"]); r.fact("top_share", round(t1, 1)); r.fact("top2_share", round(t2, 1)); r.fact("revenue_at_risk", round(red + am, 2)); r.fact("revenue", tot)
    big = [d for s, d in share if s / tot * 100 >= 15 - 1e-9]
    if big: r.signal("Concentration signal", round(t1, 1), "At or above 15 percent of revenue: %s." % ", ".join(cell(d["name"]) for d in big)); r.say("At or above the 15%% line: %s. The exit check and the sales check now take that into account, and it is not offered for expansion." % ", ".join(cell(d["name"]) for d in big))
    ex = [o for o in sc if o[3].get("outcome", 0) > 70 and o[3].get("relationship", 0) > 70 and o[4] is not None and o[4] > 0 and sh.get(id(o[2]), 0) < 15 - 1e-9]; slow = [o for o in ex if o[2].get("_slow")]; ex = [o for o in ex if o not in slow]; conf = []
    for o in slow: r.say("%s has the signs of a client to sell more to, and is not offered here, because %s of its unpaid money is past due. Collect first." % (cell(o[2]["name"]), usd(ow[company(o[2]["name"]) or norm(o[2]["name"])][2], fact("OWED", "cur"))))
    if fed: r.say("Payment behaviour for %d clients came from the unpaid invoices." % fed)
    for o in ex:
        u0, u1 = num(o[2].get("u0")), num(o[2].get("u1")); 
        if u0 is not None and u1 > u0: conf.append(o)
    r.table("Ready for an expansion talk", ["Row", "Client", "Revenue", "Usage", "Status"], [[o[2]["_row"], o[2]["name"], usd(o[5], cur), "+" + pct(o[4]), "ready" if o in conf else "one more rising read needed"] for o in sorted(ex, key=lambda o: -o[5])], 10)
    r.fact("expansion", [o[2]["name"] for o in ex]); r.fact("cur", cur); r.fact("rev_by", {k: [cell(v[0]["name"]), round(sh[id(v[0])], 1)] for k, v in sorted(m.items(), key=lambda q: -sh[id(q[1][0])])[:300]})
    r.track("clients", "clients", [(d["name"], "left" if d["_gone"] else "") for d in t.rows], [(o[2]["name"], "%s, health %d of 100: %s" % (o[1], round(o[0]), reasons(o[3], o[4])), o[2].get("owner"), sorted(k for k in o[3])) for o in sc if o[1] != "green"], [n for n, k in (("usage", t.has("u1") and t.has("u2")), ("outcome", t.has("out")), ("relationship", t.has("nps") or t.has("sat")), ("financial", t.has("late") or fed)) if k], [o[2]["name"] for o in out if o[0] is None])
    if conf: r.signal("Client expansion signal", "event", "; ".join(cell(o[2]["name"]) for o in conf))
    win = a.get("window")
    if t.has("start") and t.has("first") and t.has("status"):
        if not win: r.limit("Say within how many days a client should see a first result, and retention can be split by it.")
        else:
            g = {True: [0, 0], False: [0, 0]}
            for d in t.rows:
                s0, f0 = t.date(d, "start"), t.date(d, "first")
                if s0 and (f0 or (today - s0).days > win): k = bool(f0) and (f0 - s0).days <= win; g[k][0] += 1; g[k][1] += not d["_gone"]
            f = lambda x: "%d of %d kept (%s)" % (x[1], x[0], pct(x[1] / x[0] * 100)) if x[0] else "none"
            r.say("First value inside %d days: %s. Outside it: %s. The published target is 85%% inside." % (win, f(g[True]), f(g[False])))
            if min(g[True][0], g[False][0]) < 10: r.limit("Fewer than 10 clients on one side of that split, so treat it as a hint.")
    if thin: r.limit("Clients with fewer than two of the four health parts, not scored: %d." % thin)
    partial = sum(1 for o in sc if len(o[3]) < 4)
    if partial: r.limit("%d clients were scored on two or three of the four parts, with the weights spread over those." % partial)
    nr = sum(d["_r"] is None for d in t.rows)
    if nr: r.limit("%d clients have no readable revenue." % nr)
    r.limit("The file shows that a client slipped, not why. Only a talk with the client settles that." if any(o[1] != "green" for o in sc) else "Revenue alone does not show whether a client is content. Usage, results, a satisfaction score or late payments would.")
    r.rule("Published: health = usage 30, outcome 30, relationship 20, financial 20. Red under 40, green above 70. Concentration line 15 percent."); r.rule("Starting value: how each part turns into 0 to 100. Tune it with your own churn history.")
    r.evidence("Health Score Integrity", "%d of %d active clients scored on two or more parts." % (len(sc), len(out)))
    worst = sorted((o for o in sc if o[1] == "red"), key=lambda o: -o[5]) or sorted((o for o in sc if o[1] == "amber"), key=lambda o: -o[5])
    if worst: o = worst[0]; r.next("Call %s (%s) and agree a plan. Cause to raise: %s." % (cell(o[2]["name"]), usd(o[5], cur), reasons(o[3], o[4])), o[2].get("owner") or "head of customer success", today + dt.timedelta(days=3), o[2]["name"])
    elif t1 >= 15: r.next("Write down when the contract with %s ends, what would make them leave, and two ways to replace that revenue." % cell(top[1]["name"]), "CEO", today + dt.timedelta(days=14))
    return r, t

# ---------------------------------------------------------------- Module 5, money owed
OW = {"name": ["customer", "client", "customer name", "client name", "customer full name", "contact", "bill to", "company", "account", "name"], "inv": ["invoice", "invoice number", "invoice no", "invoice id", "document number", "num", "number", "no"], "open": ["open balance", "balance due", "amount due", "outstanding", "balance", "unpaid", "remaining", "open amount", "due amount"], "amount": ["amount", "invoice amount", "invoice total", "total"], "paid": ["amount paid", "paid amount", "paid", "payments"], "due": ["due date", "payment due", "due"], "days": ["days overdue", "days past due", "days late", "overdue days", "past due days"], "date": ["invoice date", "issue date", "date"], "status": ["status", "invoice status"], "owner": ["account manager", "account owner", "owner", "sales rep", "rep"], "note": ["notes", "note", "comment", "memo", "dispute"],
    "b0": ["current", "not due", "not yet due"], "b1": ["1 30", "1 30 days", "0 30", "0 30 days"], "b2": ["31 60", "31 60 days"], "b3": ["61 90", "61 90 days"], "b4": ["91 and over", "over 90", "90", "90 days", "over 90 days", "older"]}
def bucket(h):
    """Days late at which an aging column starts, or None. Reads 1-30, 31-60, 91 and over, >90, and month headings."""
    s = re.sub(r"\s+", " ", str(h).lower()).strip()
    if re.match(r"^(current|not (yet )?due)\b", s): return 0
    if re.match(r"^(<|less than) ?1 month", s): return 1
    m = re.match(r"^(\d) months?$", s)
    if m: return min(91, int(m[1]) * 30 + 1)
    if s == "older": return 91
    m = re.match(r"^(\d{1,3}) ?(?:-|\u2013|to) ?(\d{1,3})( days?( overdue| past due| late)?)?$", s)
    if m: return max(1, int(m[1])) if int(m[1]) < int(m[2]) else None
    m = re.match(r"^(?:over|>|older than|more than) ?(\d+)( days?)?$|^(\d+) ?(?:\+|and over|and above|or more|plus)( days?)?$|^(\d+) days? (?:and over|or more|plus)$|^(\d+)\+? ?days?\+$", s)
    if m: x = int(next(g for g in m.groups() if g and g.strip().isdigit())); return x + 1 if x % 30 == 0 else x
    return None
def is_owed(t):
    return sum(bucket(h) is not None for h in t.head) >= 3 or ((t.has("open") or t.has("amount")) and (t.has("due") or (t.has("days") and t.has("inv"))) and (t.has("name") or t.grouped))
def owed(files, a, today):
    t = Table(files[0], OW, [], a["map"], a["dates"]); r = Result("M05", "Money owed to you", today, files); r.d["slot"] = "OWED"
    if not is_owed(t): raise Err("this is not a list of unpaid invoices. It needs a customer, the open amount and a due date, or an aging report with columns such as Current, 1-30, 31-60. Columns in the file: %s. If one fits, add it with --map. Fields: name, open, amount, paid, due, days, status." % ("; ".join(h for h in t.head if h) or "none"))
    bk = [(i, b) for i, h in enumerate(t.head) if (b := bucket(h)) is not None]; aging = len(bk) >= 3; C = {}; nodate = []; skip = 0; dis = []; nc = t.map.get("name", 0); grouped = not t.has("name") and t.grouped and not aging; names = {norm(d["_raw"][nc]) for d in t.rows}
    if aging:
        t.map = {k: v for k, v in t.map.items() if k in ("name", "owner")}
        cur = {c for d in t.rows for i, _ in bk for c in re.findall(r"[$\u20ac\u00a3\u00a5\u20b9]", d["_raw"][i])}
        if len(cur) > 1: raise Err("the aging columns mix currencies (%s). Export one currency at a time, because a total would be wrong." % ", ".join(sorted(cur)))
        if not cur: t.notes.append(NOCUR)
        cur = (cur or {"$"}).pop()
    else: cur = t.money("open" if t.has("open") else "amount")
    def add(nm, x, late, d):
        k = company(nm) or norm(nm); c = C.setdefault(k, {"name": cell(nm), "owed": 0, "b": [0, 0, 0, 0, 0], "credit": 0, "w": 0, "old": 0, "owner": d.get("owner", ""), "row": d["_row"], "unknown": 0, "dispute": False})
        if x < 0: c["credit"] += -x; return c
        c["owed"] += x
        if late is None: c["unknown"] += x; return c
        c["b"][0 if late <= 0 else 1 if late <= 30 else 2 if late <= 60 else 3 if late <= 90 else 4] += x; c["w"] += x * max(0, late); c["old"] = max(c["old"], late); return c
    for d in t.rows:
        nm = (d["_group"] or "") if grouped else d["_raw"][nc] if nc < len(d["_raw"]) else ""
        if blank(nm): skip += 1; continue
        if aging:
            m = re.match(r"^\s*total (?:for )?(.+)$", nm, re.I)
            if m and norm(m[1]) in names: continue   # a group total of a client that is also listed
            vals = [(num(d["_raw"][i]), b) for i, b in bk]
            for x, b in vals:
                if x: add(nm, x, b, d)
            continue
        st_ = norm(d.get("status")); x = num(d.get("open"))
        if x is None and num(d.get("amount")) is not None: x = num(d["amount"]) - (num(d.get("paid")) or 0 if num(d["amount"]) > 0 else 0)
        if re.search(r"\b(paid|void|voided|cancelled|canceled|draft|closed|written off|deleted)\b", st_) and not re.search(r"\b(un|not |part|partly |partially )paid|part paid|partial", st_): skip += 1; continue
        if x is None: r.limit("Row %d (%s) has no readable amount and was left out." % (d["_row"], cell(nm))); continue
        if x == 0: skip += 1; continue
        du = t.date(d, "due") if t.has("due") else None; late = (today - du).days if du else num(d.get("days")) if t.has("days") else None
        if re.search(r"credit", st_) and x > 0: x = -x
        c = add(nm, x, late, d)
        if x > 0 and late is None: nodate.append(d)
        if x > 0 and re.search(r"disput|quer(y|ied)|complain|contest|wrong|incorrect", norm(d.get("note")) + " " + st_): c["dispute"] = True; dis.append([d["_row"], nm, usd(x, cur), d.get("note") or d.get("status", "")])
    if not C: raise Err("no unpaid amount was found in that file")
    L = list(C.values()); tot = sum(c["owed"] for c in L); late = sum(sum(c["b"][1:]) for c in L); o90 = sum(c["b"][4] for c in L); cred = sum(c["credit"] for c in L); unk = sum(c["unknown"] for c in L)
    for c in L: c["late"] = sum(c["b"][1:]); c["l60"] = c["b"][3] + c["b"][4]; c["slow"] = c["owed"] > 0 and c["l60"] / c["owed"] > .25; c["avg"] = round(c["w"] / (c["owed"] - c["unknown"])) if c["owed"] > c["unknown"] else 0
    chase = sorted((c for c in L if c["late"] > 0), key=lambda c: (-c["l60"], -c["late"]))
    if tot <= 0: r.head("Nobody owes you money in this file. Open credits: %s." % usd(cred, cur))
    elif not late: r.head("Clients owe you %s, and none of it is past due%s. There is nobody to chase." % (usd(tot, cur), " as far as the file shows" if unk else ""))
    else: r.head("Clients owe you %s. %s of it is past due%s." % (usd(tot, cur), usd(late, cur), ", and %s is more than 90 days late" % usd(o90, cur) if o90 else ""))
    rev = fact("M05", "rev_by", {}); ks = {id(c): k for k, c in C.items()}
    r.table("Who to chase, oldest money first", ["Row", "Client", "Past due", "Over 90 days", "Owes in total", "Unused credit", "Share of revenue", "Remember"], [[c["row"], c["name"], usd(c["late"], cur), usd(c["b"][4], cur), usd(c["owed"], cur), usd(c["credit"], cur) if c["credit"] else "none", pct(rev[ks[id(c)]][1]) if ks[id(c)] in rev else "not known", "settle the dispute first" if c["dispute"] else "use up the credit first" if c["credit"] else ""] for c in chase], 25)
    if late and len(C) > 1: x = max(chase, key=lambda c: c["late"]); r.say("%s holds %s of all past due money." % (x["name"], pct(x["late"] / late * 100)))
    r.table("Invoices in dispute", ["Row", "Client", "Open", "What the file says"], dis, 15)
    if cred: r.say("Unused credits: %s. They were not taken off the totals above. Clear them before you call, so that you ask for the right amount." % usd(cred, cur))
    slow = [c for c in L if c["slow"]]
    if slow: r.say("Slow payers, with more than a quarter of what they owe over 60 days late: %s. Do not sell them more on credit until they have paid." % ", ".join(c["name"] for c in slow[:10]) + (" and %d more" % (len(slow) - 10) if len(slow) > 10 else ""))
    ex = {company(x) or norm(x): x for x in fact("M05", "expansion", [])}; hit = [c for c in slow if ks[id(c)] in ex]
    if hit: r.say("Marked as ready for an expansion talk in the client check, and paying late: %s. Collect first, then run the client check again." % ", ".join(c["name"] for c in hit))
    top = company(fact("M05", "top_client") or "")
    if top and top in C and C[top]["slow"]: r.say("%s is also your largest client. Losing it and not being paid by it are one risk, not two." % C[top]["name"])
    if nodate: r.limit("No due date on %d open invoices worth %s (%s), so nobody can say whether they are late." % (len(nodate), usd(sum(num(d.get("open")) or num(d.get("amount")) or 0 for d in nodate), cur), ", ".join(dict.fromkeys(cell(d["_group"] if grouped else d["_raw"][nc]) for d in nodate[:6]))))
    if skip: r.limit("Rows left out because they are paid, void, zero or have no client: %d." % skip)
    if aging and any(b == 1 and re.match(r"^\s*0", t.head[i]) for i, b in bk): r.limit("The first aging column starts at day 0, so it holds money that is not late yet. It was counted as past due.")
    r.limit(("An aging report counts from the due date or from the invoice date, depending on a setting. " if aging else "") + "The file cannot tell why somebody has not paid, or whether a payment arrived after the export.")
    r.rule("Starting value: a slow payer has more than 25 percent of its open balance over 60 days late."); r.rule("Money over 90 days late is shown apart. It is not written off here, and it is not counted on.")
    for k, v in (("cur", cur), ("owed", round(tot, 2)), ("late", round(late, 2)), ("over90", round(o90, 2)), ("slow", [c["name"] for c in slow]), ("clients", {k: [c["name"], round(c["owed"], 2), round(c["late"], 2), round(c["l60"], 2), c["avg"], c["slow"]] for k, c in C.items()})): r.fact(k, v)
    r.track("owed", "clients who owe you", [(c["name"], "") for c in L], [(c["name"], "%s past due" % usd(c["late"], cur), c["owner"], []) for c in chase], (), [c["name"] for c in L if c["unknown"] and not c["late"]])
    if chase:
        x = chase[0]; r.next(("Settle the dispute with %s first, then agree a payment date for the %s that is past due." if x["dispute"] else "Clear the unused credit with %s, then agree a payment date in writing for the %s that is past due." if x["credit"] else "Call %s and agree a payment date in writing for the %s that is past due.") % (x["name"], usd(x["late"], cur)), x["owner"] or "finance lead", today + dt.timedelta(days={2: 5, 3: 4, 4: 3}.get(today.weekday(), 3)), x["name"])
    return r, t

# ---------------------------------------------------------------- Module 9
EARN = {"line": ["line", "item", "account", "description", "name"], "amount": ["amount", "value", "total", "cost"], "type": ["type", "kind", "class", "tag"]}
ASK = [("M02", "single_person", "Which processes stop if one person leaves?", "Key-person risk"), ("M03", "huddle", "Show the numbers you run the company on, with owners and targets.", "Data-driven management"), ("M04", "tools", "List every system, its owner, its cost and what connects to it.", "Systems map"), ("M05", "top_share", "How concentrated is revenue, and how healthy are the clients?", "Revenue predictability"), ("M06", "pv2", "How reliable is the forecast, and how fast do deals close?", "Pipeline discipline"), ("M07", "register", "What AI is in use, on what data, and who owns it?", "AI governance"), ("M08", "tracker", "How do you decide what gets funded, and what have you stopped?", "Fiscal discipline"), ("M12", "tiers", "What sensitive data do you hold, and was each system reviewed?", "Compliance maturity")]
def m09(files, a, today):
    r = Result("M09", "Exit and Acquisition Layer", today, files); t = None; gaps = []; have = []
    if files:
        t = Table(files[0], EARN, ["line", "amount", "type"], a["map"], a["dates"]); cur = t.money("amount"); base = None; add = []; un = []
        for d in t.rows:
            v = num(d["amount"]); ty = norm(d["type"])
            if v is None: un.append(d["line"]); continue
            if re.search(r"reported|ebitda|operating profit", ty): base = (base or 0) + v
            elif re.search(r"one time|nonrecurring|non recurring|unusual", ty): add.append((d, v, "one-time"))
            elif re.search(r"owner|personal|discretionary", ty): add.append((d, v, "owner"))
            elif re.search(r"income one off|one off income|unusual income|gain", ty): add.append((d, -abs(v), "one-off income taken out"))
            else: un.append("%s, %s (type \"%s\")" % (d["line"], usd(v, cur), d["type"]))
        if base is None: raise Err("mark one row with type \"reported\" that holds the reported earnings (EBITDA)")
        adj = base + sum(v for _, v, _ in add); r.head("Reported earnings of %s become %s after %d adjustments, if each one holds up." % (usd(base, cur), usd(adj, cur), len(add)))
        r.table("Earnings, restated line by line", ["Row", "Line", "Kind", "Change"], [["", "Reported earnings", "", usd(base, cur)]] + [[d["_row"], d["line"], k, usd(v, cur)] for d, v, k in add] + [["", "Adjusted earnings", "", usd(adj, cur)]], 40); r.fact("reported_earnings", base); r.fact("adjusted_earnings", adj)
        if base <= 0 < adj: r.d["headline"] = "The company reports a loss of %s. It turns into earnings of %s only through %d adjustments, so every dollar of that profit has to be proven." % (usd(-base, cur), usd(adj, cur), len(add))
        if base > 0 and (adj - base) / base > 0.25: r.say("Adjustments are %s of reported earnings. A buyer will question that much, so have proof for every line." % pct((adj - base) / base * 100))
        if un: r.say("Lines NOT counted because the type is missing or unknown: %s%s. Mark each as one-time or owner if it belongs in the total." % ("; ".join(cell(x) for x in un[:12]), "" if len(un) < 13 else "; and %d more" % (len(un) - 12)))
    ts, t2 = fact("M05", "top_share"), fact("M05", "top2_share")
    if ts is not None:
        r.read("M05", "Largest client %s, top two %s." % (pct(ts), pct(t2))); r.say("Concentration: largest client %s against a 15%% line. Top two %s against 35%%." % (pct(ts), pct(t2)))
        if ts >= 15: r.signal("Concentration flag signal", ts, "Largest client %s of revenue." % pct(ts))
        if t2 >= 35 and t2 - ts > .05: r.say("Two clients at 35% or more is worth fixing before going to market.")
        elif ts >= 99.9: r.say("One client is the whole company. A buyer would treat its contract as the thing being bought.")
    for m, k, q, drv in ASK:
        x = load(m)
        if x and k in x["facts"] and fresh(m, today): have.append([drv, m, x["date"]])
        elif x and k in x["facts"]: gaps.append([q, drv, "%s is out of date (%s). Run it again." % (m, x["date"])])
        else: gaps.append([q, drv, "Give the list of software you use, with owner and cost." if m == "M04" else "Give this file: %s." % {"M02": "list of procedures", "M03": "weekly scorecard", "M05": "clients with revenue", "M06": "deals", "M07": "list of AI tools in use", "M08": "projects with budgets", "M12": "list of data and where it lives"}.get(m, "the one for " + m)])
    if fact("M02", "single_person"): gaps.append(["Who covers the %d processes that only one person can do?" % fact("M02", "single_person"), "Key-person risk", "Train a second person."])
    if fact("OWED", "over90") and fresh("OWED", today, 45): gaps.append(["Will the %s that is more than 90 days late ever be paid?" % usd(fact("OWED", "over90"), fact("OWED", "cur")), "Quality of earnings", "Collect it, or ask your accountant how to treat it before a buyer finds it."])
    for s in fact("M04", "untrusted_systems", []): gaps.append(["Why does %s hold duplicate or missing customers?" % s, "Data quality", "Finish the Module 4 clean-up."])
    r.table("Questions a buyer will ask that you cannot answer today", ["Question", "What it proves", "How to close it"], gaps, 20); r.table("Evidence already on file", ["What it proves", "Module", "Dated"], have); r.fact("open_questions", len(gaps)); r.evidence("Valuation Driver Health", "%d of %d buyer questions have current evidence." % (len(have), len(ASK)))
    for m, _, _, _ in ASK:
        if load(m) and m != "M05": h = cell(load(m)["headline"]); r.read(m, h if len(h) < 150 else h[:150].rsplit(" ", 1)[0] + " ...")
    if not files: r.head("A buyer would ask %d questions you cannot answer today. %d of %d proof areas are on file." % (len(gaps), len(have), len(ASK))); r.limit("No earnings file was given, so earnings were not restated.")
    r.rule("Published: 15 percent client line, two clients at 35 percent, and evidence from the other modules."); r.limit("This gives no valuation and no multiple. An accountant or deal advisor must test every adjustment.")
    if gaps: r.next(gaps[0][2] + " It answers: " + gaps[0][0], "CFO", today + dt.timedelta(days=14))
    return r, t

# ---------------------------------------------------------------- Module 7
AIF = {"name": ["ai tool", "tool", "name", "use", "ai use", "system"], "task": ["task", "used for", "purpose", "what it does"], "connects": ["connected", "connected to company systems", "connects to systems", "integrated"], "auto": ["runs on schedule", "scheduled", "runs by itself", "automatic"], "review": ["person reviews", "person reviews every output", "human review", "reviewed"], "personal": ["personal data", "customer data", "personal or regulated data"], "restricted": ["restricted data", "sensitive data"], "account": ["account", "account type", "personal or company account"], "mowner": ["technical owner", "model owner"], "bowner": ["business owner", "owner"], "roi": ["roi", "return"], "ready": ["data readiness"], "sens": ["data sensitivity", "sensitivity"], "err": ["error tolerance", "cost of mistakes"], "effort": ["effort", "implementation effort"], "base": ["baseline accuracy", "accuracy at launch"], "acc": ["accuracy now", "current accuracy", "accuracy"], "inc": ["incidents last 30 days", "incidents"], "live": ["live", "status", "in use"], "source": ["source", "reads from", "data source"]}
def m07(files, a, today):
    g = aeri()
    t = Table(files[0], AIF, ["name"], a["map"], a["dates"]); r = Result("M07", "AI Deployment Canvas", today, files); rows = []; c = {}; stop = []; unk = 0; bad_sys = [norm(x) for x in fact("M04", "untrusted_systems", [])]
    (r.read("M01", "AI gate is %s." % {"red": "locked", "amber": "supervised", "green": "fully open"}[g]) if g else r.say("AI readiness is not scored yet. So no AI use that is connected, runs by itself or has no person checking gets a go. The rulings that do not depend on the score are final.")); dh = dimband("Data Hygiene") == "red"; cb = dimband("Compliance Baseline") == "red"
    for d in t.rows:
        q = {k: yes(d.get(k)) for k in ("connects", "auto", "review", "personal", "restricted")}; miss = [k for k in ("connects", "auto", "review", "restricted") if q[k] is None]
        live = yes(d.get("live")) is not False and not re.search(r"idea|planned|proposed|pilot request", norm(d.get("live"))); dep = q["connects"] or q["auto"] or q["review"] is False; why = []
        S, E_ = num(d.get("sens")), num(d.get("err")); grid = [num(d.get(k)) for k in ("roi", "ready", "sens", "err", "effort")]; ok = all(x is not None and 1 <= x <= 5 for x in grid); rank = int(grid[0] + grid[1] + sum(6 - x for x in grid[2:])) if ok else None
        pers = re.search(r"personal|private|own|free", norm(d.get("account")))
        if q["restricted"]: v = "PAUSE"; why.append("restricted data, so the data and privacy check comes first")
        elif miss and not dep: v = "UNKNOWN"; unk += 1; why.append("not answered: " + ", ".join({"connects": "connected to systems", "auto": "runs by itself", "review": "person reviews", "restricted": "restricted data"}[m] for m in miss))
        elif not dep: v = "YES"; why.append("move it to a company account" if pers else "advisory only, a person reviews every output")
        elif g is None: v = "WAIT"; why.append("AI readiness is not scored yet")
        elif g == "red": v = "PAUSE" if live else "WAIT"; why.append("the gate is locked")
        elif not ok: v = "WAIT"; why.append("score it on the five-part grid first")
        elif g == "amber" and (S >= 4 or E_ >= 4): v = "WAIT"; why.append("supervised mode takes low-risk uses only")
        else: v = "YES"; why.append("start in the sandbox" if not live else "a person reviews every output" if g == "amber" else "standard oversight")
        if dep and v == "YES" and d.get("source") and same_system(d["source"], bad_sys): v = "WAIT"; why = ["it reads from %s, which failed the Module 4 data check" % d["source"]]; r.read("M04", "%s failed its data check." % d["source"])
        inc = num(d.get("inc")) or 0; ba, ac = num(d.get("base")), num(d.get("acc")); lim = 3 if (E_ or 0) >= 4 else 5
        if inc >= 2: why.append("%d incidents in 30 days, so back to a supervised pilot" % inc); v = "PAUSE" if v in ("YES", "WAIT") else v
        if ba is not None and ac is not None and ba <= 1 and ac <= 1: ba, ac = ba * 100, ac * 100
        if ba is not None and ac is not None and ba - ac > lim + 1e-9: why = [x for x in why if x != "a person reviews every output"]; why.append("accuracy down %s points, limit %d, so a person reviews every output until it is retrained" % (("%.1f" % (ba - ac)).rstrip("0").rstrip("."), lim)); r.signal("Audit result signal", "event", "%s is outside its accuracy limit." % cell(d["name"]))
        if dep and cb and q["personal"]: why.append("compliance is red, so a person stays in the loop")
        if dep and dh and re.search(r"predict|score|scoring|model|forecast|machine", norm(d["name"] + " " + d.get("task", ""))): v = "WAIT" if v == "YES" else v; why.append("data hygiene is red, so machine learning models stay restricted")
        if S is not None and S >= 4: r.signal("Project Data Sensitivity score", S, cell(d["name"]))
        no = [n for n, k in (("technical owner", "mowner"), ("business owner", "bowner")) if blank(d.get(k))]
        c[v] = c.get(v, 0) + 1; rows.append([d["_row"], d["name"], "deployment" if dep else "assistant" if not miss else "unclear", v, "; ".join(why), rank if rank else "", ", ".join(no) or "both named"])
        if v == "PAUSE": stop.append(d)
    order = {"PAUSE": 0, "WAIT": 1, "UNKNOWN": 2, "YES": 3}; rows.sort(key=lambda x: (order[x[3]], x[1].lower()))
    r.head("AI uses: %d. Pause now: %d. Wait: %d. Go on: %d. Not answered yet: %d." % (len(rows), c.get("PAUSE", 0), c.get("WAIT", 0), c.get("YES", 0), unk))
    r.table("A ruling on every AI use", ["Row", "Use", "Type", "Ruling", "Because", "Rank of 25", "Owners missing"], rows, 60); r.fact("register", len(rows)); r.fact("paused", [d["name"] for d in stop]); r.fact("ai_uses", [[x[1], x[3]] for x in rows])
    r.track("ai uses", "AI uses", [(d["name"], "") for d in t.rows], [(x[1], {"PAUSE": "must pause: ", "WAIT": "must wait: ", "UNKNOWN": "not answered yet: "}[x[3]] + x[4], next((d.get("bowner") for d in t.rows if d["name"] == x[1]), ""), []) for x in rows if x[3] != "YES"])
    full = sum(x[6] == "both named" for x in rows); r.evidence("AI Register Completeness", "%d of %d AI uses have both owners named." % (full, len(rows)))
    pa = [d for d in t.rows if re.search(r"personal|private|own|free", norm(d.get("account")))]
    if pa: r.say("Uses on personal accounts: %d. Move them to a company account. Do not punish anyone, or the next list will be shorter and wrong." % len(pa))
    export("ai-register.csv", ["row", "use", "type", "ruling", "because", "rank", "owners missing"], rows); r.say("Your AI register: vwcg-os-data/lists/ai-register.csv")
    r.rule("Published: assistant use belongs to Module 4 and deployments to Module 7. Below 40 the gate is locked, 40 to 70 is supervised. Two incidents in 30 days returns a use to pilot. Accuracy limit 5 points, or 3 where mistakes are costly."); r.rule("Starting value: low risk means data sensitivity and error tolerance both under 4.")
    if g is None: r.limit("Without the readiness score, nobody can say whether the waiting uses may run. Five questions decide it: data, written processes, attitude to AI, compliance and connected systems.")
    r.limit("This list holds only what people told you. Compare it with software bills and single sign-on logs."); 
    if stop: r.next("Pause \"%s\" today and tell its users why." % cell(stop[0]["name"]), stop[0].get("bowner") or "AI governance lead", today, stop[0]["name"])
    elif unk: r.next("Answer the open questions for the %d unclear uses." % unk, "AI governance lead", today + dt.timedelta(days=7))
    else: r.next("Name both owners for every use on the register.", "AI governance lead", today + dt.timedelta(days=14))
    return r, t

# ---------------------------------------------------------------- Module 8
PROJ = {"name": ["project", "project name", "initiative", "name"], "budget": ["budget", "approved", "approved budget", "total budget", "amount"], "spent": ["spent", "actual", "actual spend", "spend to date"], "plan": ["planned to date", "planned spend", "plan to date"], "tier": ["tier", "current tier"], "c1": ["previous checkpoint", "checkpoint 1", "last checkpoint", "gate last time"], "c2": ["latest checkpoint", "checkpoint 2", "this checkpoint", "gate now", "gate status"], "rel": ["released", "money released", "advanced", "tranche released"], "rev": ["depends on revenue", "revenue dependent", "needs sales growth"], "owner": ["owner", "lead", "project lead"], "hire": ["roles needed", "hires needed"], "ai": ["uses ai", "ai project"], "state": ["state", "status"]}
def tier(b): return 1 if b <= 25000 else 2 if b <= 100000 else 3 if b <= 500000 else 4
def m08(files, a, today):
    t = Table(files[0], PROJ, ["name", "budget"], a["map"], a["dates"]); cur = t.money("budget"); r = Result("M08", "Agile Capital Allocation", today, files); rows = []; past = []; frozen = over = 0; board = dimband("Financial Discipline") == "red"; pv = fact("M06", "pv2_band"); late = {norm(x[0]): x for x in fact("M11", "late_projects", [])}; ai = {norm(x[0]): x[1] for x in fact("M07", "ai_uses", [])}; unk = 0
    if board: r.read("M01", "Financial Discipline is red, so the board signs every gate exception.")
    for d in t.rows:
        b = num(d["budget"]); s = num(d.get("spent")); pl = num(d.get("plan")); c1, c2 = colour(d.get("c1")), colour(d.get("c2")); why = []; killed = bool(re.search(r"kill|stopped|cancel", norm(d.get("state"))))
        if b is None: r.limit("\"%s\" has no readable budget and was skipped." % cell(d["name"])); continue
        T = tier(b); tl = num(re.sub(r"[^\d]", "", d.get("tier", "")) or None); left = max(0, b - (s or 0)); rel = yes(d.get("rel"))
        if killed: v = "STOPPED"; r.signal("Gate status signal", "event", "%s was stopped." % cell(d["name"]))
        elif c1 is None or c2 is None: v = "NO EVIDENCE"; why.append("needs two gate readings"); unk += 1
        elif c1 == c2 == "red": v = "FREEZE"; why.append("red twice running"); frozen += left if s is not None else 0
        elif c1 == c2 == "green": v = "RELEASE"; why.append("green twice running")
        elif c2 == "green": v = "HOLD"; why.append("one more green reading needed")
        elif c1 != "green": v = "HOLD"; why.append("gate missed twice, bring a mitigation plan")
        else: v = "HOLD"; why.append("gate not met now")
        if v == "RELEASE" and yes(d.get("rev")) and T == 2 and pv == "red": v = "HOLD"; why = ["sales velocity is red, so it cannot move to scaling"]; r.read("M06", "Pipeline velocity is red.")
        if v == "RELEASE" and norm(d["name"]) in ai and ai[norm(d["name"])] in ("PAUSE", "WAIT"): v = "HOLD"; why = ["Module 7 rules %s for this AI use" % ai[norm(d["name"])].lower()]; r.read("M07", "%s: %s." % (cell(d["name"]), ai[norm(d["name"])].lower()))
        if norm(d["name"]) in late: why.append("will slip about %d days, because %s is not hired" % (late[norm(d["name"])][1], late[norm(d["name"])][2])); r.read("M11", "%s waits on an open role." % cell(d["name"]))
        if rel and v in ("HOLD", "FREEZE", "NO EVIDENCE"): past.append([d["_row"], d["name"], usd(b, cur), usd(left, cur) if s is not None else "unknown", "%s already spent while the gate is not met" % usd(s, cur) if s else "money released while the gate is not met"])
        if s is not None and pl:
            x = (s - pl) / pl * 100
            if x > 10: over += 1; why.append("spend %s over plan" % pct(x))
        if s is not None and s > b: why.append("already past its whole budget by %s" % usd(s - b, cur))
        if tl and tl != T: why.append("listed as tier %d, its size makes it tier %d" % (tl, T))
        rows.append([d["_row"], d["name"], "T%d" % T, usd(b, cur), usd(left, cur) if s is not None else "unknown", v, "; ".join(why), d.get("owner", "")]); d["_v"] = v; d["_left"] = left
    if not rows: raise Err("no project has a readable budget")
    o = {"FREEZE": 0, "HOLD": 1, "NO EVIDENCE": 2, "RELEASE": 3, "STOPPED": 4}; rows.sort(key=lambda x: o[x[5]]); n = {k: sum(x[5] == k for x in rows) for k in o}
    r.head("Release %d, hold %d, freeze %d of %d projects.%s%s%s" % (n["RELEASE"], n["HOLD"], n["FREEZE"], len(rows), " No gate evidence: %d." % n["NO EVIDENCE"] if n["NO EVIDENCE"] else "", " Money you can still stop: %s." % usd(frozen, cur) if frozen else "", " Money already out on a gate that is not met: %d." % len(past) if past else ""))
    r.table("Decision for each project", ["Row", "Project", "Tier", "Budget", "Not yet spent", "Decision", "Because", "Lead"], rows, 40); r.table("Money already out on a gate that is not met", ["Row", "Project", "Budget", "Not yet spent", "What happened"], past)
    if unk: r.say("Projects with no gate evidence: %d. Lock two or three gate numbers for each before more money goes out." % unk)
    if over: r.say("Projects more than 10%% over planned spend: %d. Two alerts in a row call for a new quarterly outlook." % over)
    r.track("projects", "projects", [(x[1], "stopped" if x[5] == "STOPPED" else "") for x in rows], [(x[1], {"FREEZE": "frozen: ", "HOLD": "on hold: ", "NO EVIDENCE": "no gate evidence: "}[x[5]] + x[6], x[7], []) for x in rows if x[5] in ("FREEZE", "HOLD", "NO EVIDENCE")]); r.fact("cur", cur); r.fact("frozen_money", frozen)
    ca = {k: num(a.get(k)) for k in ("cash", "income", "costs")}; ow = load("OWED"); ow = ow["facts"] if ow and ow["facts"].get("late") and fresh("OWED", today, 45) else None
    if ow: r.read("M05", "Clients are past due with %s." % usd(ow["late"], ow["cur"]))
    if all(v is not None for v in ca.values()):
        rw = []
        for nm, f in (("As now", 1), ("Income down 10%", .9), ("Income down 20%", .8)):
            burn = ca["costs"] - ca["income"] * f; rw.append([nm, usd(burn, cur) if burn > 0 else "none", "not running down" if burn <= 0 else "%.1f months" % (ca["cash"] / burn), "" if burn <= 0 or ca["cash"] / burn >= 12 or not any(x[2] == "T4" for x in rows) else "under the 12 months that tier 4 needs"])
        rest = sum(d["_left"] for d in t.rows if d.get("_v") not in (None, "STOPPED"))
        if rest: r.limit("The runway does not take off the %s still to be spent on these projects. If your monthly costs leave that out, the cash ends sooner." % usd(rest, cur))
        burn = ca["costs"] - ca["income"]
        if ow and burn > 0 and ow["cur"] == cur:
            soon = ow["late"] - ow["over90"]
            if soon > 0: rw.insert(1, ["If the %s that is up to 90 days late comes in" % usd(soon, cur), usd(burn, cur), "%.1f months" % ((ca["cash"] + soon) / burn), "not in the bank yet"])
            if ow["over90"] > 0: rw.insert(2 if soon > 0 else 1, ["If every overdue invoice is paid, also the %s over 90 days late" % usd(ow["over90"], cur), usd(burn, cur), "%.1f months" % ((ca["cash"] + ow["late"]) / burn), "do not plan on this one"])
            r.limit("The cases with overdue money count it twice if your monthly income already includes those payments. Plan on the first line.")
        elif ow and ow["cur"] != cur: r.limit("The unpaid invoices are in another currency, so they were not added to the cash runway.")
        if not load("OWED"): r.limit("No unpaid invoices were loaded, so money that clients owe is not shown here. If there is a file with them, run it first and then run this again.")
        r.say("Cash as it stands: %s." % ("not running down" if burn <= 0 else "%.1f months" % (ca["cash"] / burn))); r.fact("runway", None if burn <= 0 else round(ca["cash"] / burn, 1))
        r.table("Cash runway", ["Case", "Cash used a month", "Lasts", "Note"], rw); r.rule("Starting value: runway cases at 10 and 20 percent less income.")
    else: r.limit("Give the cash in the bank, monthly income and monthly costs to see how long cash lasts.")
    r.fact("tracker", len(rows)); r.fact("decisions", [[x[1], x[5]] for x in rows]); r.evidence("Gate KPI Integrity", "%d of %d projects have money out on a gate that is not met." % (len(past), len(rows))); r.evidence("Tier Structure Adoption", "%d projects mapped to tiers by size." % len(rows))
    r.limit("Gate colours come from your file. This cannot check whether the gate numbers were fixed before the work began.")
    r.rule("Published: tier 1 up to $25,000, tier 2 up to $100,000, tier 3 up to $500,000, tier 4 above. Money is released after two green readings and frozen after two red ones. Spend alert at 10 percent over plan.")
    top = [d for d in t.rows if d.get("_v") == "FREEZE"] or [d for d in t.rows if d.get("_v") in ("HOLD", "NO EVIDENCE")]
    if top: x = max(top, key=lambda d: d["_left"]); r.next("Decide on \"%s\" at the next monthly capital review: fix, hold or stop." % cell(x["name"]), "CFO", today + dt.timedelta(days=30) if x["_v"] != "FREEZE" else today + dt.timedelta(days=7), x["name"])
    return r, t

# ---------------------------------------------------------------- Module 10
CH = {"name": ["change", "rollout", "name", "project"], "people": ["people affected", "people", "users", "headcount"], "groups": ["teams", "team", "groups", "who"], "live": ["go live", "go live date", "launch", "launch date", "date"], "cust": ["customer facing", "affects customers"], "target": ["target users", "should use it"], "active": ["active users", "really using it", "using it"], "sent": ["sentiment", "mood"], "owner": ["owner", "lead", "sponsor"]}
def m10(files, a, today):
    t = Table(files[0], CH, ["name", "live"], a["map"], a["dates"]); r = Result("M10", "Change Enablement Sprint", today, files); slow = dimband("Change Advocacy") == "red"; loud = dimband("Communication Consistency") == "red"; wk = 8 if slow else 4; low = fact("M11", "pulse_ok") is False; plan = []; red = []; small = 0; act = []; spans = []
    if slow: r.read("M01", "Change Advocacy is red: 8 weeks of preparation and a visible executive sponsor are required.")
    if loud: r.read("M01", "Communication Consistency is red: send each message by email, chat, team meeting and notice board.")
    if low: r.read("M11", "Survey response is under 80 percent, so no extra surveys are added.")
    for d in t.rows:
        g = t.date(d, "live"); n = num(d.get("people"))
        if not g: r.limit("\"%s\" has no readable go-live date." % cell(d["name"])); continue
        if n is not None and n <= 10 and not yes(d.get("cust")): small += 1; continue
        st0 = g - dt.timedelta(weeks=wk); spans.append((st0, g + dt.timedelta(days=30), d)); short = (g - today).days < wk * 7 and g > today
        steps = [(st0 if st0 >= today or g <= today else today, "Say why it changes, who is affected and what stays the same" + (", from the executive sponsor" if slow else "")), (g - dt.timedelta(days=7), "Short how-to per task, 3 to 5 minutes each"), (g, "Go live. Say where to get help")]
        steps += [(g + dt.timedelta(days=x), "Day %d: %s" % (x, y)) for x, y in ((7, "ask how it is going and fix what blocks people"), (30, "measure who really uses it, from system logs"), (90, "confirm it has stuck, or plan a second round"))]
        for when, what in steps:
            if when >= today - dt.timedelta(days=0): plan.append((when, d["name"], what if not (low and "ask how" in what) else "Day 7: watch usage and ask team leads. No survey, because response is too low", d.get("owner", "")))
        if short: act.append("\"%s\" goes live in %d days and needs %d weeks of preparation. Move it to %s or accept a rough start." % (cell(d["name"]), (g - today).days, wk, (today + dt.timedelta(weeks=wk)).isoformat()))
        tu, au = num(d.get("target")) or n, num(d.get("active"))
        if au is not None and tu:
            w = worse(au / tu * 100, a.get("goal") or 80); b = band3(w); age = (today - g).days
            if age > 30 and b == "red": red.append([d["_row"], d["name"], pct(au / tu * 100), "%d days" % age]); r.signal("Adoption metrics signal", "red", cell(d["name"]))
            elif age >= 0 and b != "green": r.say("%s: %s of target users after %d days." % (cell(d["name"]), pct(au / tu * 100), age))
    if not plan and not red and not spans: raise Err("no change in the file is large enough to plan, or none has a readable date") if not small else Err("every change affects 10 people or fewer and no customers, so no formal plan is needed. Columns read: %s If a column about customers was not used, name it with --map." % t.used())
    clash = []
    for i, (s1, e1, d1) in enumerate(spans):
        for s2, e2, d2 in spans[i + 1:]:
            both = set(x.strip().lower() for x in re.split(r"[,;/]", d1.get("groups", "")) if x.strip()) & set(x.strip().lower() for x in re.split(r"[,;/]", d2.get("groups", "")) if x.strip())
            if both and s1 <= e2 and s2 <= e1 and min(e1, e2) >= today: clash.append([d1["name"], d2["name"], ", ".join(sorted(both)), "%s to %s" % (max(s1, s2), min(e1, e2))])
    r.head(act[0] if act else "%s was launched and is not really used: %s of target users." % (cell(red[0][1]), red[0][2]) if red else "%d changes planned with %d weeks of preparation each.%s" % (len(spans), wk, " %d of them hit the same people at the same time." % len({x for c in clash for x in c[:2]}) if clash else ""))
    for x in act[1:]: r.say(x)
    r.table("Launched and not used", ["Row", "Change", "Using it", "Since launch"], red); r.table("Too much at once for the same people", ["Change", "Change", "Team", "Overlap"], clash); plan.sort(key=lambda x: (x[0], x[1])); r.table("Dated plan", ["Date", "Change", "Do this", "Lead"], [[x[0].isoformat()] + list(x[1:]) for x in plan], 40)
    r.fact("dates", [[x[0].isoformat(), x[1], x[2]] for x in plan]); r.fact("failed_adoption", [x[1] for x in red])
    r.track("changes", "changes", [(d["name"], "") for d in t.rows], [(x[1], "launched and not really used: %s" % x[2], next((d.get("owner") for d in t.rows if d["name"] == x[1]), ""), ["who is using it"]) for x in red], ["who is using it"] if t.has("active") else [])
    if small: r.say("Changes too small for a plan (10 people or fewer, no customers): %d." % small)
    if not t.has("active"): r.limit("No column for who is really using it, so adoption is unknown.")
    if not t.has("groups"): r.limit("No team column, so changes that hit the same people cannot be seen.")
    r.limit("Use of a tool does not prove that it helps. Compare the number it was meant to move.")
    r.rule("Published: 4 weeks of preparation, or 8 when leaders resist change. Check on days 7, 30 and 90. Usage that is red after day 30 is escalated. Formal plans start above 10 people or with any customer impact."); r.rule("Starting value: 80 percent of target users is the usage goal.")
    if red: r.next("Find out why \"%s\" is not used. Watch two people try it." % cell(red[0][1]), "change lead", today + dt.timedelta(days=7), red[0][1])
    elif plan: x = plan[0]; r.next("%s: %s." % (cell(x[1]), x[2]), x[3] or "change lead", x[0])
    return r, t

# ---------------------------------------------------------------- Module 11
PU = {"team": ["team", "department", "group"], "asked": ["invited", "asked", "headcount", "sent"], "ans": ["answered", "responses", "responded", "completed"], "now": ["score now", "score", "engagement", "current score", "this survey"], "prev": ["score before", "previous score", "last survey", "prior score"], "left": ["left", "leavers", "left last 12 months"]}
RO = {"role": ["role", "position", "job", "open role", "title"], "team": ["team", "department"], "open": ["opened", "open date", "posted", "date opened"], "fill": ["filled", "filled date", "date filled", "hired", "start date"], "need": ["needed by", "required by", "need date"], "proj": ["project", "for project", "funded project"]}
def m11(files, a, today):
    r = Result("M11", "People and Culture Analytics", today, files); note = None; head = []; got = 0
    if dimband("Psychological Safety Provision") == "red": r.say("People do not feel safe to report bad news, by the Module 1 score. Put that question in every survey until it improves."); r.read("M01", "Psychological Safety Provision is red.")
    if dimband("Communication Consistency") == "red": r.say("Add two questions on how well leaders communicate to the next survey."); r.read("M01", "Communication Consistency is red.")
    for x in (load("M03") or {}).get("signals", []):
        if "people metric" in x["signal"]: r.say("\"%s\" is red on the scorecard. Hold one-to-one talks sooner in the teams that fell." % cell(x["why"])); r.read("M03", "%s is red." % cell(x["why"]))
    for x in fact("M10", "failed_adoption", []): r.read("M10", "%s was launched and is not used." % cell(x)); r.say("\"%s\" was launched and is not used. Ask about it in the next survey." % cell(x))
    for f in files:
        err = None
        try: t = Table(f, PU, ["team", "asked", "ans"], a["map"], a["dates"]); kind = "p"
        except Err as e:
            err = e
            try: t = Table(f, RO, ["role", "open"], a["map"], a["dates"]); kind = "r"
            except Err as e2: raise Err("%s is neither a survey file (team, invited, answered) nor a roles file (role, opened). %s" % (os.path.basename(f), e2))
        note = t; got += 1
        if kind == "p":
            A = sum(num(d["asked"]) or 0 for d in t.rows); B = sum(num(d["ans"]) or 0 for d in t.rows)
            if A <= 0: raise Err("nobody was invited according to this file")
            if B > A: raise Err("more people answered than were invited. Check the two columns.")
            rate = B / A * 100; r.fact("pulse_rate", round(rate, 1)); r.fact("pulse_ok", rate >= 80); r.evidence("Pulse Survey Operability", "Response rate %s." % pct(rate)); hid = 0; mv = []
            if rate < 80: r.signal("Pulse response rate", round(rate, 1), "Under the 80 percent floor.")
            for d in t.rows:
                n = num(d["ans"]) or 0; s, p = num(d.get("now")), num(d.get("prev"))
                if n < 5: hid += 1; continue
                rr = n / num(d["asked"]) * 100 if num(d["asked"]) else 0
                if s is not None and p: w = worse(s, p); mv.append([w, d["team"], "%g" % p, "%g" % s, band3(w).upper(), pct(rr), "under 80% answered, so do not act on it" if rr < 80 else ""])
            mv.sort(key=lambda x: -x[0]); fell = [x for x in mv if x[4] != "GREEN" and not x[6]]
            head.append("Only %s answered, under the 80%% floor, so do not act on these scores yet." % pct(rate) if rate < 80 else "%s answered.%s" % (pct(rate), " %s fell most, from %s to %s." % (cell(fell[0][1]), fell[0][2], fell[0][3]) if fell else " Every team is too small to show, so nothing can be said about any team." if not mv and hid else " There is no earlier score to compare with." if not mv else " No team that can be shown fell by 5% or more." if hid else " No team fell by 5% or more."))
            r.table("Teams, biggest fall first", ["Team", "Before", "Now", "Colour", "Answered", "Note"], [x[1:] for x in mv], 25)
            if hid: r.say("Teams with fewer than five answers, hidden to protect people: %d. A hidden team may have fallen. Talk to those teams in person." % hid)
            if t.has("left"):
                L = [(num(d["left"]) / num(d["asked"]) * 100, d) for d in t.rows if num(d.get("left")) is not None and (num(d["asked"]) or 0) >= 5]; allr = sum(num(d.get("left")) or 0 for d in t.rows) / A * 100; hi = [[d["team"], pct(x)] for x, d in sorted(L, key=lambda y: -y[0]) if x > allr * 1.5 and x > 0]
                r.table("Teams that lose people fastest (company: %s)" % pct(allr), ["Team", "Left in 12 months"], hi, 8)
            if rate < 80: r.next("Tell people what changed because of the last survey, then ask again. Do not add more surveys.", "Head of People", today + dt.timedelta(days=14))
            elif fell: r.next("Ask the %s team what changed, within 48 hours." % cell(fell[0][1]), "team lead", today + dt.timedelta(days=2))
        else:
            T = [(y - x).days for d in t.rows if (x := t.date(d, "open")) and (y := t.date(d, "fill")) and y >= x]; av = st.median(T) if T else None; slip = []; op = []
            for d in t.rows:
                x = t.date(d, "open")
                if not x or t.date(d, "fill"): continue
                age = (today - x).days; due = max(today, x + dt.timedelta(days=round(av))) if av is not None else None; need = t.date(d, "need"); k = (due - need).days if due and need else None; past = av is not None and age > av; op.append([d["role"], d.get("team", ""), age, "past the usual %d days, so ask" % round(av) if past else due.isoformat() if due else "unknown"])
                if k and k > 0: slip.append((k, d, due))
            slip.sort(key=lambda x: -x[0]); r.fact("open_roles", len(op)); r.fact("late_projects", [[d.get("proj"), k, d["role"]] for k, d, _ in slip if not blank(d.get("proj"))])
            if av is None: r.limit("No filled roles with dates, so time to fill is unknown and nothing can be forecast.")
            else:
                r.fact("time_to_fill", av); r.say("Half of your roles take longer than %d days to fill." % round(av))
                if len(T) < 5: r.limit("Time to fill rests on %d filled roles only." % len(T))
            r.track("roles", "open roles", [(d["role"], "filled" if t.date(d, "fill") else "") for d in t.rows], [(d["role"], "will be about %d days late" % k, "", []) for k, d, _ in slip])
            head.append("%s waits on a %s you will not have until about %s, %d days late." % (cell(slip[0][1].get("proj")) if not blank(slip[0][1].get("proj")) else "The team", cell(slip[0][1]["role"]), slip[0][2].isoformat(), slip[0][0]) if slip else ("Open roles: %d. None is forecast to miss its date." if av is not None else "Open roles: %d. Nothing can be forecast, because no filled role in the file has both dates.") % len(op) + (" %d of them %s already been open longer than usual, so ask for a real date." % (len(L_), "has" if len(L_) == 1 else "have") if (L_ := [x for x in op if x[3].startswith("past")]) else ""))
            r.table("Projects that will slip because of hiring", ["Role", "Project", "Needed by", "Likely filled", "Days late"], [[d["role"], d.get("proj", ""), t.date(d, "need").isoformat(), due.isoformat(), k] for k, d, due in slip]); r.table("Open roles", ["Role", "Team", "Days open", "Likely filled"], op, 20)
            if slip and not r.d["next"]: r.next("Move the date of the project or bring in cover for the %s role." % cell(slip[0][1]["role"]), "hiring manager", today + dt.timedelta(days=7))
    r.head(" ".join(head)); r.rule("Published: 80 percent response floor, team leads review within 48 hours, time to fill moves project dates."); r.rule("Our own limit: groups under five answers are hidden, and no person is ever scored."); r.limit("Scores show how people answered, not why."); r.rule("If you track representation or pay equity, use it to look for problems and get employment counsel before tying it to anyone's job or pay.")
    return r, note

# ---------------------------------------------------------------- Module 12
DA = {"name": ["data", "data set", "dataset", "data asset", "what", "name"], "system": ["system", "where", "stored in", "tool", "location"], "personal": ["personal", "personal data", "about people"], "whose": ["about whom", "whose", "people type"], "tier": ["tier", "classification", "label"], "pia": ["privacy review", "pia", "privacy review done", "assessed"], "live": ["live", "in use", "status"], "ai": ["used by ai", "ai use", "ai tool"], "owner": ["owner", "data owner"]}
RK = {"risk": ["risk", "threat", "scenario"], "like": ["likelihood", "probability", "chance"], "imp": ["impact", "damage"], "owner": ["owner"], "due": ["due", "due date", "fix by"]}
TIERS = ["Public", "Internal", "Confidential", "Restricted"]; HOW = {"Public": "no limits", "Internal": "normal access control", "Confidential": "encrypt, access by role", "Restricted": "strongest encryption, need to know only, log every access"}
def m12(files, a, today):
    r = Result("M12", "Cyber, Data Privacy and Security", today, files); note = None; head = []; red = dimband("Compliance Baseline") == "red"
    if red: r.read("M01", "Compliance Baseline is red, so customer personal data counts as Restricted.")
    for f in files:
        try: t = Table(f, RK, ["risk", "like", "imp"], a["map"], a["dates"]); kind = "k"
        except Err: t = Table(f, DA, ["name", "system"], a["map"], a["dates"]); kind = "d"
        note = t
        if kind == "k":
            R = []
            for d in t.rows:
                w = {"low": 1, "medium": 3, "med": 3, "high": 5, "critical": 5}; x = num(d["like"]); y = num(d["imp"]); x = w.get(norm(d["like"])) if x is None else x; y = w.get(norm(d["imp"])) if y is None else y
                if x is None or y is None or not (1 <= x <= 5 and 1 <= y <= 5): r.limit("Risk \"%s\" needs likelihood and impact from 1 to 5." % cell(d["risk"])); continue
                R.append((x * y, d))
            R.sort(key=lambda z: -z[0]); r.table("Risks, worst first", ["Risk", "Score of 25", "Owner", "Fix by"], [[d["risk"], "%g" % s, d.get("owner") or "NO OWNER", d.get("due") or "NO DATE"] for s, d in R]); r.fact("risks", len(R)); r.evidence("Threat Model Currency", "%d risks scored, %d with an owner." % (len(R), sum(not blank(d.get("owner")) for _, d in R)))
            r.track("risks", "risks", [(d["risk"], "") for d in t.rows], [(d["risk"], "nobody owns the fix", "", ["owner"]) for _, d in R if blank(d.get("owner"))], ["owner"] if t.has("owner") else [])
            if R: head.append("Top risk: %s." % cell(R[0][1]["risk"]))
            continue
        rows = []; nopia = []; low = []; unk = []; stopai = []; cnt = {}
        for d in t.rows:
            n = norm(d["name"] + " " + d.get("whose", "")); pers = yes(d.get("personal")); why = ""
            if re.search(r"health|medical|patient|payment|card|bank account|social security|ssn|passport|trade secret|password|biometric|formula", n): T = 3; why = "health, payment, identity or trade secret"
            elif re.search(r"financ|invoice|contract|payroll|salary|customer|client|pricing|legal|employee|personnel|hr\b", n) or pers: T = 2; why = "financial, contract or personal data"
            elif re.search(r"marketing|published|brochure|website|press|public", n): T = 0; why = "meant to be public"
            elif re.search(r"operat|schedule|process|inventory|internal|project|procedure", n): T = 1; why = "day-to-day business data"
            else: T = 1; why = "not recognised, so check it"; unk.append(d["name"])
            if red and (pers or (yes(d.get("personal")) is None and re.search(r"contact|address|list|record|profile|email|phone|personal", n))) and re.search(r"customer|client|patient|consumer", n) and T < 3: T = 3; why = "customer personal data while compliance is red"
            have = next((i for i, x in enumerate(TIERS) if norm(x) == norm(d.get("tier"))), None)
            if have is not None and have < T: low.append([d["_row"], d["name"], TIERS[have], TIERS[T]])
            T = max(T, have if have is not None else 0); cnt[T] = cnt.get(T, 0) + 1; live = yes(d.get("live")) is not False and norm(d.get("live")) != "planned"; pia = yes(d.get("pia"))
            if T >= 2 and live and pia is not True: nopia.append([d["_row"], d["system"], d["name"], TIERS[T], "no" if pia is False else "not recorded"])
            au = d.get("ai", ""); usesai = yes(au) or (yes(au) is None and not blank(au))
            if T == 3 and usesai: stopai.append([d["_row"], au if yes(au) is None else "AI on " + d["system"], d["name"], d["system"]])
            rows.append((T, [d["_row"], d["name"], d["system"], TIERS[T], HOW[TIERS[T]], why]))
        rows.sort(key=lambda x: -x[0]); r.table("AI and connections to pause, because of the data they touch", ["Row", "AI use", "Data", "System"], stopai); r.table("Live without a privacy review", ["Row", "System", "Data", "Tier", "Review"], nopia); r.table("Labelled too low", ["Row", "Data", "Label now", "Should be"], low); r.table("Every data set and how to handle it", ["Row", "Data", "System", "Tier", "Handling", "Because"], [x[1] for x in rows], 40)
        head.append("%d data sets: %d Restricted, %d Confidential. %d live systems hold sensitive data with no privacy review on record.%s" % (len(rows), cnt.get(3, 0), cnt.get(2, 0), len({norm(x[1]) for x in nopia}), " AI uses to pause: %d." % len(stopai) if stopai else ""))
        r.fact("tiers", {TIERS[k]: v for k, v in cnt.items()}); r.fact("restricted_systems", sorted({x[1][2] for x in rows if x[0] == 3})); r.evidence("Data Classification Enforcement", "%d data sets placed in tiers, %d were labelled too low." % (len(rows), len(low))); r.evidence("PIA Gating", "%d sensitive data sets are live without a recorded privacy review." % len(nopia))
        r.track("data sets", "data sets", [(d["name"], "") for d in t.rows], [(x[2], "live with no privacy review on record (%s)" % x[1], "", ["privacy review"]) for x in nopia], ["privacy review"] if t.has("pia") else [])
        if nopia: r.signal("PIA status signal", "event", "%d open privacy reviews." % len(nopia))
        inv = fact("M04", "tools", []); miss = [x for x in inv if norm(x) not in {norm(d["system"]) for d in t.rows}]
        if miss: r.read("M04", "The tool list has %d tools." % len(inv)); r.say("Tools in your Module 4 list with no data recorded here: %s." % ", ".join(cell(x) for x in miss[:12]))
        reg = [x[0] for x in fact("M07", "ai_uses", [])]
        if reg:
            seen = " ; ".join(norm(d.get("ai")) for d in t.rows); un = [x for x in reg if norm(x) not in seen]; r.read("M07", "The AI register holds %d uses." % len(reg))
            if un: r.say("AI uses in the Module 7 register with no data recorded here: %s." % ", ".join(cell(x) for x in un[:12]))
        if unk: r.limit("Not recognised and set to Internal until someone checks: %s." % "; ".join(cell(x) for x in unk[:8]))
        if stopai: r.next("Pause \"%s\" until the data owner has assessed it." % cell(stopai[0][1]), "security lead", today, stopai[0][2])
        elif nopia: r.next("Do the privacy review for %s first." % cell(nopia[0][1] if not blank(nopia[0][1]) else nopia[0][2] or "row %d" % nopia[0][0]), "security lead", today + dt.timedelta(days=14))
    team = a.get("team") or {}
    need = ["incident lead", "backup lead", "system owner", "legal contact", "insurer contact", "communications"]; miss = [x for x in need if not team.get(x)]
    if team or a.get("incident"):
        w = lambda k: team.get(k) or "NOT NAMED"
        r.table("First hour and first day, if something happens", ["When", "Do this", "Who"], [["0 to 15 min", "Confirm it is real. Rate it critical, high, medium or low", w("incident lead")], ["15 to 30 min", "Critical or high: cut the affected system off", w("system owner")], ["30 to 60 min", "Save logs and copies. Write down times", w("system owner")], ["Hour 1 to 4", "Find what was reached and how many people it affects", w("incident lead")], ["Hour 1 to 4", "Call the lawyer. They decide who must be told and by when", w("legal contact")], ["Hour 4 to 24", "Remove the cause. Tell staff what to do and not do", w("communications")], ["Hour 4 to 24", "Tell the insurer", w("insurer contact")]]); r.fact("incident_gaps", miss)
        if miss: r.say("Names missing from the incident sheet: %s. Fill them in before you need them." % ", ".join(miss))
        r.evidence("Incident Response Readiness", "%d of %d incident roles are named." % (len(need) - len(miss), len(need)))
    if not head: head.append("Incident sheet ready.")
    r.head(" ".join(head)); r.rule("Published: four tiers with handling rules, a privacy review before go-live, a first hour of triage and a first day of response."); r.limit("Tiers were judged from the names of the data sets, not from the data. A person must confirm them."); r.limit("This is not legal or security advice. Counsel decides what the law requires after an incident.")
    return r, note

# ---------------------------------------------------------------- more headings
ALSO = {   # headings that count only when the whole heading matches
    "DEALS": {"name": ["account deal", "deal title", "pipeline deal", "project name", "sales opportunity"], "amount": ["contract value", "estimated revenue", "opportunity value", "potential revenue", "sales amount", "total deal size"], "stage": ["current stage", "funnel stage", "opportunity stage", "sales stage"], "created": ["added date", "deal created", "entry date", "opened date", "opportunity created", "record created"], "close": ["anticipated close", "estimated close date", "expected closing", "forecast close date", "projected close", "target close date"], "next": ["action required", "follow up action", "next touchpoint", "planned action", "sales next step", "upcoming activity"], "days": ["current stage days", "days at stage", "days since stage change", "stage age", "stage aging"], "owner": ["responsible rep"], "lost": ["deal loss reason", "non win reason", "opportunity loss reason", "why lost"]},
    "CL": {"name": ["account name", "business name"], "rev": ["12 month sales", "ltm revenue", "past year revenue", "revenue ttm"], "u1": ["baseline orders", "earlier usage", "last period orders", "orders previous period", "previous period usage", "prior orders"], "u2": ["current orders", "latest usage", "orders current period", "orders to date", "recent orders", "this period usage"], "out": ["account health", "customer health", "health", "health indicator", "rag status", "risk rating", "traffic light"], "nps": ["customer nps", "net promoter", "net promoter score", "nps rating", "nps score", "promoter score", "survey nps"], "late": ["accounts receivable days late", "invoice days overdue", "late payment days", "overdue days", "payment days late", "payment delay"], "status": ["account status", "customer status", "engagement status", "lifecycle stage", "relationship status", "service status"], "owner": ["client manager", "customer success manager", "relationship manager"]},
    "OW": {"name": ["account name", "customer account", "customer client"], "inv": ["bill number", "invoice reference", "reference number"], "due": ["date due", "due by", "due on", "invoice due date", "payment due date", "terms due date"], "open": ["current balance", "outstanding balance", "receivable balance", "remaining balance", "unpaid amount"], "status": ["account status", "collection status", "invoice state", "payment state", "payment status", "receivables status"], "owner": ["client manager", "collections owner", "relationship manager", "responsible rep"]},
    "CUST": {"name": ["business", "business name", "customer company", "organization name"], "email": ["business email", "customer email", "e mail address", "email 1"]},
    "KPIS": {"metric": ["measure name", "metric name", "performance measure", "scorecard item"], "owner": ["kpi owner", "metric lead", "point person", "responsible", "responsible manager"], "target": ["benchmark", "desired level", "goal value", "plan value", "target value", "threshold"], "better": ["better when", "desired trend", "goal direction", "good as", "optimization direction", "performance direction", "preferred trend"]},
    "SOPS": {"name": ["procedure name", "procedure title", "process name", "process procedure", "sop title", "task name", "work instruction"], "owner": ["accountable owner", "department owner", "procedure owner", "sop owner"], "review": ["date last reviewed", "most recent review", "procedure review date", "review completed date", "reviewed on", "sop review date"], "people": ["authorized users", "capable staff count", "coverage count", "cross trained staff", "number qualified", "people who can perform", "performers count", "qualified staff count"], "written": ["document status", "documentation status", "draft final", "procedure stage", "procedure status", "sop status", "written or draft", "written status"]},
    "AIF": {"name": ["ai application", "application", "model or tool", "platform", "product", "service name", "tool name"], "task": ["business task", "intended use", "primary function", "task supported", "use case", "work performed"], "account": ["account classification", "account ownership", "account scope", "personal or business"], "connects": ["business systems connected", "integrated with internal systems"], "auto": ["recurring execution", "runs automatically", "scheduled automation", "scheduled without user"], "review": ["human oversight", "output reviewed", "person validates output", "quality check by person", "review before use", "reviewer required"], "restricted": ["accesses restricted information", "confidential data", "high sensitivity data", "regulated data exposure", "restricted data access", "restricted data involved", "sensitive business data"], "personal": ["customer data included", "employee data involved", "handles personal data", "personal data access", "personal information exposure", "personally identifiable data", "pii involved", "processes personal information"], "live": ["active in business", "currently active", "go live status", "operational"], "bowner": ["accountable business lead", "business responsible", "business sponsor", "department owner", "functional owner", "owning department", "process owner"], "mowner": ["application owner", "engineering owner", "it owner", "platform administrator", "system administrator", "technical contact", "technology lead"], "inc": ["30 day incident count", "incidents past month", "issues in last 30 days", "monthly incident total", "number of incidents 30d", "recent incidents", "security events 30 days"]},
    "PROJ": {"name": ["initiative name", "job name", "project description", "project reference", "project title", "workstream name"], "budget": ["approved project budget", "authorized budget", "budget approved", "budget baseline", "original approved budget", "sanctioned budget", "total approved funding"], "spent": ["actual cost to date", "actuals to date", "cost to date", "costs incurred", "cumulative spend", "total spent"], "plan": ["baseline spend to date", "budgeted spend to date", "expected spend to date", "planned cost to date", "planned cumulative cost", "planned spend to date", "spend plan to date"], "c1": ["last checkpoint colour", "last rag rating", "previous health color", "previous rag", "previous traffic light", "prior checkpoint color", "prior rag status", "prior review colour"], "c2": ["current checkpoint colour", "current health color", "current rag", "current traffic light", "latest checkpoint color", "latest rag rating", "latest rag status", "most recent review color"], "rel": ["funds released"], "state": ["current status", "delivery status", "lifecycle status", "overall status", "progress status", "project phase", "project status", "work status"], "owner": ["accountable lead", "delivery lead", "lead contact", "lead owner", "project manager", "project owner"]},
    "EARN": {"line": ["add back", "adjustment", "adjustment description", "adjustment item", "earnings adjustment", "expense add back", "line item", "normalization item"], "amount": ["add back amount", "adjustment amount", "adjustment value", "dollar amount", "earnings adjustment amount", "expense amount", "normalized amount"], "type": ["add back type", "adjustment category", "adjustment type", "classification", "expense type", "normalization category", "reported one time owner", "treatment"]},
    "CH": {"name": ["change name", "change title", "initiative", "planned change", "project name", "release name", "workstream"], "people": ["affected staff", "affected users", "audience affected", "employee impact", "impacted employees", "impacted people", "users impacted"], "groups": ["affected teams", "business units", "departments", "groups involved", "impacted departments", "relevant teams", "team owners"], "live": ["deployment date", "effective date", "implementation date", "planned live date", "release date", "target date"], "cust": ["client visible", "customer communication needed", "customer impact", "customer touchpoint", "customer visible", "external audience", "external change"], "active": ["actual users", "adoption count", "current users", "live users", "people using it", "usage confirmed", "users in practice"], "owner": ["business owner", "change lead", "change manager", "implementation lead", "point of contact", "project lead"]},
    "PU": {"team": ["business unit", "division", "team name", "workgroup"], "asked": ["invitations sent", "invited count", "invited participants", "invitees", "number invited", "people invited", "survey invites", "total invited"], "ans": ["completed surveys", "number responded", "participants responded", "people who answered", "respondents", "response count", "responses received", "total responses"], "prev": ["baseline score", "last survey score", "previous survey score", "prior period score", "score last time"], "now": ["current survey score", "latest score", "new score", "present score", "score this time", "this period score"]},
    "RO": {"role": ["job role", "job title", "opening", "position title", "requisition title", "role name", "vacancy"], "team": ["business unit", "department name", "division", "functional area", "hiring team", "owning team", "team name"], "open": ["date created", "hiring start date", "opening date", "posted date", "request date", "requisition opened"], "fill": ["closed date", "fill date", "filled on", "hire date", "offer accepted date", "placement date", "position filled"], "need": ["desired start date", "hire by date", "need by date", "needed date", "target start date"], "proj": ["client project", "initiative", "program", "project name", "workstream"]},
    "DA": {"name": ["data category", "data description", "dataset name", "file or database", "information type", "record type"], "system": ["application", "database", "platform", "repository", "storage location", "system of record"], "personal": ["personal data about"], "tier": ["confidentiality", "data classification", "information class", "privacy class", "risk level", "security level", "sensitivity"], "pia": ["approval status", "dpia completed", "privacy assessment", "privacy check", "review status", "reviewed"], "ai": ["ai system", "ai vendor", "algorithm", "ml use case", "model or application"]},
    "RK": {"risk": ["hazard", "risk description", "risk event", "risk name", "risk statement"], "like": ["chance of occurrence", "likelihood rating", "likelihood score", "occurrence rating", "probability rating", "probability score"], "imp": ["business impact", "consequence", "impact rating", "impact score", "loss magnitude", "severity", "severity rating"], "owner": ["accountable owner", "action owner", "responsible owner", "risk manager", "risk owner"], "due": ["action due date", "completion date", "mitigation due", "resolution date", "risk due date", "target completion date", "target date"]},
    "TOOLSF": {"name": ["platform", "product", "system name", "technology", "tool name"], "owner": ["business owner", "custodian", "department owner"], "api": ["api connection", "api enabled", "api integration", "api used"], "objects": ["business data", "content stored", "data categories", "data stored", "data types", "information held", "records managed", "sensitive data"], "refresh": ["data refresh", "refresh frequency", "refresh interval", "update frequency", "update schedule"], "cost": ["monthly charge", "monthly fee", "monthly price", "monthly spend", "recurring monthly cost", "subscription per month"], "use": ["business purpose", "use case", "what it supports"]}}
for _n, _d in ALSO.items():
    for _k, _v in _d.items(): globals()[_n][_k] += ["=" + _x for _x in _v]
def _t(**k): return {f: t for t, fs in k.items() for f in fs.split()}
for _f, _d in ((DEALS, _t(n="amount days", d="created close closed entered", t="name stage", w="status")), (SOPS, _t(d="review", n="people", t="name area owner code", w="written")), (KPIS, _t(t="metric owner", n="target amber red")), (CUST, _t(t="name", d="updated")), (TOOLSF, _t(t="name owner", n="cost")),
    (CL, _t(t="name owner", n="rev u1 u2 u0 nps late", s="sat", c="out", d="start first renew", w="status")), (OW, _t(t="name", n="open amount paid days", d="due date", w="status")), (EARN, _t(t="line type", n="amount")), (AIF, _t(t="name", y="connects auto review personal restricted", n="roi ready sens err effort base acc inc")),
    (PROJ, _t(t="name owner", n="budget spent plan tier", c="c1 c2", y="rel rev ai", w="state")), (CH, _t(t="name owner groups", n="people target active", d="live", y="cust")), (PU, _t(t="team", n="asked ans now prev left")), (RO, _t(t="role team", d="open fill need")), (DA, _t(x="name", t="system", k="tier", y="personal pia")), (RK, _t(t="risk owner", d="due"))): TYPES[id(_f)] = _d
for _f, _d in ((DEALS, {"close": "the expected close date", "next": "the next step"}), (CL, {"u2": "usage or orders now", "u1": "usage or orders before", "out": "an outcome or health colour", "late": "days late in paying", "nps": "an NPS or satisfaction score"}), (OW, {"due": "the due date"}),
    (SOPS, {"review": "the last review date", "people": "how many people can do it", "written": "written or draft"}), (AIF, {"account": "personal or company account", "connects": "connected to company systems", "review": "a person reviews the output", "personal": "personal data", "restricted": "restricted data"}),
    (PROJ, {"spent": "spent so far", "plan": "planned spend to date", "c1": "the previous checkpoint colour", "c2": "the latest checkpoint colour", "rel": "money already released"}), (CH, {"people": "people affected", "live": "the go-live date", "cust": "customers affected", "active": "people really using it"}), (PU, {"prev": "the earlier score", "now": "the present score"}),
    (RO, {"need": "the date needed", "proj": "the project that waits"}), (DA, {"personal": "personal data yes or no", "tier": "the classification", "pia": "privacy review done", "ai": "which AI uses it"}), (RK, {"due": "the due date"})): WANT[id(_f)] = _d
