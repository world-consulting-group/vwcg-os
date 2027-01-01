# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""The module tools of VWCG OS. Each one takes a file the company already has and returns a Result.
Rules marked "Published" come from the module page. Rules marked "Starting value" are ours and can be tuned."""
import datetime as dt, json, os, re, statistics as st
import judge
from toolkit import *

def tdata(): return DATA
def dimband(d, m="M01"):
    """The last colour of a dimension. Module 1 comes from the last round that scored it."""
    r = gate_round() if m == "M01" and gate_round() else latest_round(); return (r or {}).get("cells", {}).get(m + "|" + d, {}).get("band")
def aeri(): return ((gate_round() or {}).get("aeri") or {}).get("band")
def alive(v):
    """In use, not in use, or not said. A word that nobody can read is not guessed."""
    n = norm(v)
    if not n or blank(v): return None
    if re.search(r"\b(not (yet )?(started|begun|launched)|not yet)\b", n): return False
    if re.search(r"^(not|no longer|never|isn t|non)\b.*\b(active|running|used|in use|live|deployed|enabled|production|on)\b|\b(on hold|paused|suspended|on pause)\b", n): return False
    if re.search(r"\b(retired|archived?|decommission\w*|stopped|discontinued|sunset|inactive|not in use|not live|no longer|ended|closed|removed|deleted|cancell?ed|disabled|switched off|off|unused)\b", n): return False
    if re.search(r"\b(idea|planned|plan|proposed|pilot request|future|evaluating|under review)\b", n): return False
    y = yes(v)
    if y is not None: return y
    return True if re.search(r"\b(in use|active|in production|production|running|on|pilot|piloting|testing|deployed|enabled|daily|weekly|used)\b", n) else None
def retired(v): return alive(v) is False and bool(norm(v)) and not re.search(r"\b(idea|planned|plan|proposed|pilot request|future|evaluating|under review|not yet|not started|not begun|not launched)\b|^(n|no|false|0|open|pending|missing|not done)$", norm(v))
class Notes:
    """The notes and columns of several files together, so that a warning about the first is not lost behind the second."""
    def __init__(self, ts):
        self.notes = [x for t in ts for x in t.notes]; self.ts = ts; self.asof = min((t.asof for t in ts if t.asof), default=None)
    def used(self): return " ".join(("File %d: " % (i + 1) if len(self.ts) > 1 else "") + t.used() for i, t in enumerate(self.ts))

# ---------------------------------------------------------------- Module 6
def IGNORE_():
    import toolkit; return toolkit.IGNORE
def IGN(): return [norm(x) for x in IGNORE_()]
def rest(t):
    """The columns that nobody has read yet, so that a missing field is never called absent while its column stands in the file."""
    f = [re.sub(r"\s+", " ", h) for h in t.free if h]
    return " Columns not used: %s%s. If one of them holds it, say so and run it again." % ("; ".join(f[:10]), " and %d more" % (len(f) - 10) if len(f) > 10 else "") if f else ""
DEALS = {"name": ["deal name", "opportunity name", "deal", "opportunity", "name", "title"], "amount": ["amount", "deal value", "value", "deal amount", "opportunity amount", "price", "revenue"],
    "stage": ["stage", "deal stage", "pipeline stage", "stage name"], "created": ["created", "create date", "created date", "date created", "created on", "created at", "open date", "opened"],
    "close": ["close date", "expected close date", "closing date", "expected close", "closed date", "close"], "closed": ["actual close date", "won date", "closed on", "won time", "date closed"],
    "next": ["next step", "next activity", "next action", "next steps", "next activity date"], "entered": ["stage entered", "date entered stage", "stage change date", "date entered current stage", "entered current stage", "date entered deal stage", "last stage change date", "last stage change", "stage since", "time in stage since"],
    "days": ["days in stage", "time in stage", "stage duration", "age in stage"], "status": ["status", "deal status", "is won", "outcome"], "lost": ["lost reason", "loss reason", "closed lost reason", "reason lost", "lost reason code"], "owner": ["owner", "deal owner", "opportunity owner", "rep", "sales rep", "account executive"],
    "posted": ["request date", "request posted", "solicitation date", "solicitation posted", "rfp date", "rfp posted", "date posted", "posted date", "posting date"]}
def stagedays(v):
    """12, 12.4, "12 days", "2 weeks 3 days", "3 months" as days. None when unreadable."""
    x = num(v) if not re.search(r"[a-z]", str(v or ""), re.I) else None   # "50m" is no amount of money here
    if x is not None: return x
    p = re.findall(r"(\d+(?:\.\d+)?)\s*(years?|yrs?|y|months?|mos?|weeks?|wks?|w|days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)\b", str(v or "").lower())
    return sum(float(n) * {"y": 365, "mo": 30, "w": 7, "d": 1, "h": 1 / 24, "m": 1 / 1440, "s": 1 / 86400}["mo" if u.startswith("mo") else u[0]] for n, u in p) if p else None
def names_of(v): return [x.strip() for x in (v or "").split(";" if ";" in (v or "") else ",") if x.strip()]   # a name that holds a comma: put a semicolon after it
def m06(files, a, today):
    t = Table(files[0], DEALS, ["name", "amount", "stage"], a["map"], a["dates"]); cur = t.money("amount"); r = Result("M06", "Sales Velocity Engine", today, files)
    hard = dimband("Pipeline and Forecast Reliability") == "red"
    if hard: r.read("M01", "Pipeline and Forecast Reliability is red, so the first stage limit is 10 days, not 14, and the hygiene alert is tighter.")
    lim1, lim2 = (10 if hard else 14), 21
    disc, prop = ([norm(x) for x in names_of(a.get(k))] for k in ("early", "proposal"))
    known = {norm(d["stage"]) for d in t.rows}; saidwon, saidlost = ([norm(x) for x in names_of(a.get(k))] for k in ("won", "lost")); noage = [norm(x) for x in names_of(a.get("open"))]
    for x in disc + prop + saidwon + saidlost + noage:
        if x not in known: raise Err("no stage called '%s'. Stages in the file: %s" % (x, shown(t.head[t.map["stage"]], [d["stage"] for d in t.rows], 40)))
    def group(s):
        n = norm(s)
        if n in noage: return 0
        if n in disc: return 1
        if n in prop: return 2
        if re.search(r"\bclosed\b|^(no|not|did not|never)\b|\b(ended|archived|finished|complete[d]? job|job complete[d]?)\b", n): return 0   # may be over, so ask
        if re.search(r"\b(accepted|approved|expired|refused|withdrawn|won t)\b", n): return 0   # a decision was made, so ask which
        if re.search(r"\b(finali[sz]ed|executed|concluded|secured|awarded|countersigned)\b", n): return 0   # may mean won, so ask
        if re.search(r"proposals?\b|quote|negotiat|estimate|\bbids?\b|\bcontracts?( (sent|out|review|presented|pending|drafts?|drafted|issued|negotiations?|discussion|stage))?$|decision|commit|verbal|pricing (review|presented|sent|discuss\w*|approval|meeting)|price (given|sent)", n): return 2
        if re.search(r"discover|qualif|appoint|demo\b|meeting|needs|\bleads?\b|prospect|intro|presentation|inquiry|site visit|walkthrough|assessment|consultation|inspection", n): return 1
        return 0
    def status(d):
        for v in (d.get("status"), d["stage"]):
            n = re.sub(r"\bwon t\b", "will not", re.sub(r"\bdidn t\b", "did not", norm(v)))
            if not n: continue
            if n in saidlost: return "lost"
            if n in saidwon: return "won"
            if n in disc + prop + noage: return "open"
            if re.search(r"\b(not won|lost|closedlost|dead|abandoned|declined|disqualified|unqualified|not awarded|not a fit|not moving forward|(will not|did not) (buy|win|close|proceed|sign|go ahead)|cancell?ed|rejected|no ?show|no sale|ghosted)\b", n): return "lost"
            if re.search(r"\b(won|closedwon|sold|contract signed|signed (the )?contract|agreement signed|deposit (received|paid)|(work|purchase) order (received|approved))\b", n) or re.search(r"\bbooking confirmed|confirmed booking|(job|event|project) booked$", n) or n in ("booked", "signed", "accepted"): return "won"
        n = norm(d["stage"]); 
        return "closed" if n == "closed" else "open"
    opens, won, lost, odd, badamt, seen, dup = [], [], [], 0, 0, {}, 0; asw = set()
    for d in t.rows:
        d["_amt"] = num(d["amount"]); badamt += d["_amt"] is None; d["_st"] = status(d); d["_c"], d["_cl"] = t.date(d, "created"), t.date(d, "close")
        k = (norm(d["name"]), d["_amt"], norm(d["stage"]))
        if k in seen and k[0]: dup += 1
        seen[k] = 1
        {"open": opens, "won": won, "lost": lost}.get(d["_st"], []).append(d); asw |= {cell(d["stage"])} if d["_st"] == "won" and norm(d["stage"]) in ("booked", "signed", "accepted") and norm(d["stage"]) not in saidwon else set(); odd += d["_st"] == "closed"
    r.fact("stages", sorted({norm(d["stage"]) for d in t.rows}))
    if asw: r.say("Counted as won: %s. If that means something else in your company, say so." % ", ".join(sorted(asw)))
    breaks, clean, checked, stale = [], 0, 0, set(); aged = t.has("days") or t.has("entered")
    if opens and not (t.has("close") or t.has("next") or aged): raise Err("no close date (close), next step (next) or days in stage (days) column was recognised, so no published rule can be checked. Columns not used yet: %s. If one of them fits, add it with --map. Otherwise export at least one and run again." % ("; ".join(t.free) or "none"))
    if t.has("days") and any(re.search(r"\d\s*m\b", str(d["days"]), re.I) for d in t.rows) and not any(re.search(r"\d\s*(h|hr|hrs|hours?|s|sec|min)\b", str(d["days"]), re.I) for d in t.rows):
        t.notes.append("\"m\" in \"%s\" was read as months, because the column holds no hours." % t.head[t.map["days"]])
        for d in t.rows: d["days"] = re.sub(r"(\d)\s*m\b", r"\1 mo", d["days"], flags=re.I)
    if t.has("days"):
        sd = [(d, stagedays(d["days"])) for d in opens if not blank(d["days"])]
        if sd and sum(x is not None and x > 3650 for _, x in sd) * 2 > len(sd): raise Err("the numbers in \"%s\" are too large to be days. They may be milliseconds, seconds or minutes. Export the date on which each deal entered its present stage, or the number of days, and run again." % t.head[t.map["days"]])
        nr = [d for d, x in sd if x is None]
        if nr: r.limit("Time in stage could not be read for %d open deals (for example \"%s\" in row %d), so their age was not checked." % (len(nr), cell(nr[0]["days"]), nr[0]["_row"]))
    lack = [n for k, n in (("close", "close date"), ("next", "next step")) if not t.has(k)]
    if opens and lack: r.limit("No %s column was recognised. That rule was not checked and no deal was marked for it. Add it to the export, because the pipeline that is left may still be too high.%s" % (" and no ".join(lack), rest(t)))
    partly = []; nolim_ = nodays_ = 0
    for d in opens:
        why = []; checks = []
        if t.has("close"): checks.append(d["_cl"] is not None); why += [] if checks[-1] else ["no close date"]
        if t.has("next"): checks.append(not blank(d.get("next"))); why += [] if checks[-1] else ["no next step"]
        g = group(d["stage"]); days = stagedays(d.get("days")) if t.has("days") else ((today - e).days if (e := t.date(d, "entered")) else None)
        if g and days is not None:
            ok = days <= (lim1 if g == 1 else lim2); checks.append(ok)
            if not ok: why.append("%d days in %s, limit %d" % (days, d["stage"], lim1 if g == 1 else lim2)); stale.add(d["_row"])
        elif aged: partly.append((d["name"], "days in stage")); nolim_ += not g; nodays_ += bool(g)
        past = d["_cl"] is not None and d["_cl"] < today
        clean += sum(checks); checked += len(checks); d["_why"] = why; d["_past"] = past
        if why or past: breaks.append((d, why + (["close date already passed"] if past else [])))
    free_ = sorted({cell(d["stage"]) for d in opens if not group(d["stage"]) and not blank(d["stage"]) and norm(d["stage"]) not in noage}); isopen = {cell(d["stage"]) for d in opens if t.has("status") and norm(d.get("status")) == "open"}
    odd_ = [x for x in free_ if x not in isopen]; nolim = [x for x in free_ if x in isopen]
    if nolim and aged: t.notes.append("These stages have no age limit yet, so a deal can sit there unnoticed: %s. No age limit was applied. Say which of them are early stages, which are proposal stages, and which have no limit on purpose, and run it again." % ", ".join(nolim[:12]))
    if odd_: t.notes.append("These stages were counted as open deals, because their names do not say otherwise: %s. If one of them means won or lost, or is an early or a proposal stage, or is open with no limit on purpose, say so and run it again with the exact names." % ", ".join(odd_[:12]))
    raw = sum(d["_amt"] or 0 for d in opens); bad = [d for d in opens if d["_why"]]; good = raw - sum(d["_amt"] or 0 for d in bad)
    if not opens: r.head("No open deals in this file, so there is no pipeline to check.")
    elif not raw: r.head("The pipeline value is unknown: none of the %d open deals has a readable amount. Deals that break a rule: %d." % (len(opens), len(bad)))
    else:
        r.head("Your open pipeline says %s. Take out the deals that break a rule (%d) and %s is left (%s)." % (usd(raw, cur), len(bad), usd(good, cur), pct(good / raw * 100 if raw else 0)) if bad else "No open deal breaks a rule that could be checked. Open deals: %d. Pipeline: %s." % (len(opens), usd(raw, cur)))
        if not checked: r.head("No rule could be checked on these open deals, so nothing is said about them. Open deals: %d. Pipeline: %s." % (len(opens), usd(raw, cur)))
        hy = clean / checked * 100 if checked else 0; w = worse(hy, 90); amber = 5 if hard else 10
        if not checked: r.say("Hygiene is not scored: no close date, next step or age limit could be checked.")
        else: r.say("Hygiene score%s: %s clean, target 90%%. %s" % (" on the rules that could be checked, so not a full score, because no %s column was read" % " and no ".join(lack) if lack else "", pct(hy), "Low enough that sales leadership should be told." if w >= amber - 1e-9 else "Under the target, but not low enough for an alert." if hy < 90 - 1e-9 else "On target."))
        r.rule("Published: hygiene is clean fields over total fields on open deals. Target 90 percent (starting value)."); r.fact("hygiene", round(hy, 1)) if checked else None
        if checked: r.evidence("Pipeline Hygiene Enforcement", "Hygiene score %s across %d open deals.%s" % (pct(hy), len(opens), " No %s column was read, so this is not the full score." % " and no ".join(lack) if lack else ""))
        r.table("Deals to fix, largest first (breaking a published rule: %d%s)" % (len(bad), ", only a passed close date: %d" % (len(breaks) - len(bad)) if t.has("close") else ""), ["Row", "Deal", "Amount", "Stage", "Owner", "What is wrong"], [[d["_row"], d["name"], usd(d["_amt"], cur), d["stage"], d.get("owner", ""), "; ".join(w_)] for d, w_ in sorted(breaks, key=lambda x: -(x[0]["_amt"] or 0))])
        export("deals-that-break-a-rule.csv", ["row", "deal", "amount", "stage", "owner", "problem", "kind"], [[d["_row"], d["name"], d["_amt"], d["stage"], d.get("owner", ""), "; ".join(w_), "breaks a published rule" if d["_why"] else "our own check: close date passed"] for d, w_ in breaks])
        if breaks: r.say("Full list: %s/lists/deals-that-break-a-rule.csv. The last column says which deals break a published rule." % tdata())
        past = [d for d in opens if d["_past"]]; only = [d for d in past if not d["_why"]]; ov = sum(d["_amt"] or 0 for d in only)
        if only: r.head(r.d["headline"] + " %s %s a close date that already passed (%s%s), so %s passes every rule and check that could be made." % ("Of those," if not bad else "Of that,", "1 deal has" if len(only) == 1 else "%d deals have" % len(only), usd(ov, cur), ", and %d with no readable amount" % sum(d["_amt"] is None for d in only) if any(d["_amt"] is None for d in only) else "", usd(good - ov, cur)))
        gone_ = [n for n, k in (("close date", t.has("close")), ("next step", t.has("next")), ("days in stage", aged)) if not k]; noam = sum(d["_amt"] is None for d in opens)
        part = (["%s, because no such column was recognised" % " and ".join(gone_)] if gone_ else []) + (["the age of %d deals in stages with no limit" % nolim_] if nolim_ else []) + (["the age of %d deals with no days in stage" % nodays_] if nodays_ else []) + (["the value of %d deals with no readable amount" % noam] if noam else [])
        if part: r.head(r.d["headline"] + " Not checked: %s." % "; ".join(part))
        if past: r.say("Open deals whose close date already passed: %d, worth %s. This is our own check, not one of the four published rules." % (len(past), usd(sum(d["_amt"] or 0 for d in past), cur)))
    judge.judge(r, t, opens, won, a, today, cur)
    r.rule("Published: every open deal needs a close date and a next step. Early stage limit 14 days, or 10 while the Module 1 score for the pipeline forecast is red. Proposal stage limit 21 days. A lost deal needs a reason.")
    res = len(won) + len(lost); wr = len(won) / res if res else None
    if not t.has("closed") and t.has("close") and re.search(r"expect|estimat|forecast|project|target|anticipat|planned", norm(t.head[t.map["close"]])) and any(d["_c"] for d in won): r.say("The cycle runs to \"%s\", because the file has no date on which a deal was won. The real cycle can be longer. Export the won date too." % cell(t.head[t.map["close"]]))
    cyc = [(e - d["_c"]).days for d in won if d["_c"] and (e := (t.date(d, "closed") or d["_cl"])) and e >= d["_c"]]; cy = sum(cyc) / len(cyc) if cyc else None
    pv = None
    if not won and len(lost) >= 5: r.limit("No deal counts as won, beside %d lost ones. If one of the stages means won, say so with --won, because the pipeline would be smaller." % len(lost))
    if res < 10: r.limit("Only %d won or lost deals in the file. Win rate and velocity need at least 10, so they are left out." % res)
    elif not cyc or cy <= 0: r.say("Win rate %s: %d won of %d closed deals." % (pct(wr * 100), len(won), res)); r.fact("win_rate", round(wr * 100, 1)); r.limit("Cycle length needs create and close dates on won deals, so velocity is left out.%s" % (" The target per day had no effect for that reason." if a.get("target") else ""))
    else:
        pv = good * wr / cy; r.say("Win rate %s. Average cycle %d days, over %d won deal%s. Pipeline velocity %s a day on the pipeline that passes the published rules." % (pct(wr * 100), round(cy), len(cyc), "" if len(cyc) == 1 else "s", usd(pv, cur)))
        if len(cyc) < len(won): r.limit("%d won deals had no usable dates and are not in the cycle length." % (len(won) - len(cyc)))
        r.rule("Published: velocity = pipeline value x win rate / cycle length."); r.fact("pv2", round(pv, 2)); r.fact("win_rate", round(wr * 100, 1)); r.fact("cycle", round(cy, 1)); r.fact("clean_pipeline", good)
        old = before("M06", today, "pv2", open_points(t.notes)); tg = a.get("target"); base = tg if tg else (old["facts"]["pv2"] if old else None)
        if base:
            w = worse(pv, base); b = band3(w); r.say("Velocity is %s against %s of %s a day." % (b.upper(), "your target" if tg else "the run of " + old["date"], usd(base, cur))); r.fact("pv2_band", b)
            if b == "red": r.signal("PV2 signal", "red", "Velocity is %s worse than %s." % (pct(w), "target" if tg else "the last run"))
            if old and old["facts"].get("cycle") and not tg:
                drag = {"pipeline value": worse(good, old["facts"].get("clean_pipeline") or 0), "win rate": worse(round(wr * 100, 1), old["facts"]["win_rate"]), "cycle length": worse(round(cy, 1), old["facts"]["cycle"], False)}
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
    elif lost: r.limit("No lost-reason column was recognised, so the reasons for %d lost deals were not read.%s" % (len(lost), rest(t)))
    if not t.has("owner"): r.limit("No owner column was recognised.%s" % rest(t))
    if not aged: r.limit("No stage date or days-in-stage column, so stuck deals could not be checked. Add it to the export, because a stuck deal can pass every other rule.")
    un = sorted({d["stage"] for d in opens if not group(d["stage"])}); lim = ["%s %d days" % (cell(x), (10 if hard else 14) if group(x) == 1 else 21) for x in sorted({d["stage"] for d in opens}) if group(x)]
    if lim and aged: r.say("Age limit used for each stage: %s. They can be changed." % "; ".join(lim))
    late_ = [d for d in opens if d["_past"]]
    if opens and not bad and late_: x = max(late_, key=lambda d: d["_amt"] or 0); r.next("Set a new close date for \"%s\" (row %d, %s), or close it. Open deals whose close date has passed: %d." % (cell(x["name"]), x["_row"], usd(x["_amt"], cur), len(late_)), x.get("owner") or Sug("head of sales"), today + dt.timedelta(days=7), x["name"])
    if opens and not bad and not r.d["next"]: r.next("Add days in stage to the export and run it again." if not aged else "Keep the rule: no open deal without a close date and a next step.", Sug("sales operations"), today + dt.timedelta(days=7))
    un = [x for x in un if norm(x) in noage]
    if un and aged: r.limit("These stages were named as open with no age limit, so a deal can stay there for any time: %s." % ", ".join(cell(x) for x in un))
    if badamt: r.limit("Deals with no readable amount, counted as zero: %d. The real total is probably higher." % badamt)
    r.fact("clean_pipeline", good); r.fact("cur", cur); r.fact("deals", len(t.rows)); r.fact("late_only", round(sum(d["_amt"] or 0 for d in opens if d["_past"] and not d["_why"]), 2))
    r.track("deals", "deals", [(d["name"], {"won": "closed won", "lost": "closed lost", "closed": "closed"}.get(d["_st"], "")) for d in t.rows], [(d["name"], w, d.get("owner"), ["close date" if "close date" in w else "next step" if "next step" in w else "days in stage"]) for d, ws in breaks for w in ws], [n for n, k in (("close date", t.has("close")), ("next step", t.has("next")), ("days in stage", aged)) if k], (), partly)
    if odd: r.limit("%d deals are \"closed\" without won or lost, and were left out." % odd)
    if dup: r.limit("%d deals look entered twice (same name, amount and stage)." % dup)
    same = {}
    for d in opens:
        if norm(d["name"]): same.setdefault(norm(d["name"]), []).append(d)
    same = [v for v in same.values() if len(v) > 1]
    if same:
        am = [[d["_amt"] or 0 for d in v] for v in same]; lo, hi_ = sum(sum(v) - max(v) for v in am), sum(sum(v) - min(v) for v in am); r.fact("same_name", len(same))
        r.say("Open deals that share a name: %d %s in %d rows. If each name is only one deal, the pipeline is %s too high. Nothing was taken off, because one customer can have two real deals." % (len(same), "name" if len(same) == 1 else "names", sum(map(len, same)), usd(lo, cur) if lo == hi_ else "%s to %s" % (usd(lo, cur), usd(hi_, cur))))
        if raw: r.head(r.d["headline"] + " Look at %d %s that may be entered twice." % (len(same), "name" if len(same) == 1 else "names"))
        r.table("Same name more than once, so check for copies", ["Deal", "Rows", "Amounts", "Stages"], [[v[0]["name"], ", ".join(str(d["_row"]) for d in v), ", ".join(usd(d["_amt"], cur) for d in v), ", ".join(dict.fromkeys(d["stage"] for d in v))] for v in same], 20)
    if bad:
        top = max(bad, key=lambda d: d["_amt"] or 0); r.next("Fix or close the deals that break a rule (%d), starting with \"%s\" (row %d, %s)." % (len(bad), cell(top["name"]), top["_row"], usd(top["_amt"], cur)), top.get("owner") or Sug("head of sales"), today + dt.timedelta(days=7), top["name"])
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
    draft = blank_ = 0; oddw = []; partly = []; unplaced = []; pl = a.get("places"); byword = 0
    if pl is not None:
        ok = {norm(n): n for n, _, _ in AREAS}; pl = {norm(k): v for k, v in pl.items()}
        for k, v in pl.items():
            if v and norm(v) not in ok: raise Err("\"%s\" is not one of the 14 process areas: %s" % (v, "; ".join(ok.values())))
        lack = [d["name"] for d in t.rows if norm(d["name"]) not in pl]
        if lack: raise Err("the places file has no entry for: %s. Give every title an area, or null when none fits." % "; ".join(cell(x) for x in lack[:20]))
    for d in t.rows:
        wn = norm(d.get("written")); w = yes(wn); w = False if re.search(r"^(not|un|never|needs?|none|nobody|nothing)\b|\bunwritten\b|\bto be (written|done|documented)\b|\bnot (yet )?(written|documented|done|started)\b", wn) or wn in ("draft", "in progress", "planned", "to do", "missing", "outdated draft") else w
        if w is None and wn and not blank(wn) and not re.search(r"\b(written|published|approved|final(ized|ised)?|active|current|live|documented|in use|effective|released|signed off|up to date|reviewed|complete|valid|issued)\b", wn): oddw.append(d["written"])
        blank_ += bool(w is None and t.has("written") and blank(d.get("written")))
        if w is False: draft += 1; partly += [(d["name"], "review date"), (d["name"], "people who can do it")]; continue
        said = any(norm(d.get("area")) == norm(n) for n, _, _ in AREAS)
        if pl is not None and not said: ar = pl[norm(d["name"])]; ar = ok[norm(ar)] if ar else None
        else: ar = area(d); byword += not said
        d["_a"] = ar
        if ar: got.setdefault(ar, []).append(d)
        else: unplaced.append(d["name"])
        rv = t.date(d, "review") if t.has("review") else None
        if rv is None: undated += 1; partly.append((d["name"], "review date"))
        else:
            od = (today - rv).days - 90
            if od > 0: over.append((od, d))
        p = num(d.get("people"))
        if p is None: partly.append((d["name"], "people who can do it"))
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
    if byword: t.notes.append("Procedures were sorted into areas by the words in their titles only (%d), which is often wrong. Give every title its area and run it again." % byword)
    r.table("Where each procedure was placed", ["Row", "Procedure", "Process area"], [[d["_row"], d["name"], d.get("_a") or "none of the 14"] for d in t.rows if "_a" in d], 60)
    r.fact("coverage", round(cov, 1)); r.fact("missing_areas", missing); r.evidence("SOP Coverage", "%d of 14 core areas written." % len(got))
    r.table("Write these next, in this order", ["Order", "Process area", "Modules that wait on it"], [[i + 1, n, ", ".join("M%02d" % x for x in WAITS[n])] for i, n in enumerate(order)], 14)
    if t.has("review"):
        avg = sum(o for o, _ in over) / len(over) if over else 0; r.fact("avg_days_overdue", round(avg, 1)); r.fact("overdue", len(over)); r.evidence("Documentation Currency", "%d procedures past the 90-day review, %d days late on average." % (len(over), round(avg)))
        r.say("Past the 90-day review: %d of the %d procedures with a review date%s." % (len(over), len(t.rows) - draft - undated, ", %s days late on average" % ("%.1f" % avg).replace(".0", "") if over else ""))
        r.table("Most overdue for review", ["Row", "Procedure", "Owner", "Days late"], [[d["_row"], d["name"], d.get("owner", ""), o] for o, d in sorted(over, key=lambda x: -x[0])], 15)
        if undated: r.limit("%d procedures have no readable review date, so their age is unknown." % undated)
    else: r.limit("No review date column, so stale procedures could not be found.")
    if single: r.table("Only one person can do these", ["Row", "Procedure", "Owner"], [[d["_row"], d["name"], d.get("owner", "")] for d in single]); rows1 = len(single); single = list({(norm(d["name"]), norm(d.get("owner")), norm(d.get("area"))): d for d in single}.values()); r.fact("single_person", len(single)); r.say("Procedures that depend on one person: %d%s. A buyer asks about these, so Module 9 now lists them." % (len(single), " (in %d rows, because the same procedure is listed more than once)" % rows1 if rows1 > len(single) else ""))
    elif t.has("people"): r.fact("single_person", 0)
    else: r.limit("No column for how many people can do each process, so one-person risk is unknown.")
    nm = {}
    for d in t.rows: nm.setdefault(norm(d["name"]), []).append(d)
    dd = [[v[0]["name"], v[1]["name"], "%d and %d" % (v[0]["_row"], v[1]["_row"])] for v in nm.values() if len(v) > 1] + [[nm[x][0]["name"], nm[y][0]["name"], "%d and %d" % (nm[x][0]["_row"], nm[y][0]["_row"])] for x, y in alike(nm)]
    if dd: r.table("Possible duplicates to merge", ["Procedure", "Looks like", "Rows"], dd, 10)
    if nocode or not t.has("code"): r.say("Codes in the published form, such as SA-ONB-004, are missing or wrong on %d procedures." % (len(nocode) if t.has("code") else len(t.rows)))
    if noown: r.say("Procedures without an owner: %d." % noown)
    if oddw: r.say("Counted as written, although these status words were not understood: %s." % ", ".join(dict.fromkeys(cell(x) for x in oddw[:8])))
    if blank_: r.say("Counted as written, although their status is blank: %d. If a blank means not written, the coverage is lower." % blank_)
    if draft: r.say("Drafts and planned procedures were not counted: %d." % draft)
    if unplaced: r.limit("%d procedures did not fit any of the 14 areas and do not count toward coverage: %s." % (len(unplaced), "; ".join(cell(x) for x in unplaced[:6])))
    r.track("areas", "process areas", [(n, "") for n, _, _ in AREAS], [(n, "no written procedure", "", []) for n in missing])
    r.track("procedures", "procedures", [(d["name"], "") for d in t.rows], [(d["name"], "%d days past its review" % o, d.get("owner"), ["review date"]) for o, d in over] + [(d["name"], "only one person can do it", d.get("owner"), ["people who can do it"]) for d in single], [n for n, k in (("review date", t.has("review")), ("people who can do it", t.has("people"))) if k], (), partly)
    r.rule("Published: 14 core areas, 80 percent target within two quarters, review every 90 days, codes by department, category and number."); r.rule("Starting value: which modules wait on each area.")
    if order: r.next("Record a 10 to 15 minute interview on %s and turn it into a procedure." % order[0].lower(), Sug("SOP librarian"), today + dt.timedelta(days=14), order[0])
    elif over: x = max(over, key=lambda x: x[0]); r.next("Review \"%s\" (row %d), %d days late." % (x[1]["name"], x[1]["_row"], x[0]), x[1].get("owner") or Sug("SOP librarian"), today + dt.timedelta(days=7), x[1]["name"])
    return r, t

# ---------------------------------------------------------------- Module 3
KPIS = {"metric": ["metric", "kpi", "measurable", "measure", "name"], "owner": ["owner", "who", "accountable", "metric owner"], "seat": ["seat", "role", "position"], "type": ["type", "indicator", "leading or lagging", "leading lagging"], "target": ["target", "goal"], "better": ["better", "direction", "higher or lower is better", "good direction"], "kind": ["kind", "area", "group", "category"], "source": ["source", "system", "data source"], "amber": ["amber at", "amber cut", "amber point"], "red": ["red at", "red cut", "red point"], "unit": ["unit", "units"]}
SWAP = [(r"proposal|quote", "Proposals that advance to negotiation"), (r"content|post|blog|article|page", "Inquiries from content that sales accepts as qualified"), (r"check in|email|call|touch|outreach|message", "Reviews or conversations the customer took part in"), (r"ticket", "Tickets the customer confirms as resolved"), (r"procedure|sop|document", "Procedure steps verified by an auditor outside the team"), (r"report", "Variances explained and approved by a named reviewer")]
FIRST = "(?:%s)" % "|".join("James John Robert Michael William David Richard Joseph Thomas Charles Christopher Daniel Matthew Anthony Mark Donald Steven Paul Andrew Joshua Kenneth Kevin Brian George Timothy Ronald Edward Jason Jeffrey Ryan Jacob Gary Nicholas Eric Jonathan Stephen Larry Justin Scott Brandon Benjamin Samuel Gregory Alexander Frank Patrick Raymond Jack Dennis Jerry Tyler Aaron Jose Adam Nathan Henry Douglas Zachary Peter Kyle Ethan Walter Noah Jeremy Christian Keith Roger Terry Sean Austin Carl Arthur Lawrence Dylan Jesse Jordan Bryan Billy Bruce Gabriel Joe Logan Alan Juan Albert Willie Elijah Wayne Randy Mary Patricia Jennifer Linda Elizabeth Barbara Susan Jessica Sarah Karen Lisa Nancy Betty Sandra Margaret Ashley Kimberly Emily Donna Michelle Carol Amanda Melissa Deborah Stephanie Rebecca Sharon Laura Cynthia Dorothy Amy Kathleen Angela Shirley Emma Brenda Pamela Nicole Anna Samantha Katherine Christine Debra Rachel Carolyn Janet Maria Olivia Heather Helen Catherine Diane Julie Victoria Joyce Lauren Kelly Christina Ruth Joan Virginia Judith Evelyn Hannah Andrea Megan Cheryl Jacqueline Madison Teresa Abigail Sophia Martha Sara Gloria Janice Kathryn Ann Anne Isabella Judy Charlotte Julia Grace Amber Alice Jean Denise Frances Danielle Marilyn Natalie Beverly Diana Brittany Theresa Kayla Alexis Doris Lori Tiffany Bob Bill Mike Dave Dan Tom Tim Jim Steve Chris Matt Tony Nick Sam Ben Alex Greg Jeff Ken Ron Ed Kate Liz Sue Jen Beth Meg Carlos Luis Miguel Jorge Pedro Ana Rosa Carmen Elena Sofia Ali Ahmed Omar Fatima Mohammed Mohamed Wei Li Ming Priya Raj Amit Anil Sanjay Ravi Sunil Neha Yuki Hiroshi Kenji Hans Klaus Peter Jens Lars Sven Ingrid Heike Pierre Jean Marie Claude Luca Marco Giulia Ivan Olga Dmitri".split())
def m03(files, a, today):
    t = Table(files[0], KPIS, ["metric", "target"], a["map"], a["dates"]); r = Result("M03", "KPI Precision Grid", today, files); mapped = set(t.map.values())
    ppl = [d["metric"] for d in t.rows if re.match(r"^(%s) [A-Z][\w'.-]+( [A-Z][\w'.-]+)?$" % FIRST, d["metric"].strip()) and not re.search(r"(?i)\b(rate|sales|revenue|calls|cost|time|count|score|margin|hours|deals|orders|value|team|region|account|project)s?\b", d["metric"])]
    if ppl and len(ppl) * 2 < len(t.rows): r.limit("Named after a person, so not scored and not ranked: %d rows (%s). If one of them is the name of a number, give it a clearer name." % (len(ppl), ", ".join("row %d" % d["_row"] for d in t.rows if d["metric"] in ppl))); t.rows = [d for d in t.rows if d["metric"] not in ppl]
    elif ppl: raise Err("the names in \"%s\" seem to be people. This check never scores or ranks a person. Give it one row per number, such as calls or revenue, with the name of its owner in another column." % cell(t.head[t.map["metric"]]))
    rc = [i for i, h in enumerate(t.head) if i not in mapped and any(num(d["_raw"][i]) is not None for d in t.rows) and not re.search(r"note|comment|average|avg|total|trend|\b(ytd|year to date|mtd|qtd|variance|var|diff\w*|delta|change|gap|vs|versus|forecast|budget|plan|last year|ly|prior year|min|max|sum|status|rank|weight|baseline)\b|^(year|yr|week|wk|month|period|date|day|ids?|no|nr|number|code|row|line|priority|order|sort)$", norm(h))]
    if re.match(r"^(full )?(name of )?(the )?(employees?|staff( members?)?|persons?|people|team members?|sales ?persons?|(sales |account )?(reps?|representatives?|executives?)|colleagues?|workers?|associates?|(first|last|full) name)( full)?( names?)?$", norm(t.head[t.map["metric"]])): raise Err("the column \"%s\" seems to hold people. This check never scores or ranks a person. Give it one row per number, such as calls or revenue, with the name of its owner in another column." % cell(t.head[t.map["metric"]]))
    if not rc: rc = [i for i, h in enumerate(t.head) if i not in mapped and any(num(d["_raw"][i]) is not None for d in t.rows) and re.search(r"\b(total|average|avg)\b", norm(h)) and re.search(r"\d|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", norm(h)) and not re.search(r"\b(ytd|grand|overall)\b", norm(h))]   # "Jan total", "Feb total": then these are the readings
    if not rc: raise Err("no columns with readings found. Put each week or month in its own column, oldest first.")
    t.free = [h for i, h in enumerate(t.head) if h and i not in mapped and i not in rc]   # the readings are read, so they are not "unused"
    od = in_time([t.head[i] for i in rc])
    if a.get("newest") and od is not None and len(rc) > 1: t.notes.append("The headings themselves say which reading is the newest, so that order was used.")
    elif a.get("newest"): rc = rc if a["newest"] == "right" else rc[::-1]; od = sorted(range(len(rc))); t.notes.append("Newest reading, as you said: \"%s\"." % cell(t.head[rc[-1]]))
    if od and od != sorted(od): rc = [rc[i] for i in od]; t.notes.append("Reading columns were put in time order, from \"%s\" to \"%s\"." % (t.head[rc[0]], t.head[rc[-1]]))
    elif od is None: t.notes.append("The headings do not say which reading is the newest. \"%s\" was taken. Say whether the newest one stands on the left or on the right (--newest left or --newest right)." % cell(t.head[rc[-1]]))
    bad_sys = [norm(x) for x in fact("M04", "untrusted_systems", [])]; out = []; skipped = []; zero = []; unit = []; nodir = 0
    for d in t.rows:
        v = [num(d["_raw"][i]) for i in rc]; at_ = max((i for i, x in enumerate(v) if x is not None), default=None); d["_old"] = None if at_ in (None, len(rc) - 1) else t.head[rc[at_]]; d["_txt"] = (d["_raw"][rc[at_]] if at_ is not None else "") + " " + d["target"]; v = [x for x in v if x is not None]; tg = num(d["target"]); b = norm(d.get("better")); hi = None
        if re.search(r"low|down|less|decrease|smaller", b): hi = False
        elif re.search(r"high|up|more|increase|greater", b): hi = True
        elif re.match(r"^\s*(<|≤|under|max|below)", d["target"], re.I): hi = False
        elif re.match(r"^\s*(>|≥|over|min|above)", d["target"], re.I): hi = True
        if tg is None: tg = num(re.sub(r"^[^\d(\-$€£.]+", "", d["target"]))
        if hi is None:
            hi = bool(re.search(r"\bon time\b|uptime|real time|savings?\b|backlog (value|orders|sold)|\bdays (without|since|of cash)|\b(defect|error|incident|accident|complaint) free\b|\b(inventory|stock|asset) turn", norm(d["metric"]))) or not re.search(r"\b(churn\w*|attrition|costs?|days|time|downtime|overtime|errors?|defects?|defective|complaints?|overdue|stock ?outs?|turnover|late|lateness|debts?|scrap\w*|rework\w*|expenses?|incidents?|backlogs?|returns)\b", norm(d["metric"])); nodir += 1; d["_guess"] = True
        if tg is None or not v: skipped.append(d["metric"]); continue
        raw_ = [d["_raw"][i] for i in rc if num(d["_raw"][i]) is not None]; pv, pt = sum("%" in str(y) for y in raw_), "%" in d["target"]
        if pt and not pv and abs(tg) > 2 and all(abs(y) <= 1.5 for y in v): v = [y * 100 for y in v]; unit.append(d["metric"])
        elif pv == len(raw_) and not pt and 0 < abs(tg) <= 1 and max(abs(y) for y in v) > 2: tg *= 100; d["_txt"] += "%"; unit.append(d["metric"])
        x = v[-1]; w = worse(x, tg, hi); col = band3(w); am, rd = num(d.get("amber")), num(d.get("red"))
        if w is None:
            if (am is None or rd is None) and ((x > 0) if not hi else (x < 0)): am = rd = 0; zero.append(d["metric"])
            elif am is None or rd is None: am = rd = 1e-12 if not hi else -1e-12; zero.append(d["metric"]) if False else None   # the target of zero is met
            q = (lambda y, c: y <= c) if hi else (lambda y, c: y >= c); q = (lambda y, c: True) if d["metric"] in zero else q; col = "red" if q(x, rd) else "amber" if q(x, am) else "green"
        mv = [(q - p) if not hi else (p - q) for p, q in zip(v[-4:], v[-3:])]; dec = len(v) >= 4 and all(m > 0 for m in mv)
        prev = band3(worse(v[-2], tg, hi)) if len(v) > 1 else None; why = ("%s worse than target" % pct(w) if w is not None and w > 0 else "at or better than target") if w is not None else "missed a target of zero" if d["metric"] in zero else "past its cut point" if col != "green" else "inside its cut points"
        if dec: why += ", three bad moves in a row"; col = "red"
        if d["_old"]: why += ", from \"%s\", because the newest reading is missing" % cell(d["_old"])
        out.append(dict(d=d, v=v, x=x, tg=tg, w=w or 0, col=col, why=why, prev=prev, hi=hi, dec=dec))
    if not out: raise Err("no metric has both a readable target and a reading")
    bad = sorted((o for o in out if o["col"] != "green"), key=lambda o: (o["col"] != "red", o["d"]["metric"] not in zero, -o["w"])); red = [o for o in bad if o["col"] == "red"]; early = [o for o in red if o["dec"] and o["w"] < 5]
    r.head("Red: %d of %d numbers. Amber: %d.%s" % (len(red), len(out), len(bad) - len(red), " Fine against target, yet three bad moves in a row: %d. A plain scorecard would show those as green." % len(early) if early else ""))
    r.fact("red", [o["d"]["metric"] for o in red]); r.fact("amber", [o["d"]["metric"] for o in bad if o["col"] == "amber"]); r.fact("huddle", [[o["col"], o["d"]["metric"], o["d"].get("owner") or "no owner", o["x"], o["tg"], o["why"], fig(o["x"], o["d"]["_txt"]), fig(o["tg"], o["d"]["_txt"])] for o in bad])
    if unit: r.say("The target is a percentage and the readings are shares of 1, or the other way round, so both were read as percentages: %s." % ", ".join(cell(x) for x in unit[:8]))
    miss_ = [o for o in out if o["d"]["_old"]]
    if miss_: r.say("No reading in the newest column (\"%s\") for: %s. The last one on file was used, so it may be out of date." % (cell(t.head[rc[-1]]), "; ".join("%s, last from \"%s\"" % (cell(o["d"]["metric"]), cell(o["d"]["_old"])) for o in miss_[:10])))
    r.table("Talk about these on Monday", ["Row", "Colour", "Metric", "Owner", "Now", "Target", "Why"], [[o["d"]["_row"], o["col"].upper(), o["d"]["metric"], o["d"].get("owner") or "NO OWNER", fig(o["x"], o["d"]["_txt"]), fig(o["tg"], o["d"]["_txt"]), o["why"]] for o in bad])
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
    t._more = "readings = %s, newest \"%s\"" % (", ".join("\"%s\"" % cell(t.head[i]) for i in rc[:14]) + (" and %d more" % (len(rc) - 14) if len(rc) > 14 else ""), cell(t.head[rc[-1]]))
    if not t.has("better"):
        dir_ = [h for i, h in enumerate(t.head) if h and i not in mapped and i not in rc and len([1 for d in t.rows if d["_raw"][i].strip()]) > 1 and all(re.search(r"^(higher|lower|up|down|high|low|more|less|increase|decrease|max|min)( is better)?$", norm(d["_raw"][i])) for d in t.rows if d["_raw"][i].strip())]
        if dir_ and norm(dir_[0]) not in IGN(): t.notes.append("Columns left unread: %s. If one of them holds whether higher or lower is better (field better), the numbers will change, so say which one and run it again." % dir_[0])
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
    if t.has("seat") or t.has("owner"): r.table("Seats and owners to look at", ["Seat" if key == "seat" else "Owner", "Numbers", "Problem"], prob); r.evidence("Metric Ownership", "%d of %d %ss follow the three-per-seat rule." % (len([s for s in seats if s]) - len([p for p in prob if p[0] != "(nobody)"]), len([s for s in seats if s]), key))
    else: r.limit("No owner column was recognised, so nobody can be held to these numbers.%s" % rest(t))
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
    if div: r.table("The early number improved and the result did not", ["Seat", "Leading", "Change", "Lagging", "Change"], div); r.say("An early number that improves while its result does not is a reason to review the pair, not proof. Price, season or a time lag can also explain it.")
    if bad_sys and t.has("source"):
        hit = [d for d in t.rows if same_system(d["source"], bad_sys)]
        if hit: r.table("Do not trust these yet", ["Row", "Metric", "Source"], [[d["_row"], d["metric"], d["source"]] for d in hit]); r.read("M04", "Sources that failed the Module 4 data check: %s." % ", ".join(sorted({d["source"] for d in hit}))); r.fact("untrusted_metrics", [d["metric"] for d in hit]); r.evidence("Baseline Snapshot Integrity", "%d tracked numbers come from a source that failed its data check." % len(hit))
    if bad_sys and not t.has("source"): r.limit("The customer lists from %s failed their check. This file names no source for its numbers, so the ones that come from there could not be marked." % " and ".join(cell(x) for x in fact("M04", "untrusted_systems", [])))
    if nodir: (lambda g_: r.say("Judged from the name whether higher or lower is better, for %d numbers: %s. Add a \"Better\" column to be sure, or say which column holds it." % (len(g_), "; ".join("%s, %s" % (cell(o["d"]["metric"]), "higher" if o["hi"] else "lower") for o in g_[:12]) + (" and %d more" % (len(g_) - 12) if len(g_) > 12 else ""))) if g_ else None)([o for o in out if o["d"].get("_guess")])
    r.limit("Readings show that a number moved, not why. The owner of the number has to say why.")
    r.fact("targets", {norm(o["d"]["metric"]): o["tg"] for o in out})
    if t.has("seat") or t.has("owner"): r.rule("Published: three numbers per seat, with one leading and one lagging.")
    if zero: r.rule("Our own rule: any miss against a target of zero is red, unless the file has amber and red cut points.")
    if skipped: r.limit("Not scored: %s." % "; ".join(cell(x) for x in skipped[:8]))
    if any(len(o["v"]) < 4 for o in out): r.limit("%s fewer than four readings, so three bad moves in a row cannot be seen for %s yet." % (("All %d numbers have" % len(out) if len(out) > 1 else "The number has", "any of them" if len(out) > 1 else "it") if all(len(o["v"]) < 4 for o in out) else ("%d of %d numbers have" % (sum(len(o["v"]) < 4 for o in out), len(out)), "those")))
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
        r.rule("Published: five facts per tool: owner, API access, data objects, refresh, monthly cost."); r.next("Name an owner for each tool without one, then fill the missing facts." if no else "Fill the missing facts, starting with the tools that hold customer data.", Sug("Integration Steward"), today + dt.timedelta(days=14)); r.d["heads"] = {"software list": r.d["headline"]}
        old = load("M04"); keep(r, [k for k in (old or {"facts": {}})["facts"] if k not in r.d["facts"]], ["customers"], (), "customer lists"); return r, t
    A = _customers(files[0], a); na = a.get("names") or [os.path.splitext(os.path.basename(f))[0] for f in files]; ga, ua = _dups(A); bad = []; tabs = [(na[0], A, ga, ua)]
    if len(files) > 1: B = _customers(files[1], a); gb, ub = _dups(B); tabs.append((na[1], B, gb, ub)); seen_ = {norm(h) for h in A.head + B.head}; lost_ = [v for v in (a.get("map") or {}).values() if all(norm(x) not in seen_ for x in str(v).split("|"))]; noig = [x for x in IGNORE_() if norm(x) not in seen_]
    if len(files) > 1 and noig: r.limit("No column is called %s in either file, so there was nothing to ignore there." % " or ".join("\"%s\"" % x for x in noig))
    if len(files) > 1 and lost_: raise Err("no column is called %s in either file. Nothing was read. Columns: %s. Correct the name and run it again." % (" or ".join("\"%s\"" % x for x in lost_), "; ".join(dict.fromkeys(h for h in A.head + B.head if h))))
    rows = []; tot = 0; gap_ = 0; whybad = "copies"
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
        gap = abs(len(A.rows) - len(B.rows)) / max(len(A.rows), len(B.rows)) * 100; r.fact("parity_gap_pct", round(gap, 1)); gap_ = gap
        if not onlya and not onlyb and not tot: r.head("No duplicates found, and both lists hold the same %d customers." % len(ka))
        else:
            def separate(only, t_, g_):   # copies of one customer count once, and a copy of a customer that both lists hold is not missing
                miss_ = {d["_n"] for d in only}; in_ = [v for v in g_ if any(d["_n"] in miss_ for d in v)]; names_ = {d["_n"] for v in in_ for d in v}
                return len(miss_ - names_) + sum(all(d["_n"] in miss_ or not d["_n"] for d in v) for v in in_)
            sa_, sb_ = separate(onlya, A, ga), separate(onlyb, B, gb); lab_ = lambda n, s, w: "%d%s" % (n, w) if n == s else "%d names, %d separate customer%s" % (n, s, "" if s == 1 else "s")
            r.head("In %s and not in %s: %s. In %s and not in %s: %s. Likely copies: %d." % (na[0], na[1], lab_(len(onlya), sa_, " customers"), na[1], na[0], lab_(len(onlyb), sb_, ""), tot))
            if (len(onlya), len(onlyb)) != (sa_, sb_): r.say("Some of the names that are missing look like copies of each other or of a customer that both lists hold, so the lists of missing names are longer than the number of missing customers.")
        r.say("Record counts differ by %s. The published limit is 1%%, so the check %s." % (pct(gap), "FAILS" if gap > 1 else "passes"))
        if gap <= 1 and (onlya or onlyb): r.say("The counts are no more than 1 percent apart and hide a real mismatch. Matching the records one by one found it.")
        r.table("In %s, not in %s" % tuple(na[:2]), ["Row", "Customer", "Has an email"], [[d["_row"], d["name"] if "@" not in d["name"] else "(an email address)", "yes" if d["_e"] else "no"] for d in onlya], 15); r.table("In %s, not in %s" % (na[1], na[0]), ["Row", "Customer", "Has an email"], [[d["_row"], d["name"] if "@" not in d["name"] else "(an email address)", "yes" if d["_e"] else "no"] for d in onlyb], 15)
        export("customers-missing-from-one-system.csv", ["found in", "missing from", "row", "customer", "has an email"], [[na[0], na[1], d["_row"], d["name"] if "@" not in d["name"] else "(an email address)", "yes" if d["_e"] else "no"] for d in onlya] + [[na[1], na[0], d["_row"], d["name"] if "@" not in d["name"] else "(an email address)", "yes" if d["_e"] else "no"] for d in onlyb])
        r.table("Probably the same customer, spelled differently", ["One spelling", "Other spelling"], near, 15)
        if gap > 1: bad = list(dict.fromkeys(bad + na[:2])); whybad = "gap"
        met = len(ka) - len(onlya) if len(ka) <= len(kb) else len(kb) - len(onlyb)
        if min(len(ka), len(kb)) >= 4 and met * 2 < min(len(ka), len(kb)): bad = list(dict.fromkeys(bad + na[:2])); whybad = "gap"; r.say("Fewer than half of the customers in the shorter list are also in the other one, so these may not be two lists of the same customers. Neither counts as trusted until somebody can say why.")
        r.limit("Some customers belong in only one system, such as leads that never bought. A person must judge the missing lists.")
    else: r.head("Likely copies: %d among %d customer records in %s." % (tot, len(A.rows), na[0])); r.limit("Give a second export, such as accounting, to find customers that are missing from one system.")
    ck = {norm(n): [n, n in bad, today.isoformat(), whybad if n in bad else ""] for n in na[:len(files)]}; old = load("M04"); was = (old or {"facts": {}})["facts"]; was = was.get("checked_systems") or {norm(n): [n, True, old["date"]] for n in was.get("untrusted_systems", [])} if old else {}
    if len(files) == 1:   # one list cannot explain a gap between two
        me = ck[norm(na[0])]; w0 = was.get(norm(na[0]))
        if w0 and w0[1] and len(w0) > 3 and w0[3] == "gap" and not me[1]: me[1] = True; me[3] = "gap"; bad = bad + [na[0]]; r.say("%s has no copies now. It still does not count as trusted, because it did not match another list on %s and one list alone cannot settle that. Load both lists together." % (na[0], w0[2]))
    stay = {k: v for k, v in was.items() if k not in ck and not any(sysname(v[0]) and sysname(x[0]) and (sysname(v[0]) <= sysname(x[0]) or sysname(x[0]) <= sysname(v[0])) for x in ck.values())}; ck.update(stay); held = [v for v in stay.values() if v[1]]; r.fact("checked_systems", ck)
    if held: r.say("Not in these files, so it still counts as not trusted: %s. If one of them is in here under a new file name, give both files their system names and run it again." % "; ".join("%s, checked %s" % (v[0], v[2]) for v in held))
    new_bad = bad; bad = bad + [v[0] for v in held]
    r.fact("untrusted_systems", bad); r.evidence("Data Quality Monitor Performance", "; ".join("%s %s duplicates" % (n, pct((len(t.rows) - u) / len(t.rows) * 100)) for n, t, g, u in tabs) + ".")
    if new_bad and gap_ > 1: r.say("The two lists differ in size by more than 1 percent, so neither counts as trusted until that is settled." + (" The copies explain the whole gap: without them, both lists hold the same customers. Remove the copies and run it again." if tot and not onlya and not onlyb else ""))
    if bad: r.say("Until this is fixed, do not trust reports or AI that read from %s. Modules 3 and 7 mark what comes from there, if the file you give them names its source." % " or ".join(bad))
    for nm, t, _, _ in tabs:
        if t.has("updated"):
            ages = [(today - x).days for d in t.rows if (x := t.date(d, "updated"))]
            if ages: r.say("%s: %s of dated records have not changed in a year." % (nm, pct(sum(x > 365 for x in ages) / len(ages) * 100)))
    r.rule("Published: match on email and company name, and flag a count gap above 1 percent."); r.rule("Our own rule: when fewer than half of the customers in the shorter list are in the other one, neither list counts as trusted.") if len(files) > 1 else None; r.rule("Starting value: a system with more than 1 percent likely copies counts as untrusted."); r.rule("Our own rule: when the record counts of two systems differ by more than 1 percent, both count as untrusted until the gap is explained.")
    if tot: r.limit("Two firms with one name can be separate legal companies. Look at each pair before you merge it.")
    if tot or new_bad or len(files) > 1 and (onlya or onlyb): r.next("Check each likely duplicate, merge the real ones, then load both exports again." if tot else "Find out why some customers are in one list only, add the ones that belong in both, then load both exports again.", Sug("Integration Steward"), today + dt.timedelta(days=14))
    if len(files) > 1: r.d["columns2"] = B.used()
    if len(files) > 1: A.notes += ["%s: %s" % (na[1], n) for n in B.notes]
    r.d["heads"] = {"customer lists": r.d["headline"]}; keep(r, ["tools", "monthly_cost", "inventory_complete_pct"], ["tools"], (), "software list")
    return r, A

# ---------------------------------------------------------------- Module 5
CL = {"name": ["client", "customer", "account", "client name", "customer name", "company", "name"], "rev": ["revenue", "annual revenue", "trailing 12 month revenue", "ttm revenue", "revenue last 12 months", "sales", "contract value", "arr", "mrr", "monthly revenue", "monthly recurring revenue", "billed", "invoiced"], "u1": ["usage before", "usage prior", "previous usage", "usage last quarter", "orders before", "prior usage"], "u2": ["usage now", "current usage", "usage", "usage this quarter", "orders now", "orders"], "u0": ["usage two periods ago", "usage earlier"], "out": ["outcome", "results", "outcome score", "goal progress"], "nps": ["nps"], "sat": ["satisfaction", "csat", "relationship"], "late": ["days late", "days overdue", "invoice days late", "days past due", "invoice age"], "status": ["status", "active", "client status"], "start": ["start date", "start", "kickoff", "signed", "customer since"], "first": ["first value", "first value date", "go live", "first result date", "live date"], "renew": ["renewal", "renewal date", "contract end"], "owner": ["owner", "account owner", "account manager", "csm"]}
def m05(files, a, today):
    t = Table(files[0], CL, ["name", "rev"], a["map"], a["dates"]); cur = t.money("rev"); r = Result("M05", "Client Success Loop", today, files); W = {"usage": 30, "outcome": 30, "relationship": 20, "financial": 20}
    g = aeri()
    if g: r.say({"red": "The AI gate is locked. These flags only advise, and a person decides on every call.", "amber": "The AI gate is supervised. A person confirms each flag before anyone acts on it.", "green": "The AI gate is open. A red flag may start the call by itself."}[g]); r.read("M01", "AI gate is %s." % {"red": "locked", "amber": "supervised", "green": "fully open"}[g])
    oddst = sorted({cell(d["status"]) for d in t.rows if t.has("status") and not blank(d.get("status")) and yes(d["status"]) is None and colour(d["status"]) is None and not re.search(r"\b(active|current|live|customer|client|ongoing|renew\w*|risk|onboarding|new|paying|good|healthy|open|retained|trial|paused|contract\w*|signed|vip|key|churn\w*|lost|inactive|cancel\w*|former\w*|ended|terminated|no longer|past|previous|ex|lapsed|left|gone)\b", norm(d["status"]))})
    if oddst: r.say("Counted as present clients, although these status words were not understood: %s." % ", ".join(oddst[:8]))
    m = {}; nv = [x for x in (num(d.get("nps")) for d in t.rows) if x is not None]; t._nps10 = bool(nv) and min(nv) >= 0 and max(nv) <= 10 and a.get("nps") != "score"
    if t._nps10: t.notes.append("All NPS values are between 0 and 10, so they were read as single survey answers, not as scores from -100 to 100." + ("" if a.get("nps") else " Say which one is right (--nps answer or --nps score)."))
    sv = sorted(x for x in (num(d.get("sat")) for d in t.rows) if x is not None); t._satmax = sv[int((len(sv) - 1) * .9)] if sv else 0
    t._satneg = bool(sv) and -100 <= sv[0] < 0 and sv[-1] <= 100 and (sv[0] < -5 or sum(x < 0 for x in sv) > 1)
    if sv and sv[0] < 0 and not t._satneg: r.say("\"%s\" holds a value below 0. It was counted as the lowest score. If the column runs from -100 to 100, run it again with --map nps=\"%s\"." % ((cell(t.head[t.map["sat"]]),) * 2))
    if t._satneg: r.say("\"%s\" holds values below 0, so it was read as an NPS from -100 to 100." % cell(t.head[t.map["sat"]]))
    if sv and not t._satneg and sv[-1] > t._satmax and (t._satmax <= 5 < sv[-1] or t._satmax <= 10 < sv[-1]): t.notes.append("Satisfaction was read on a scale of %d. The highest value, %g, does not fit that scale, so check it." % (5 if t._satmax <= 5 else 10, sv[-1]))
    ov = [num(d.get("out")) for d in t.rows if colour(d.get("out")) is None and num(d.get("out")) is not None and "%" not in str(d.get("out"))]; t._out = 100 if ov and 0 < max(ov) <= 1 else 20 if ov and 1 < max(ov) <= 5 else 10 if ov and 5 < max(ov) <= 10 else 1
    if len(ov) > 2 and max(ov) > 10 and sorted(ov)[len(ov) // 2] <= 5 and min(ov) >= 1: r.say("Check the outcome column: most values are from 1 to 5, and some are over 10. All were read as points out of 100. If the small ones are on another scale, health looks worse here than it is.")
    if t._out > 1: t.notes.append("All outcome values are %d or less, so they were read on a scale of %d, not as points out of 100." % ((100 // t._out,) * 2))
    for d in t.rows: d["_r"] = num(d["rev"]); d["_gone"] = bool(re.search(r"\b(churn(ed)?|lost|inactive|cancel\w*|former|formerly|ex client|ended|terminated|no longer|not active|lapsed|gone)\b|^(past|previous|ex)\b|^no$|^false$", norm(d.get("status"))) and not re.search(r"\b(risk|likely|may|might|could|about to|not (lost|churned|cancel\w*|ended|terminated))\b", norm(d.get("status")))); m.setdefault(company(d["name"]) or norm(d["name"]), []).append(d)
    tot = sum(d["_r"] or 0 for d in t.rows)
    if tot <= 0: raise Err("total revenue is zero or unreadable, so shares cannot be worked out")
    # a client with several rows is one client. Its active rows are judged together, and a former client is left out of the shares
    m = {k: sorted(v, key=lambda x: (x["_gone"], -(x["_r"] or 0))) if len(v) > 1 else v for k, v in m.items()}; money = lambda v: sum(x["_r"] or 0 for x in v if x["_gone"] == v[0]["_gone"])
    live = [v for v in m.values() if not v[0]["_gone"]] or list(m.values()); act_ = sum(money(v) for v in live); base = act_ if act_ > 0 else tot; many = [v for v in m.values() if len(v) > 1]
    share = sorted(((money(v), v[0]) for v in live), key=lambda x: -x[0]); sh = {id(v[0]): 0 for v in m.values()}
    for s, d in share: sh[id(d)] = s / base * 100
    ow = fact("OWED", "clients", {}) if fresh("OWED", today, 45) else {}; fed = 0; dated = {} if ow else fact("OWED", "clients", {}) or {}
    out = []; thin = 0
    for v in m.values():
        d = v[0]
        if d["_gone"]: continue
        rows_ = [x for x in v if not x["_gone"]]
        if len(rows_) > 1:   # usage added up, and the worst of every other sign
            d = dict(d); d["_row"] = rows_[0]["_row"]; sh[id(d)] = sh[id(v[0])]; bad_ = lambda k, f, lo: next((x[k] for _, x in sorted(((f(x.get(k)), x) for x in rows_ if x.get(k) is not None and f(x.get(k)) is not None), key=lambda q: q[0] if lo else -q[0])), d.get(k))
            both = [x for x in rows_ if num(x.get("u1")) is not None and num(x.get("u2")) is not None]
            if both: d["u1"], d["u2"] = str(sum(num(x["u1"]) for x in both)), str(sum(num(x["u2"]) for x in both))
            if t.has("out"): d["out"] = bad_("out", lambda y: {"red": 0, "amber": 1, "green": 2}.get(colour(y), num(y)), True)
            if t.has("nps"): d["nps"] = bad_("nps", num, True)
            if t.has("sat"): d["sat"] = bad_("sat", lambda y: {"red": 0, "amber": 1, "green": 2}.get(colour(y), num(y)), True)
            if t.has("late"): d["late"] = bad_("late", num, False)
        p = {}; u1, u2 = num(d.get("u1")), num(d.get("u2")); ch = None
        if u1 not in (None, 0) and u2 is not None: ch = (u2 - u1) / abs(u1) * 100; p["usage"] = 90 if ch >= 5 else 70 if ch > -5 else 40 if ch > -20 else 15
        o = colour(d.get("out")); on = num(d.get("out"))
        if o: p["outcome"] = {"green": 85, "amber": 55, "red": 20}[o]
        elif on is not None and 0 <= on * (1 if "%" in str(d.get("out")) else t._out) <= 100: p["outcome"] = on * (1 if "%" in str(d.get("out")) else t._out)
        n = num(d.get("nps")); s_ = num(d.get("sat")); sc = colour(d.get("sat"))
        if n is not None and -100 <= n <= 100 and t.has("nps"): p["relationship"] = n * 10 if t._nps10 else (n + 100) / 2
        elif sc: p["relationship"] = {"green": 85, "amber": 55, "red": 20}[sc]
        elif s_ is not None: p["relationship"] = (s_ + 100) / 2 if t._satneg else min(100, s_ * 20) if t._satmax <= 5 else s_ * 10 if t._satmax <= 10 else min(100, s_)
        l = num(d.get("late")); ob = ow.get(company(d["name"]) or norm(d["name"]))
        if l is None and ob: l = ob[4]; fed += 1
        d["_slow"] = bool(ob and ob[5]); own_ = num(d.get("late")); d["_ownlate"] = own_ if own_ is not None and own_ > 30 and not d["_slow"] else None
        if l is not None: p["financial"] = 90 if l <= 0 else 65 if l <= 15 else 45 if l <= 30 else 20 if l <= 60 else 5
        p = {k: max(0, min(100, x)) for k, x in p.items() if x is not None}
        if len(p) < 2: thin += 1; out.append((None, None, d, p, ch, money(v))); continue
        z = sum(p[k] * W[k] for k in p) / sum(W[k] for k in p); out.append((z, "red" if z < 40 else "amber" if z <= 70 else "green", d, p, ch, money(v)))
    sc = [o for o in out if o[0] is not None]; red = sum(o[5] for o in sc if o[1] == "red"); am = sum(o[5] for o in sc if o[1] == "amber"); top = share[0]; t1 = top[0] / base * 100; t2 = sum(s for s, _ in share[:2]) / base * 100; lost_ = [v for v in m.values() if v[0]["_gone"]] if len(live) < len(m) else []
    r.head("%s of revenue sits with clients in the red, and %s with clients in amber." % (usd(red, cur), usd(am, cur)) if sc else "Your largest client is %s of revenue. There is not enough else in the file to score client health." % pct(t1))
    reasons = lambda p, ch: "; ".join(x for x in [("usage %s%s" % ("+" if ch >= 0 else "", pct(ch)) if ch is not None and p.get("usage", 100) <= 40 else ""), "weak results" if p.get("outcome", 100) < 40 else "", "unhappy" if p.get("relationship", 100) < 50 else "", "paying late" if p.get("financial", 100) <= 45 else ""] if x) or "no part is bad alone. Lowest: " + " and ".join("%s %d of 100" % (k, round(p[k])) for k in sorted(p, key=p.get)[:2])
    r.table("Clients to call first", ["Row", "Client", "Revenue", "Health", "Why", "Owner"], [[o[2]["_row"], o[2]["name"], usd(o[5], cur), "%s %d" % (o[1].upper(), round(o[0])), reasons(o[3], o[4]), o[2].get("owner", "")] for o in sorted(sc, key=lambda o: ({"red": 0, "amber": 1, "green": 2}[o[1]], -o[5])) if o[1] != "green"], 15)
    r.limit("The shares count only the clients and the period in this file. If clients or months are missing, they are too high. The published line of 15 percent is meant for 12 months.")
    r.say("Largest client: %s at %s of revenue.%s" % (cell(top[1]["name"]), pct(t1), " The top two are %s." % pct(t2) if len(share) > 1 else " It is the only client in the file." if len(m) == 1 else "")); r.fact("top_client", top[1]["name"]); r.fact("top_share", round(t1, 1)); r.fact("top2_share", round(t2, 1)); r.fact("revenue_at_risk", round(red + am, 2)); r.fact("revenue", tot); r.fact("revenue_present", round(act_, 2))
    if lost_: al_ = sorted((sum(x["_r"] or 0 for x in v) for v in m.values()), reverse=True); r.say("Former clients are left out of these shares: %d with %s of revenue in the file. Counted with them, the largest client is %s and the top two are %s." % (len(lost_), usd(sum(money(v) for v in lost_), cur), pct(al_[0] / tot * 100), pct(sum(al_[:2]) / tot * 100)))
    if all(d["_gone"] for d in t.rows): r.say("Every client in the file is marked as a former one, so these are shares of past revenue.")
    if many: r.say("Clients with several rows were judged as one, with their revenue and usage added up and the worst of the other signs counted: %s." % ", ".join(cell(v[0]["name"]) for v in many[:8]))
    big = [d for s, d in share if s / base * 100 >= 15 - 1e-9]
    if big: r.signal("Concentration signal", round(t1, 1), "At or above 15 percent of revenue: %s." % ", ".join(cell(d["name"]) for d in big)); r.say("At or above the 15%% line: %s. The exit check takes that into account, and a client that large is not offered for expansion." % ", ".join(cell(d["name"]) for d in big))
    ex = [o for o in sc if o[3].get("outcome", 0) > 70 and o[3].get("relationship", 0) > 70 and o[4] is not None and o[4] > 0 and sh.get(id(o[2]), 0) < 15 - 1e-9]; slow = [o for o in ex if o[2].get("_slow")]; ex = [o for o in ex if o not in slow]; lateown = [o for o in ex if o[2].get("_ownlate")]; ex = [o for o in ex if o not in lateown]; conf = []; oldslow = [o for o in ex if (dated.get(company(o[2]["name"]) or norm(o[2]["name"])) or [0] * 6)[5]]; ex = [o for o in ex if o not in oldslow]
    if dated: r.limit("The unpaid invoices on file are from %s, %s, so they were not used for health. Load the invoices of the same time again.%s" % (fdate(load("OWED")), ago(fdate(load("OWED")), today), " Until then these clients are not offered for an expansion talk, because they were paying late: %s." % ", ".join(cell(o[2]["name"]) for o in oldslow) if oldslow else ""))
    for o in lateown: r.say("%s has the signs of a client to sell more to, and is not offered here, because it pays %g days late. Collect first." % (cell(o[2]["name"]), o[2]["_ownlate"]))
    if lateown: r.rule("Starting value: a client that pays more than 30 days late is not offered for an expansion talk.")
    for o in slow: r.say("%s has the signs of a client to sell more to, and is not offered here, because %s of its unpaid money is past due. Collect first." % (cell(o[2]["name"]), usd(ow[company(o[2]["name"]) or norm(o[2]["name"])][2], fact("OWED", "cur"))))
    if fed: r.say("Payment behaviour for %d clients came from the unpaid invoices.%s" % (fed, " They were an aging report, so the days late are the lowest possible." if fact("OWED", "aging") else ""))
    odd2 = [o for o in out if (num(o[2].get("late")) or 0) > 30 and not (ow.get(company(o[2]["name"]) or norm(o[2]["name"])) or [0] * 3)[2]] if ow else []
    ok2 = [o for o in out if num(o[2].get("late")) is not None and (lambda z: z[2] and (num(o[2]["late"]) <= 0 or abs(z[4] - num(o[2]["late"])) > 30))(ow.get(company(o[2]["name"]) or norm(o[2]["name"])) or [0] * 6)] if ow else []
    if ok2: r.limit("The two files disagree about late payment: %s. The health score used the figure from this file." % "; ".join("%s (row %d) is %g days late here, and %s%g days on average in the unpaid invoices" % (cell(o[2]["name"]), o[2]["_row"], num(o[2]["late"]), "at least " if fact("OWED", "aging") else "", ow[company(o[2]["name"]) or norm(o[2]["name"])][4]) for o in ok2[:10]))
    if odd2: r.limit("The two files disagree. Marked more than 30 days late here, and with nothing past due in the unpaid invoices: %s. Find out which file is right before you call them about money." % ", ".join("%s (row %d)" % (cell(o[2]["name"]), o[2]["_row"]) for o in odd2[:10]))
    for o in ex:
        u0, u1 = num(o[2].get("u0")), num(o[2].get("u1")); 
        if u0 is not None and u1 > u0: conf.append(o)
    r.table("Ready for an expansion talk", ["Row", "Client", "Revenue", "Usage", "Status"], [[o[2]["_row"], o[2]["name"], usd(o[5], cur), "+" + pct(o[4]), "ready" if o in conf else "one more rising read needed"] for o in sorted(ex, key=lambda o: -o[5])], 10)
    r.fact("expansion", [o[2]["name"] for o in ex]); r.fact("cur", cur); r.fact("former", [k for k, v in m.items() if v[0]["_gone"]] if len(live) < len(m) else []); r.fact("rev_by", {k: [cell(v[0]["name"]), round(sh[id(v[0])], 1)] for k, v in sorted(m.items(), key=lambda q: -sh[id(q[1][0])])})
    r.track("clients", "clients", [(d["name"], "left" if d["_gone"] else "") for d in t.rows], [(o[2]["name"], "%s, health %d of 100: %s" % (o[1], round(o[0]), reasons(o[3], o[4])), o[2].get("owner"), sorted(k for k in o[3])) for o in sc if o[1] != "green"], [n for n, k in (("usage", t.has("u1") and t.has("u2")), ("outcome", t.has("out")), ("relationship", t.has("nps") or t.has("sat")), ("financial", t.has("late") or fed)) if k], [o[2]["name"] for o in out if o[0] is None], [(o[2]["name"], k) for o in sc for k in W if k not in o[3]])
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
    if t.has("u2") and not t.has("u1"): r.limit("There is usage now and no earlier usage, so usage is not in the health score.%s" % rest(t))
    if thin: r.limit("Clients with fewer than two of the four health parts, not scored: %d." % thin)
    partial = sum(1 for o in sc if len(o[3]) < 4)
    if partial: r.limit("%d clients were scored on two or three of the four parts, with the weights spread over those." % partial)
    nr = sum(d["_r"] is None for d in t.rows)
    if nr: r.limit("%d clients have no readable revenue." % nr)
    r.limit("The file shows signs, not reasons. Only a talk with the client settles why a client is red or amber." if any(o[1] != "green" for o in sc) else "Revenue alone does not show whether a client is content. Usage, results, a satisfaction score or late payments would.")
    r.rule("Published: health = usage 30, outcome 30, relationship 20, financial 20. Red under 40, green above 70. Concentration line 15 percent."); r.rule("Starting value: late payment from the invoices is the average number of days late, weighted by the amounts."); r.rule("Starting value: how each part turns into 0 to 100. Tune it with your own churn history."); r.rule("Starting value: unpaid invoices are used when they were loaded in the last 45 days.")
    r.evidence("Health Score Integrity", "%d of %d active clients scored on two or more parts." % (len(sc), len(out)))
    worst = sorted((o for o in sc if o[1] == "red"), key=lambda o: -o[5]) or sorted((o for o in sc if o[1] == "amber"), key=lambda o: -o[5])
    if worst: o = worst[0]; r.next("Call %s (%s) and agree a plan. Cause to raise: %s." % (cell(o[2]["name"]), usd(o[5], cur), reasons(o[3], o[4])), o[2].get("owner") or Sug("head of customer success"), today + dt.timedelta(days=3), o[2]["name"])
    elif t1 >= 15: r.next("Write down when the contract with %s ends, what would make them leave, and two ways to replace that revenue." % cell(top[1]["name"]), Sug("CEO"), today + dt.timedelta(days=14))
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
def buckets(head):
    """Aging columns by position. "90 days" alone is the last month before 90 days, unless a column from 61 to 90 stands beside it."""
    b = {i: x for i, h in enumerate(head) if (x := bucket(h)) is not None}; lone = {i: int(m[1]) for i, h in enumerate(head) if i not in b and (m := re.match(r"^\s*(30|60|90|120) ?days?\s*$", str(h), re.I))}; have = set(b.values())
    if len(b) + len(lone) >= 3: b.update({i: n + 1 if n - 29 in have else n - 29 for i, n in lone.items()})
    return b
def is_owed(t):
    return len(buckets(t.head)) >= 3 or ((t.has("open") or t.has("amount")) and (t.has("due") or (t.has("days") and t.has("inv"))) and (t.has("name") or t.grouped))
def owed(files, a, today):
    t = Table(files[0], OW, [], a["map"], a["dates"]); r = Result("M05", "Money owed to you", today, files); r.d["slot"] = "OWED"
    if not is_owed(t): raise Err("this is not a list of unpaid invoices. It needs a customer, the open amount and a due date, or an aging report with columns such as Current, 1-30, 31-60. Columns in the file: %s. If one fits, add it with --map. Fields: name, open, amount, paid, due, days, status, owner, inv, date, note." % ("; ".join(h for h in t.head if h) or "none"))
    bk = sorted(buckets(t.head).items()); aging = len(bk) >= 3; C = {}; nodate = []; skip = 0; dis = []; nc = t.map.get("name", 0); grouped = not t.has("name") and t.grouped and not aging; names = {norm(d["_raw"][nc]) for d in t.rows}
    if aging:
        t._also = "aging columns = " + ", ".join(cell(t.head[i]) for i, _ in bk)
        t.notes = [x for x in t.notes if not (x.startswith("Columns left unread") and "(field name)" not in x)]   # aging columns were read, and a due date cannot change them
        t.map = {k: v for k, v in t.map.items() if k in ("name", "owner")}
        cur = curs(d["_raw"][i] for d in t.rows for i, _ in bk) or curs(t.head)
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
        if re.search(r"\b(paid|void|voided|cancelled|canceled|draft|closed|written off|deleted)\b", st_) and not re.search(r"\b(un|part|partly |partially )paid|\bnot (yet )?(been )?(fully )?(paid|closed)|part paid|partial|never paid", st_): skip += 1; continue
        if x is None: r.limit("Row %d (%s) has no readable amount and was left out." % (d["_row"], cell(nm))); continue
        if x == 0: skip += 1; continue
        du = t.date(d, "due") if t.has("due") else None; late = (today - du).days if du else num(d.get("days")) if t.has("days") else None
        if re.search(r"credit", st_) and not re.search(r"\b(hold|limit|terms|risk|check|watch|stop|on credit|review|blocked?)\b", st_) and x > 0: x = -x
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
    if not t.has("owner"): r.limit("No owner column was recognised, so nobody is named for the calls.")
    r.fact("aging", bool(aging)); rev = fact("M05", "rev_by", {}); was_ = fact("M05", "former", []); ks = {id(c): k for k, c in C.items()}
    r.table("Who to chase: most money over 60 days late first, then the most past due", ["Row", "Client", "Past due", "Over 90 days", "Owes in total", "Unused credit", "Share of revenue", "Remember"], [[c["row"], c["name"], usd(c["late"], cur), usd(c["b"][4], cur), usd(c["owed"], cur), usd(c["credit"], cur) if c["credit"] else "none", "former client" if ks[id(c)] in was_ else pct(rev[ks[id(c)]][1]) if ks[id(c)] in rev else "not known", "settle the dispute first" if c["dispute"] else "use up the credit first" if c["credit"] else ""] for c in chase], 25)
    if late and len(C) > 1: x = max(chase, key=lambda c: c["late"]); r.say("%s holds %s of all past due money." % (x["name"], pct(x["late"] / late * 100)))
    r.table("Invoices in dispute", ["Row", "Client", "Open", "What the file says"], dis, 15)
    if cred: r.say("Unused credits: %s. They were not taken off the totals above. Clear them before you call, so that you ask for the right amount." % usd(cred, cur))
    slow = [c for c in L if c["slow"]]
    if slow: r.say("Slow payers, with more than a quarter of what they owe over 60 days late: %s. Do not sell them more on credit until they have paid." % (", ".join(c["name"] for c in slow[:10]) + (" and %d more" % (len(slow) - 10) if len(slow) > 10 else "")))
    ex = {company(x) or norm(x): x for x in fact("M05", "expansion", [])}; hit = [c for c in slow if ks[id(c)] in ex]
    if hit: r.say("Marked as ready for an expansion talk in the client check, and paying late: %s. Collect first, then run the client check again." % ", ".join(c["name"] for c in hit))
    top = company(fact("M05", "top_client") or "")
    if top and top in C and C[top]["slow"]: r.say("%s is also your largest client. Losing it and not being paid by it are one risk, not two." % C[top]["name"])
    if nodate: r.limit("No due date on %d open invoices worth %s (%s), so nobody can say whether they are late." % (len(nodate), usd(sum(num(d.get("open")) or num(d.get("amount")) or 0 for d in nodate), cur), ", ".join(dict.fromkeys(cell(d["_group"] if grouped else d["_raw"][nc]) for d in nodate[:6]))))
    if skip: r.limit("Rows left out because they are paid, void, zero or have no client: %d." % skip)
    basis = re.search(r"\bby (due|invoice|transaction|document|bill) date\b", norm(t.above)) if aging else None
    if basis: r.say("Days late are counted from the %s date, as the file says." % basis[1])
    zc = next((i for i, b in bk if b == 1 and re.match(r"^\s*0", t.head[i])), None) if aging else None
    if zc is not None and (z_ := sum(max(0, num(d["_raw"][zc]) or 0) for d in t.rows)): r.head(r.d["headline"] + " Of the past due money, %s stands in the column \"%s\", which can hold money that is not late yet." % (usd(z_, cur), cell(t.head[zc])))
    if aging: r.limit("An aging report gives ranges and not days, so each amount counts with the first day of its range. The real number of days can be up to 29 higher, and in the last range, which has no end, much higher.")
    r.limit(("" if not aging or basis else "An aging report counts from the due date or from the invoice date, depending on a setting. ") + "The file cannot tell why somebody has not paid, or whether a payment arrived after the export.")
    r.rule("Starting value: a slow payer has more than 25 percent of its open balance over 60 days late."); r.rule("Money over 90 days late is shown apart. It is not written off here, and it is not counted on.")
    for k, v in (("cur", cur), ("owed", round(tot, 2)), ("late", round(late, 2)), ("over90", round(o90, 2)), ("slow", [c["name"] for c in slow]), ("clients", {k: [c["name"], round(c["owed"], 2), round(c["late"], 2), round(c["l60"], 2), c["avg"], c["slow"]] for k, c in C.items()})): r.fact(k, v)
    r.track("owed", "clients who owe you", [(c["name"], "") for c in L], [(c["name"], "%s past due" % usd(c["late"], cur), c["owner"], []) for c in chase], (), [c["name"] for c in L if c["unknown"] and not c["late"]])
    if chase:
        x = chase[0]; r.next(("Settle the dispute with %s first, then agree a payment date for the %s that is past due." if x["dispute"] else "Clear the unused credit with %s, then agree a payment date in writing for the %s that is past due." if x["credit"] else "Call %s and agree a payment date in writing for the %s that is past due.") % (x["name"], usd(x["late"], cur)), x["owner"] or Sug("finance lead"), today + dt.timedelta(days={2: 5, 3: 4, 4: 3}.get(today.weekday(), 3)), x["name"])
    return r, t

# ---------------------------------------------------------------- Module 9
EARN = {"line": ["line", "item", "account", "description", "name"], "amount": ["amount", "value", "total", "cost"], "type": ["type", "kind", "class", "tag"]}
ASK = [("M02", "single_person", "Which processes stop if one person leaves?", "Key-person risk"), ("M03", "huddle", "Show the numbers you run the company on, with owners and targets.", "Data-driven management"), ("M04", "tools", "List every system, its owner, its cost and what connects to it.", "Systems map"), ("M05", "top_share", "How concentrated is revenue, and how healthy are the clients?", "Revenue predictability"), ("M06", "pv2", "How reliable is the forecast, and how fast do deals close?", "Pipeline discipline"), ("M07", "register", "What AI is in use, on what data, and who owns it?", "AI governance"), ("M08", "tracker", "How do you decide what gets funded, and what have you stopped?", "Fiscal discipline"), ("M12", "tiers", "What sensitive data do you hold, and was each system reviewed?", "Compliance maturity")]
NOTYET = {"M02": "The list of procedures is on file and does not say how many people can do each one. Add that column.", "M04": "The customer lists are on file. Give the list of software you use too, with owner and cost.", "M06": "The deals are on file and hold fewer than 10 closed deals with dates, which is too few to show how fast and how often you win. Export a longer period.", "M12": "The risk list is on file. Give the list of data and where it lives too."}
def m09(files, a, today):
    r = Result("M09", "Exit and Acquisition Layer", today, files); t = None; gaps = []; have = []
    if files:
        t = Table(files[0], EARN, ["line", "amount", "type"], a["map"], a["dates"]); cur = t.money("amount"); base = None; add = []; un = []
        costs_ = [num(d["amount"]) for d in t.rows if num(d["amount"]) is not None and re.search(r"one time|one off|non ?recurring|unusual|owner|personal|discretionary", norm(d["type"])) and not re.search(r"gain|income|revenue|profit", norm(d["type"]))]; flip = bool(costs_) and all(x <= 0 for x in costs_) and any(x < 0 for x in costs_)
        if flip: r.say("Every cost in the file has a minus sign, so each one was added back to earnings.")
        elif any(x < 0 for x in costs_): r.say("Check this: some lines have a minus sign and others do not. Those with a minus were taken off earnings. If one of them is a cost, write it without the minus.")
        for d in t.rows:
            v = num(d["amount"]); ty = norm(d["type"]); v = abs(v) if flip and v is not None and not re.search(r"reported|ebitda|operating profit", ty) else v
            if v is None: un.append(d["line"]); continue
            if re.search(r"reported|ebitda|operating profit", ty): base = (base or 0) + v
            elif re.search(r"\bgains?\b|(one time|one off|non ?recurring|unusual|extraordinary|exceptional) (income|revenue|profit)|(income|revenue|profit) (one time|one off|non ?recurring|unusual)", ty): add.append((d, -abs(v), "one-off income taken out"))
            elif re.search(r"one time|one off|nonrecurring|non recurring|unusual", ty): add.append((d, v, "one-time"))
            elif re.search(r"owner|personal|discretionary", ty): add.append((d, v, "owner"))
            else: un.append("%s, %s (type \"%s\")" % (d["line"], usd(v, cur), d["type"]))
        if base is None: raise Err("mark one row with type \"reported\" that holds the reported earnings (EBITDA)")
        adj = base + sum(v for _, v, _ in add); r.head("Reported earnings of %s become %s after %d adjustments, if each one holds up." % (usd(base, cur), usd(adj, cur), len(add)))
        r.table("Earnings, restated line by line", ["Row", "Line", "Kind", "Change"], [["", "Reported earnings", "", usd(base, cur)]] + [[d["_row"], d["line"], k, usd(v, cur)] for d, v, k in add] + [["", "Adjusted earnings", "", usd(adj, cur)]], 40); r.fact("cur", cur); r.fact("reported_earnings", base); r.fact("adjusted_earnings", adj)
        if base <= 0 < adj: r.d["headline"] = "The company reports a loss of %s. It turns into earnings of %s only through %d adjustments, so every dollar of that profit has to be proven." % (usd(-base, cur), usd(adj, cur), len(add))
        if base > 0 and (adj - base) / base > 0.25: r.say("Adjustments are %s of reported earnings. A buyer will question that much, so have proof for every line." % pct((adj - base) / base * 100))
        if un: r.say("Lines NOT counted because the type is missing or unknown: %s%s. Mark each as one-time or owner if it belongs in the total." % ("; ".join(cell(x) for x in un[:12]), "" if len(un) < 13 else "; and %d more" % (len(un) - 12)))
    ts, t2 = fact("M05", "top_share"), fact("M05", "top2_share"); t2 = ts if t2 is None else t2
    if ts is not None:
        r.read("M05", "Largest client %s, top two %s." % (pct(ts), pct(t2))); r.say("Concentration: largest client %s against a 15%% line. Top two %s against 35%%." % (pct(ts), pct(t2)))
        if ts >= 15: r.signal("Concentration flag signal", ts, "Largest client %s of revenue." % pct(ts))
        if t2 >= 35 and t2 - ts > .05: r.say("Two clients at 35% or more is worth fixing before going to market.")
        elif ts >= 99.9: r.say("One client is the whole company. A buyer would treat its contract as the thing being bought.")
    for m, k, q, drv in ASK:
        x = load(m)
        if x and k in x["facts"] and x.get("not_final"): gaps.append([q, drv, "The result of %s is NOT FINAL. Settle its open points and run it again." % m])
        elif x and k in x["facts"] and fresh(m, today, 90, k): have.append([drv, m, fdate(x, k)])
        elif x and k in x["facts"]: gaps.append([q, drv, "%s is out of date (%s). Run it again." % (m, fdate(x, k))])
        elif x and m in NOTYET: gaps.append([q, drv, NOTYET[m]])
        else: gaps.append([q, drv, "Give the list of software you use, with owner and cost." if m == "M04" else "Give this file: %s." % {"M02": "list of procedures", "M03": "weekly scorecard", "M05": "clients with revenue", "M06": "deals", "M07": "list of AI tools in use", "M08": "projects with budgets", "M12": "list of data and where it lives"}.get(m, "the one for " + m)])
    if fact("M02", "single_person"): gaps.append(["Who covers the %d processes that only one person can do?" % fact("M02", "single_person"), "Key-person risk", "Train a second person."])
    if fact("OWED", "over90") and fresh("OWED", today, 45): gaps.append(["Will the %s that is more than 90 days late ever be paid?" % usd(fact("OWED", "over90"), fact("OWED", "cur")), "Quality of earnings", "Collect it, or ask your accountant how to treat it before a buyer finds it."])
    for s in fact("M04", "untrusted_systems", []): gaps.append(["Why does %s hold duplicate or missing customers?" % s, "Data quality", "Finish the Module 4 clean-up."])
    r.table("Questions a buyer will ask that you cannot answer today", ["Question", "What it proves", "How to close it"], gaps, 20); r.table("Evidence already on file", ["What it proves", "Module", "Dated"], have); r.fact("open_questions", len(gaps)); r.evidence("Valuation Driver Health", "%d of %d buyer questions have current evidence." % (len(have), len(ASK)))
    for m, _, _, _ in ASK:
        if load(m) and m != "M05": h = cell(load(m)["headline"]); r.read(m, h if len(h) < 150 else h[:150].rsplit(" ", 1)[0] + " ...")
    if not files:
        r.d["heads"] = {}; keep(r, ["reported_earnings", "adjusted_earnings"], (), (), "earnings lines")
        if r.d["facts"].get("adjusted_earnings") is not None: r.say("On file from %s: reported earnings of %s, %s after adjustments." % (fdate(load("M09"), "reported_earnings"), usd(r.d["facts"]["reported_earnings"], fact("M09", "cur", "$")), usd(r.d["facts"]["adjusted_earnings"], fact("M09", "cur", "$")))); r.fact("cur", fact("M09", "cur", "$"))
    if not files: r.head("A buyer would ask %d questions you cannot answer today. %d of %d proof areas are on file." % (len(gaps), len(have), len(ASK))); r.limit("No earnings file was given this time, so earnings were not restated.")
    r.rule("Published: 15 percent client line, two clients at 35 percent, and evidence from the other modules."); r.rule("Starting value: adjustments above 25 percent of reported earnings are named."); r.limit("This gives no valuation and no multiple. An accountant or deal advisor must test every adjustment.")
    if gaps: r.next(gaps[0][2] + " It answers: " + gaps[0][0], Sug("CFO"), today + dt.timedelta(days=14))
    return r, t

# ---------------------------------------------------------------- Module 7
AIF = {"name": ["ai tool", "tool", "name", "use", "ai use", "system"], "task": ["task", "used for", "purpose", "what it does"], "connects": ["connected", "connected to company systems", "connects to systems", "integrated"], "auto": ["runs on schedule", "scheduled", "runs by itself", "automatic"], "review": ["person reviews", "person reviews every output", "human review", "reviewed"], "personal": ["personal data", "customer data", "personal or regulated data"], "restricted": ["restricted data", "sensitive data"], "account": ["account", "account type", "personal or company account"], "mowner": ["technical owner", "model owner", "tech owner", "technical lead", "tech lead", "it owner", "system owner", "sys admin", "system admin"], "bowner": ["business owner", "owner"], "roi": ["roi", "return"], "ready": ["data readiness"], "sens": ["data sensitivity", "sensitivity"], "err": ["error tolerance", "cost of mistakes"], "effort": ["effort", "implementation effort"], "base": ["baseline accuracy", "accuracy at launch"], "acc": ["accuracy now", "current accuracy", "accuracy"], "inc": ["incidents last 30 days", "incidents"], "live": ["live", "status", "in use"], "source": ["source", "reads from", "data source"]}
def m07(files, a, today):
    g = aeri()
    t = Table(files[0], AIF, ["name"], a["map"], a["dates"]); r = Result("M07", "AI Deployment Canvas", today, files); rows = []; c = {}; stop = []; openq = []; unk = 0; guess = 0; bad_sys = [norm(x) for x in fact("M04", "untrusted_systems", [])]
    (r.read("M01", "AI gate is %s." % {"red": "locked", "amber": "supervised", "green": "fully open"}[g]) if g else r.say("AI readiness is not scored yet. So no AI use that is connected, runs by itself or has no person checking gets a go. The rulings that do not depend on the score are final.")); dh = dimband("Data Hygiene") == "red"; cb = dimband("Compliance Baseline") == "red"
    for d in t.rows:
        q = {k: yes(d.get(k)) for k in ("connects", "auto", "review", "personal", "restricted")}; miss = [k for k in ("connects", "auto", "review", "restricted") if q[k] is None]
        al = alive(d.get("live")); live = al is not False; guess += al is None; dep = q["connects"] or q["auto"] or q["review"] is False; why = []
        S, E_ = num(d.get("sens")), num(d.get("err")); grid = [num(d.get(k)) for k in ("roi", "ready", "sens", "err", "effort")]; ok = all(x is not None and 1 <= x <= 5 for x in grid); rank = int(grid[0] + grid[1] + sum(6 - x for x in grid[2:])) if ok else None
        pers = re.search(r"\b(personal|private|own|free)\b", norm(d.get("account")))
        if retired(d.get("live")):
            c["OUT"] = c.get("OUT", 0) + 1; rows.append([d["_row"], d["name"], "deployment" if dep else "assistant", "NOT IN USE", "the file says %s. Check that its access to your data is closed" % cell(d["live"]).lower(), "", "no owner needed"]); continue
        if q["restricted"]: v = "PAUSE"; why.append("restricted data, so the data and privacy check comes first")
        elif miss and not dep: v = "UNKNOWN"; unk += 1; why.append("not answered: " + ", ".join({"connects": "connected to systems", "auto": "runs by itself", "review": "person reviews", "restricted": "restricted data"}[m] for m in miss))
        elif not dep: v = "YES"; why.append(("move it to a company account" if pers else "advisory only, a person reviews every output") + (", after a privacy impact assessment, because it handles personal data" if q["personal"] else ". The file does not say whether it handles personal data. If it does, a privacy impact assessment comes first" if q["personal"] is None else ""))
        elif g is None: v = "WAIT"; why.append("AI readiness is not scored yet")
        elif g == "red": v = "PAUSE" if live else "WAIT"; why.append("the gate is locked")
        elif not ok: v = "WAIT"; why.append("score it on the five-part grid first")
        elif g == "amber" and (S >= 4 or E_ >= 4): v = "WAIT"; why.append("supervised mode takes low-risk uses only")
        else: v = "YES"; why.append("start in the sandbox" if not live else "a person reviews every output" if g == "amber" else "standard oversight")
        if dep and v == "YES" and pers and not re.search(r"\b(company|business|enterprise|team|corporate)\b", norm(d.get("account"))): v = "WAIT"; why = ["it runs on a personal or free account. Move it to a company account and close the old access first"]
        if dep and v == "YES" and q["personal"]: why.append("a privacy impact assessment comes first, because it handles personal data")
        if dep and v == "YES" and d.get("source") and same_system(d["source"], bad_sys): v = "WAIT"; why = ["it reads from %s, which failed the Module 4 data check" % d["source"]]; r.read("M04", "%s failed its data check." % d["source"])
        if dep and v == "YES" and q["restricted"] is None: v = "UNKNOWN"; unk += 1; why = ["not answered: restricted data. It is connected, runs by itself or has no person checking, so that must be known first"]
        elif dep and v == "YES" and q["review"] is None: v = "UNKNOWN"; unk += 1; why = ["not answered: whether a person reviews every output"]
        elif dep and v == "YES" and live and g == "amber" and q["review"] is False: v = "WAIT"; why = ["supervised mode needs a person to review every output, and the file says that nobody does"]
        inc = num(d.get("inc")) or 0; ba, ac = num(d.get("base")), num(d.get("acc")); lim = 3 if (E_ or 0) >= 4 else 5
        if inc >= 2: unk -= v == "UNKNOWN"; why.append("%d incidents. The published rule, which counts 30 days, returns it to a supervised pilot. Our own rule is stricter: pause it until a person has looked, then restart it as that pilot" % inc); v = "PAUSE" if v in ("YES", "WAIT", "UNKNOWN") else v
        if ba is not None and ac is not None and ba <= 1 and ac <= 1: ba, ac = ba * 100, ac * 100
        if ba is not None and ac is not None and ba - ac > lim + 1e-9: why = [x for x in why if x != "a person reviews every output"]; why.append("accuracy down %s points, limit %d, so a person reviews every output until it is retrained" % (("%.1f" % (ba - ac)).rstrip("0").rstrip("."), lim)); r.signal("Audit result signal", "event", "%s is outside its accuracy limit." % cell(d["name"]))
        if dep and d.get("source") and same_system(d["source"], bad_sys) and not any("which failed the Module 4" in x for x in why): why.append("it reads from %s, which failed the Module 4 data check" % d["source"]); r.read("M04", "%s failed its data check." % d["source"])
        if v == "PAUSE" and al is False: v = "WAIT"; why.insert(0, "it is not running, so do not start it")
        if dep and miss: openq.append("%s (%s)" % (cell(d["name"]), ", ".join({"connects": "connected to systems", "auto": "runs by itself", "review": "person reviews", "restricted": "restricted data"}[m] for m in miss)))
        if dep and cb and q["personal"]: why.append("compliance is red, so a person stays in the loop")
        if dep and dh and re.search(r"predict|score|scoring|model|forecast|machine", norm(d["name"] + " " + d.get("task", ""))): v = "WAIT" if v == "YES" else v; why.append("data hygiene is red, so machine learning models stay restricted")
        if S is not None and S >= 4: r.signal("Project Data Sensitivity score", S, "%s has data sensitivity %g of 5" % (cell(d["name"]), S))
        no = [n for n, k in (("technical owner", "mowner"), ("business owner", "bowner")) if blank(d.get(k))]
        c[v] = c.get(v, 0) + 1; rows.append([d["_row"], d["name"], "deployment" if dep else "assistant" if not miss else "unclear", v, "; ".join(why), rank if rank else "", ", ".join(no) or "both named"])
        if v == "PAUSE": stop.append(d)
    order = {"PAUSE": 0, "WAIT": 1, "UNKNOWN": 2, "YES": 3, "NOT IN USE": 4}; rows.sort(key=lambda x: (order[x[3]], x[1].lower()))
    r.head("AI uses: %d. Pause now: %d. Wait: %d. Go on: %d. Not answered yet: %d." % (len(rows), c.get("PAUSE", 0), c.get("WAIT", 0), c.get("YES", 0), unk) + (" Not in use: %d." % c["OUT"] if c.get("OUT") else ""))
    idle = [d["name"] for d in t.rows if alive(d.get("live")) is False and not retired(d.get("live"))]
    if openq: r.limit("Left open in the file: %s.%s" % ("; ".join(openq[:8]), " A yes to restricted data means a pause, or a wait where the use does not run yet." if any("restricted data" in x for x in openq) else " The ruling does not depend on it."))
    if t.has("inc") and any((num(d.get("inc")) or 0) >= 2 for d in t.rows) and not re.search(r"30|month", norm(t.head[t.map["inc"]])): r.limit("The column \"%s\" does not say over what time it counts. The published rule counts 30 days, so check that before you pause anything for good." % cell(t.head[t.map["inc"]]))
    if bad_sys and not t.has("source") and any(yes(d.get("connects")) for d in t.rows): r.limit("The customer lists from %s failed their check. This file does not say where the connected tools get their data, so the ones that read from there could not be marked." % " and ".join(cell(x) for x in fact("M04", "untrusted_systems", [])))
    if idle: r.say("Not running now, as the file says, so the ruling is for the day they start: %s." % ", ".join(cell(x) for x in idle[:10]))
    if guess: r.say("Assumed, not read: %s, so %s." % ("no column says which AI uses are already running" if not t.has("live") else "%d AI uses do not say whether they are running, or use a word that was not understood" % guess, "all were treated as running" if not t.has("live") else "they were treated as running"))
    r.table("A ruling on every AI use", ["Row", "Use", "Type", "Ruling", "Because", "Rank of 25", "Owners missing"], rows, 60); r.fact("register", len(rows)); r.fact("paused", [d["name"] for d in stop]); r.fact("ai_uses", [[x[1], x[3]] for x in rows])
    off_ = {x[1] for x in rows if x[3] == "NOT IN USE"}; r.track("ai uses", "AI uses", [(d["name"], "retired" if d["name"] in off_ else "") for d in t.rows], [(x[1], {"PAUSE": "must pause: ", "WAIT": "must wait: ", "UNKNOWN": "not answered yet: "}[x[3]] + x[4], next((d.get("bowner") for d in t.rows if d["name"] == x[1]), ""), []) for x in rows if x[3] not in ("YES", "NOT IN USE")])
    full = sum(x[6] in ("both named", "no owner needed") for x in rows); r.evidence("AI Register Completeness", "%d of %d AI uses have both owners named." % (full, len(rows)))
    pa = [d for d in t.rows if re.search(r"\b(personal|private|own|free)\b", norm(d.get("account")))]
    if pa: r.say("Uses on personal or free accounts: %d. Move them to a company account. Do not punish anyone, or the next list will be shorter and wrong." % len(pa))
    export("ai-register.csv", ["row", "use", "type", "ruling", "because", "rank", "owners missing"], rows); r.say("Your AI register: %s/lists/ai-register.csv" % tdata())
    r.rule("Published: assistant use belongs to Module 4 and deployments to Module 7. Below 40 the gate is locked, 40 to 70 is supervised. Two incidents in 30 days returns a use to pilot (we pause it first, which is our own stricter rule). Accuracy limit 5 points, or 3 where mistakes are costly."); r.rule("Starting value: low risk means data sensitivity and error tolerance both under 4."); r.rule("Published: the rank of 25 adds up five scores from 1 to 5. A higher return and readiness count for a use, and sensitivity, cost of mistakes and effort count against it. The higher the number, the sooner it is worth doing.")
    if any("personal or free account. Move" in x[4] for x in rows): r.rule("Our own rule: a use that is connected or runs by itself waits while it runs on a personal or free account.")
    if g is None: r.limit("There is no readiness score yet. Without it, a use that is connected or runs by itself cannot get a yes. Five questions decide it: data, written processes, attitude to AI, compliance and connected systems.")
    r.limit("This list holds only what people told you. Compare it with software bills and single sign-on logs."); 
    if stop: r.next("Pause \"%s\" today and tell its users why." % cell(stop[0]["name"]) if len(stop) == 1 else "Pause these today and tell their users why: %s%s." % (", ".join("\"%s\"" % cell(d["name"]) for d in stop[:6]), " and %d more" % (len(stop) - 6) if len(stop) > 6 else ""), (" and ".join(dict.fromkeys(cell(d["bowner"]) for d in stop if not blank(d.get("bowner"))))) or Sug("AI governance lead"), today, stop[0]["name"])
    elif unk: r.next("Answer the open questions for the %d unclear uses." % unk, Sug("AI governance lead"), today + dt.timedelta(days=7))
    elif any(x[3] == "WAIT" for x in rows): x = next(x for x in rows if x[3] == "WAIT"); r.next("Settle what \"%s\" waits for: %s. Uses that wait: %d." % (cell(x[1]), x[4], c.get("WAIT", 0)), next((d.get("bowner") for d in t.rows if d["name"] == x[1]), "") or Sug("AI governance lead"), today + dt.timedelta(days=14), x[1])
    elif full < len(rows): r.next("Name both owners for the %d uses on the register that lack one." % (len(rows) - full), Sug("AI governance lead"), today + dt.timedelta(days=14))
    else: r.next("Nothing has to stop or wait. Ask every team in 30 days which AI it uses, and run the list again.", Sug("AI governance lead"), today + dt.timedelta(days=30))
    return r, t

# ---------------------------------------------------------------- Module 8
PROJ = {"name": ["project", "project name", "initiative", "name"], "budget": ["budget", "approved", "approved budget", "total budget", "amount"], "spent": ["spent", "actual", "actual spend", "spend to date"], "plan": ["planned to date", "planned spend", "plan to date"], "tier": ["tier", "current tier"], "c1": ["previous checkpoint", "checkpoint 1", "last checkpoint", "gate last time"], "c2": ["latest checkpoint", "checkpoint 2", "this checkpoint", "gate now", "gate status"], "rel": ["released", "money released", "advanced", "tranche released"], "rev": ["depends on revenue", "revenue dependent", "needs sales growth"], "owner": ["owner", "lead", "project lead"], "hire": ["roles needed", "hires needed"], "ai": ["uses ai", "ai project"], "state": ["state", "status"]}
def tier(b): return 1 if b <= 25000 else 2 if b <= 100000 else 3 if b <= 500000 else 4
def m08(files, a, today):
    t = Table(files[0], PROJ, ["name", "budget"], a["map"], a["dates"]); cur = t.money("budget"); r = Result("M08", "Agile Capital Allocation", today, files); rows = []; past = []; frozen = over = 0; board = dimband("Financial Discipline") == "red"; pv = fact("M06", "pv2_band"); late = {norm(x[0]): x for x in fact("M11", "late_projects", [])}; ai = {norm(x[0]): x[1] for x in fact("M07", "ai_uses", [])}; unk = 0; ca = {k: a.get(k) for k in ("cash", "income", "costs")}; known_ = all(v is not None for v in ca.values()); usdok = cur == "$"; t4 = []
    t4ok = None if not known_ else ca["costs"] <= ca["income"] or ca["cash"] / (ca["costs"] - ca["income"]) >= 12
    if board: r.read("M01", "Financial Discipline is red, so the board signs every gate exception.")
    for d in t.rows:
        b = num(d["budget"]); s = num(d.get("spent")); pl = num(d.get("plan")); c1, c2 = colour(d.get("c1")), colour(d.get("c2")); why = []; stt = norm(d.get("state")); killed = bool(re.search(r"kill|stopped|cancel|abandon", stt)); fin = bool(re.search(r"^(done|complete|completed|finished|closed|delivered|closed out)\b", stt)); wait_ = bool(re.search(r"\b(on hold|paused|suspended|on pause)\b", stt))
        if b is None: r.limit("\"%s\" has no readable budget and was skipped." % cell(d["name"])); continue
        T = tier(b); tl = num(re.sub(r"[^\d]", "", d.get("tier", "")) or None); left = max(0, b - (s or 0)); rel = yes(d.get("rel"))
        if killed: v = "STOPPED"; why.append("the file says %s" % cell(d["state"]).lower()); r.signal("Gate status signal", "event", "%s was stopped." % cell(d["name"]))
        elif fin: v = "FINISHED"; why.append("the file says %s, so no more money is released" % cell(d["state"]).lower())
        elif c1 is None or c2 is None: v = "NO EVIDENCE"; why.append("needs two gate readings"); unk += 1
        elif c1 == c2 == "red": v = "FREEZE"; why.append("red twice running"); frozen += left if s is not None else 0
        elif c1 == c2 == "green": v = "RELEASE"; why.append("green twice running")
        elif c2 == "green": v = "HOLD"; why.append("one more green reading needed")
        elif c1 != "green": v = "HOLD"; why.append("gate missed twice, bring a mitigation plan")
        else: v = "HOLD"; why.append("gate not met now")
        if v == "RELEASE" and wait_: v = "HOLD"; why = ["the gate is green, and the file says %s" % cell(d["state"]).lower()]
        if v == "RELEASE" and yes(d.get("rev")) and pv == "red" and not usdok: r.limit("Sales velocity is red. The rule that holds a tier 2 project for that was not applied to \"%s\", because the tier limits are in US dollars." % cell(d["name"]))
        if v == "RELEASE" and yes(d.get("rev")) and T == 2 and usdok and pv == "red": v = "HOLD"; why = ["sales velocity is red, so it cannot move to scaling"]; r.read("M06", "Pipeline velocity is red.")
        if v == "RELEASE" and norm(d["name"]) in ai and ai[norm(d["name"])] in ("PAUSE", "WAIT"): v = "HOLD"; why = ["Module 7 rules %s for this AI use" % ai[norm(d["name"])].lower()]; r.read("M07", "%s: %s." % (cell(d["name"]), ai[norm(d["name"])].lower()))
        if norm(d["name"]) in late: why.append("will slip about %d days, because %s is not hired" % (late[norm(d["name"])][1], late[norm(d["name"])][2])); r.read("M11", "%s waits on an open role." % cell(d["name"]))
        if v == "RELEASE" and T == 4 and usdok and not t4ok: t4.append(d["name"]); v = "HOLD" if t4ok is False else v; why.append("both readings are green, and the 12 months of cash that tier 4 needs are %s" % ("not checked, because no cash was given" if t4ok is None else "not there"))
        if rel and v in ("HOLD", "FREEZE", "NO EVIDENCE"): past.append([d["_row"], d["name"], usd(b, cur), usd(left, cur) if s is not None else "unknown", "released, %s spent so far" % usd(s, cur) if s else "released, nothing spent yet" if s == 0 else "released, spend not in the file"])
        if s is not None and pl:
            x = (s - pl) / pl * 100
            if x > 10: over += 1; why.append("spend %s over plan" % pct(x))
        if s is not None and s > b: why.append("already past its whole budget by %s" % usd(s - b, cur))
        if tl and tl != T and usdok: why.append("listed as tier %d, its size makes it tier %d" % (tl, T))
        rows.append([d["_row"], d["name"], "T%d" % T if usdok else "T%d, not reliable" % T, usd(b, cur), usd(left, cur) if s is not None else "unknown", v, "; ".join(why), d.get("owner", "")]); d["_v"] = v; d["_left"] = left; d["_known"] = s is not None; d["_b"] = b
    if not rows: raise Err("no project has a readable budget")
    if NOCUR in t.notes: r.limit(NOSIGN)   # the tier of every project is a limit in US dollars
    o = {"FREEZE": 0, "HOLD": 1, "NO EVIDENCE": 2, "RELEASE": 3, "FINISHED": 4, "STOPPED": 5}; rows.sort(key=lambda x: o[x[5]]); n = {k: sum(x[5] == k for x in rows) for k in o}
    r.head(("Release %d, hold %d, freeze %d of %d projects.%s%s%s" % (n["RELEASE"], n["HOLD"], n["FREEZE"], len(rows), " No gate evidence: %d." % n["NO EVIDENCE"] if n["NO EVIDENCE"] else "", " Money you can still stop: %s%s." % (usd(frozen, cur), " that is known" if any(d.get("_v") == "FREEZE" and not d.get("_known") for d in t.rows) else "") if frozen else "", " Stopped or finished: %d." % (n["STOPPED"] + n["FINISHED"]) if n["STOPPED"] + n["FINISHED"] else "") + (" Marked as released while the gate is not met: %d." % len(past) if past else "")))
    unrel = [d for d in t.rows if d.get("_v") and yes(d.get("rel")) is False and num(d.get("spent"))]
    if unrel: r.say("Money was spent on projects that the file marks as not released: %s (%s in total)." % (", ".join("%s, %s" % (cell(d["name"]), usd(num(d["spent"]), cur)) for d in unrel[:8]) + (" and %d more" % (len(unrel) - 8) if len(unrel) > 8 else ""), usd(sum(num(d["spent"]) for d in unrel), cur)))
    if t4: r.head(r.d["headline"] + " Tier 4 also needs 12 months of cash, which is %s: %s." % ("not checked here" if t4ok is None else "not met", ", ".join(cell(x) for x in t4)))
    if not usdok: r.say("The published tier limits are in US dollars and this file is in %s, so the tiers are not reliable. Convert the budgets first if the tier matters." % cur)
    r.table("Decision for each project", ["Row", "Project", "Tier", "Budget", "Not yet spent", "Decision", "Because", "Lead"], rows, 40); r.table("Marked as released while the gate is not met", ["Row", "Project", "Budget", "Not yet spent", "What happened"], past)
    if unk: r.say("Projects with no gate evidence: %d. Lock two or three gate numbers for each before more money goes out." % unk)
    if n["RELEASE"]: r.rule("RELEASE means the gate is met. It does not mean the money is there, and it does not mean the budget still has room.")
    if over: r.say("Projects more than 10%% over planned spend: %d. Two alerts in a row call for a new quarterly outlook." % over)
    r.track("projects", "projects", [(x[1], {"STOPPED": "stopped", "FINISHED": "finished"}.get(x[5], "")) for x in rows], [(x[1], {"FREEZE": "frozen: ", "HOLD": "on hold: ", "NO EVIDENCE": "no gate evidence: "}[x[5]] + x[6], x[7], []) for x in rows if x[5] in ("FREEZE", "HOLD", "NO EVIDENCE")]); r.fact("cur", cur); r.fact("frozen_money", frozen)
    ow = load("OWED")
    if ow and ow["facts"].get("late") and not fresh("OWED", today, 45): r.limit("The unpaid invoices on file are from %s, %s, so they were not used here. Load the invoices of the same time again." % (ow["date"], ago(ow["date"], today)))
    ow = ow["facts"] if ow and ow["facts"].get("late") and fresh("OWED", today, 45) else None
    use_ = ow and known_ and ca["costs"] > ca["income"] and ow["cur"] == cur
    if ow and not use_: r.limit("The %s that clients owe past the due date changed nothing here, because %s." % (usd(ow["late"], ow["cur"]), "no cash, income and costs were given" if not known_ else "it is in another currency" if ow["cur"] != cur else "cash is not running down"))
    if use_: r.read("M05", "Clients are past due with %s." % usd(ow["late"], ow["cur"]))
    if all(v is not None for v in ca.values()):
        rw = []
        for nm, f in (("As now", 1), ("Income down 10%", .9), ("Income down 20%", .8)):
            burn = ca["costs"] - ca["income"] * f; rw.append([nm, usd(burn, cur) if burn > 0 else "none", "not running down" if burn <= 0 else "%.1f months" % (ca["cash"] / burn), "" if burn <= 0 or ca["cash"] / burn >= 12 or not any(x[2] == "T4" and x[5] not in ("STOPPED", "FINISHED") for x in rows) else "under the 12 months that tier 4 needs"])
        spend = [d for d in t.rows if d.get("_v") in ("RELEASE", "HOLD", "NO EVIDENCE")]
        rest = sum(d["_left"] for d in spend if d["_known"]); dark = [d for d in spend if not d["_known"]]; db = sum(d["_b"] for d in dark); burn = ca["costs"] - ca["income"]
        go = sum(d["_left"] for d in spend if d["_v"] == "RELEASE" and d["_known"]); gd = [d for d in dark if d["_v"] == "RELEASE"]; gx = sum(d["_b"] for d in gd); r.fact("release_money", go); r.fact("release_unknown", gx)
        more_ = " For %d more the spend so far is not in the file, and %s budget%s %s." % (len(gd), "its" if len(gd) == 1 else "their", "" if len(gd) == 1 else "s", ("is " if len(gd) == 1 else "are ") + usd(gx, cur)) if gd else ""
        if go > ca["cash"]: r.head(r.d["headline"] + " The bank does not cover it: the projects marked release still need %s and there is %s in cash.%s" % (usd(go, cur), usd(ca["cash"], cur), more_))
        elif go + gx > ca["cash"]: r.head(r.d["headline"] + " The bank may not cover it: the projects marked release still need %s that is known, and there is %s in cash.%s" % (usd(go, cur), usd(ca["cash"], cur), more_))
        elif burn > 0 and go:
            left_ = (ca["cash"] - go) / burn
            if left_ < 3: r.head(r.d["headline"] + " Paying for the projects marked release leaves %.1f months of cash." % left_)
            else: r.say("After the %s for the projects marked release, cash lasts %.1f months at the present rate." % (usd(go, cur), left_))
        if go or gx: r.rule("Our own check: the headline warns when the release leaves less than 3 months of cash (starting value).")
        if rest or dark: r.limit("The runway does not take off the money still to be spent on projects that are not frozen: %s%s. If your monthly costs leave that out, the cash ends sooner." % (usd(rest, cur) + " known" if rest else "none known", ", and %d with no spend in the file and budgets of %s" % (len(dark), usd(db, cur)) if dark else ""))
        if ow and burn > 0 and ow["cur"] == cur:
            soon = ow["late"] - ow["over90"]
            if soon > 0: rw.insert(1, ["If the %s that is up to 90 days late comes in" % usd(soon, cur), usd(burn, cur), "%.1f months" % ((ca["cash"] + soon) / burn), "not in the bank yet"])
            if ow["over90"] > 0: rw.insert(2 if soon > 0 else 1, ["If every overdue invoice is paid, also the %s over 90 days late" % usd(ow["over90"], cur), usd(burn, cur), "%.1f months" % ((ca["cash"] + ow["late"]) / burn), "do not plan on this one"])
            r.limit("The cases with overdue money count it twice if your monthly income already includes those payments. Plan on the first line.")
        elif ow and ow["cur"] != cur: r.limit("The unpaid invoices are in another currency, so they were not added to the cash runway.")
        if not load("OWED"): r.limit("No unpaid invoices were loaded, so money that clients owe is not shown here. If there is a file with them, run it first and then run this again.")
        r.say("Cash as it stands: %s.%s" % ("not running down" if burn <= 0 else "%.1f months" % (ca["cash"] / burn), " That is before the project money still to be spent: %s%s." % (usd(rest, cur) + " known" if rest else "none known", ", and up to %s where the spend so far is unknown" % usd(db, cur) if db else "") if rest or db else "")); r.fact("runway", None if burn <= 0 else round(ca["cash"] / burn, 1))
        r.table("Cash runway", ["Case", "Cash used a month", "Lasts", "Note"], rw); r.rule("Starting value: runway cases at 10 and 20 percent less income. Unpaid invoices count when they were loaded in the last 45 days.")
    else: r.limit("Give the cash in the bank, monthly income and monthly costs to see how long cash lasts.")
    r.fact("tracker", len(rows)); r.fact("decisions", [[x[1], x[5]] for x in rows]); r.evidence("Gate KPI Integrity", "%d of %d projects have money out on a gate that is not met." % (len(past), len(rows))); r.evidence("Tier Structure Adoption", "%d projects mapped to tiers by size." % len(rows))
    r.limit("Gate colours come from your file. This cannot check whether the gate numbers were fixed before the work began.")
    r.rule("Published: tier 1 up to $25,000, tier 2 up to $100,000, tier 3 up to $500,000, tier 4 above. Money is released after two green readings and frozen after two red ones. Tier 4 also needs 12 months of cash. Spend alert at 10 percent over plan.")
    top = [d for d in t.rows if d.get("_v") == "FREEZE"] or [d for d in t.rows if d.get("_v") in ("HOLD", "NO EVIDENCE")]
    if top: x = max(top, key=lambda d: d["_left"]); r.next("Bring \"%s\" to the next monthly capital review and decide: fix, hold or stop." % cell(x["name"]), (x.get("owner") if not blank(x.get("owner")) else "") or Sug("CFO"), today + dt.timedelta(days=30) if x["_v"] != "FREEZE" else today + dt.timedelta(days=7), x["name"])
    return r, t

# ---------------------------------------------------------------- Module 10
CH = {"name": ["change", "rollout", "name", "project"], "people": ["people affected", "people", "users", "headcount"], "groups": ["teams", "team", "groups", "who"], "live": ["go live", "go live date", "launch", "launch date", "date"], "cust": ["customer facing", "affects customers"], "target": ["target users", "should use it"], "active": ["active users", "really using it", "using it"], "sent": ["sentiment", "mood"], "owner": ["owner", "lead", "sponsor"]}
def m10(files, a, today):
    t = Table(files[0], CH, ["name", "live"], a["map"], a["dates"]); r = Result("M10", "Change Enablement Sprint", today, files); slow = dimband("Change Advocacy") == "red"; loud = dimband("Communication Consistency") == "red"; wk = 8 if slow else 4; low = fact("M11", "pulse_ok") is False; plan = []; red = []; small = 0; act = []; spans = []; partly = []
    if slow: r.read("M01", "Change Advocacy is red: 8 weeks of preparation and a visible executive sponsor are required.")
    if loud: r.read("M01", "Communication Consistency is red: send each message by email, chat, team meeting and notice board.")
    if low: r.read("M11", "Survey response is under 80 percent, so no extra surveys are added.")
    for d in t.rows:
        g = t.date(d, "live"); n = num(d.get("people"))
        if not g: r.limit("\"%s\" has no readable go-live date." % cell(d["name"])); continue
        if n is not None and n <= 10 and yes(d.get("cust")) is not True and not (t.has("cust") and yes(d.get("cust")) is None): small += 1; continue
        if n is not None and n <= 10 and t.has("cust") and yes(d.get("cust")) is None: r.limit("The file does not say whether \"%s\" affects customers, so it stays in the plan." % cell(d["name"]))
        st0 = g - dt.timedelta(weeks=wk); spans.append((st0, g + dt.timedelta(days=30), d)); short = (g - today).days < wk * 7 and g > today
        steps = [(st0 if st0 >= today or g <= today else today, "Say why it changes, who is affected and what stays the same" + (", from the executive sponsor" if slow else "")), (g - dt.timedelta(days=7), "Short how-to per task, 3 to 5 minutes each"), (g, "Go live. Say where to get help")]
        steps += [(g + dt.timedelta(days=x), "Day %d: %s" % (x, y)) for x, y in ((7, "ask how it is going and fix what blocks people"), (30, "measure who really uses it, from system logs"), (90, "confirm it has stuck, or plan a second round"))]
        for when, what in steps:
            if when >= today - dt.timedelta(days=0): plan.append((when, d["name"], what if not (low and "ask how" in what) else "Day 7: watch usage and ask team leads. No survey, because response is too low", d.get("owner", "")))
        if short: act.append("\"%s\" goes live in %d days and needs %d weeks of preparation. Move it to %s or accept a rough start." % (cell(d["name"]), (g - today).days, wk, (today + dt.timedelta(weeks=wk)).isoformat()))
        tu, au = num(d.get("target")) or n, num(d.get("active"))
        if au is None: partly.append((d["name"], "who is using it"))
        if au is not None and tu:
            w = worse(au / tu * 100, a.get("goal") or 80); b = band3(w); age = (today - g).days
            if age > 30 and b == "red": red.append([d["_row"], d["name"], pct(au / tu * 100), "%d days" % age]); r.signal("Adoption metrics signal", "red", cell(d["name"]))
            elif age >= 0 and b != "green": r.say("%s: %s of target users after %d days." % (cell(d["name"]), pct(au / tu * 100), age))
    if not plan and not red and not spans and not small: raise Err("no change in the file has a readable date")
    if not spans and small:
        r.head("No formal plan is needed. All %d changes affect 10 people or fewer and no customers." % small); r.fact("dates", []); r.fact("failed_adoption", []); r.track("changes", "changes", [(d["name"], "") for d in t.rows], [], ["who is using it"] if t.has("active") else [], (), partly); r.rule("Published: formal plans start above 10 people or with any customer impact.")
        if not t.has("cust"): r.say("No column says whether customers are affected. If one of these changes reaches customers, it needs a plan.")
        return r, t
    clash = []
    for i, (s1, e1, d1) in enumerate(spans):
        for s2, e2, d2 in spans[i + 1:]:
            both = set(x.strip().lower() for x in re.split(r"[,;/]", d1.get("groups", "")) if x.strip()) & set(x.strip().lower() for x in re.split(r"[,;/]", d2.get("groups", "")) if x.strip())
            if both and s1 <= e2 and s2 <= e1 and min(e1, e2) >= today: clash.append([d1["name"], d2["name"], ", ".join(sorted(both)), "%s to %s" % (max(s1, s2), min(e1, e2))])
    r.head(act[0] if act else "%s was launched and too few people use it: %s of target users." % (cell(red[0][1]), red[0][2]) if red else "%d changes planned with %d weeks of preparation each.%s" % (len(spans), wk, " %d of them hit the same people at the same time." % len({x for c in clash for x in c[:2]}) if clash else ""))
    for x in act[1:]: r.say(x)
    r.table("Launched, and too few people use it", ["Row", "Change", "Using it", "Since launch"], red); r.table("Too much at once for the same people", ["Change", "Change", "Team", "Overlap"], clash); plan.sort(key=lambda x: (x[0], x[1])); r.table("Dated plan", ["Date", "Change", "Do this", "Lead"], [[x[0].isoformat()] + list(x[1:]) for x in plan], 40)
    r.fact("dates", [[x[0].isoformat(), x[1], x[2]] for x in plan]); r.fact("failed_adoption", [x[1] for x in red])
    r.track("changes", "changes", [(d["name"], "") for d in t.rows], [(x[1], "launched, and too few people use it: %s" % x[2], next((d.get("owner") for d in t.rows if d["name"] == x[1]), ""), ["who is using it"]) for x in red], ["who is using it"] if t.has("active") else [], (), partly)
    if small: r.say("Changes too small for a plan (10 people or fewer, %s): %d." % ("no customers" if t.has("cust") else "and no column says whether customers are affected", small))
    if not t.has("active"): r.limit("No column for who is really using it, so adoption is unknown.")
    if not t.has("groups"): r.limit("No team column, so changes that hit the same people cannot be seen.")
    r.limit("Use of a tool does not prove that it helps. Compare the number it was meant to move.")
    r.rule("Published: 4 weeks of preparation, or 8 when leaders resist change. Check on days 7, 30 and 90. Usage that is red after day 30 is escalated. Formal plans start above 10 people or with any customer impact."); r.rule("Starting value: 80 percent of target users is the usage goal.")
    if red: r.next("Find out why so few people use \"%s\". Watch two people try it." % cell(red[0][1]), next((d.get("owner") for d in t.rows if d["name"] == red[0][1] and not blank(d.get("owner"))), "") or Sug("change lead"), today + dt.timedelta(days=7), red[0][1])
    elif plan: x = plan[0]; r.next("%s: %s." % (cell(x[1]), x[2]), x[3] or Sug("change lead"), x[0])
    return r, t

# ---------------------------------------------------------------- Module 11
PU = {"team": ["team", "department", "group"], "asked": ["invited", "asked", "headcount", "sent"], "ans": ["answered", "responses", "responded", "completed"], "now": ["score now", "score", "engagement", "current score", "this survey"], "prev": ["score before", "previous score", "last survey", "prior score"], "left": ["left", "leavers", "left last 12 months"]}
RO = {"role": ["role", "position", "job", "open role", "title"], "team": ["team", "department"], "open": ["opened", "open date", "posted", "date opened"], "fill": ["filled", "filled date", "date filled", "hired", "start date"], "need": ["needed by", "required by", "need date"], "proj": ["project", "for project", "funded project"]}
def m11(files, a, today):
    r = Result("M11", "People and Culture Analytics", today, files); note = None; head = []; got = 0; kinds = []; heads = {}
    if dimband("Psychological Safety Provision") == "red": r.say("People do not feel safe to report bad news, by the Module 1 score. Put that question in every survey until it improves."); r.read("M01", "Psychological Safety Provision is red.")
    if dimband("Communication Consistency") == "red": r.say("Add two questions on how well leaders communicate to the next survey."); r.read("M01", "Communication Consistency is red.")
    for x in (load("M03") or {}).get("signals", []):
        if "people metric" in x["signal"]: r.say("\"%s\" is red on the scorecard. Hold one-to-one talks sooner in the teams that fell." % cell(x["why"])); r.read("M03", "%s is red." % cell(x["why"]))
    for x in fact("M10", "failed_adoption", []): r.read("M10", "%s was launched and too few people use it." % cell(x)); r.say("\"%s\" was launched and too few people use it. Ask about it in the next survey." % cell(x))
    for f in files:
        err = None
        try: t = Table(f, PU, ["team", "asked", "ans"], a["map"], a["dates"]); kind = "p"
        except Err as e:
            err = e
            try: t = Table(f, RO, ["role", "open"], a["map"], a["dates"]); kind = "r"
            except Err as e2: raise Err("%s is neither a survey file (team, invited, answered) nor a roles file (role, opened). %s" % (os.path.basename(f), e2))
        got += 1; note = Notes((note.ts if note else []) + [t])
        if kind in kinds: raise Err("both files hold %s. Put them into one file, because the second would replace the first." % ("survey results" if kind == "p" else "open roles"))
        kinds.append(kind)
        if kind == "p":
            silent = [d for d in t.rows if num(d["ans"]) is None or num(d["asked"]) is None]; cnt_ = [d for d in t.rows if d not in silent]; A = sum(num(d["asked"]) or 0 for d in cnt_); B = sum(num(d["ans"]) or 0 for d in cnt_)
            if silent: r.say("The number of people invited or of answers is missing for: %s. Those teams are left out of the response rate." % ", ".join(cell(d["team"]) for d in silent[:10]))
            if not cnt_: raise Err("no team has a number of answers yet")
            if A <= 0: raise Err("nobody was invited according to this file")
            if B > A: raise Err("more people answered than were invited. Check the two columns.")
            rate = B / A * 100; r.fact("pulse_rate", round(rate, 1)); r.fact("pulse_ok", rate >= 80); r.evidence("Pulse Survey Operability", "Response rate %s." % pct(rate)); hid = 0; mv = []
            if rate < 80: r.signal("Pulse response rate", round(rate, 1), "Under the 80 percent floor.")
            for d in cnt_:
                n = num(d["ans"]) or 0; s, p = num(d.get("now")), num(d.get("prev"))
                if n < 5: hid += 1; continue
                rr = n / num(d["asked"]) * 100 if num(d["asked"]) else 0
                if s is not None and p: w = worse(s, p); mv.append([w, d["team"], "%g" % p, "%g" % s, band3(w).upper(), pct(rr), "under 80% answered, so do not act on it" if rr < 80 else ""])
            mv.sort(key=lambda x: -x[0]); fell = [x for x in mv if x[4] != "GREEN" and not x[6]]
            head.append("Only %s answered, under the 80%% floor, so do not act on these scores yet." % pct(rate) if rate < 80 else "%s answered.%s" % (pct(rate), " %s fell most, from %s to %s." % (cell(fell[0][1]), fell[0][2], fell[0][3]) if fell else " Every team is too small to show, so nothing can be said about any team." if not mv and hid and hid == len(cnt_) else " There is no earlier score to compare with." if not mv else " No team that can be shown fell by 5% or more." if hid else " No team fell by 5% or more."))
            r.table("Teams, biggest fall first", ["Team", "Before", "Now", "Colour", "Answered", "Note"], [x[1:] for x in mv], 25)
            if hid: r.say("Teams with fewer than five answers, hidden to protect people: %d. A hidden team may have fallen. Talk to those teams in person." % hid)
            if t.has("left"):
                L = [(num(d["left"]) / num(d["asked"]) * 100, d) for d in t.rows if num(d.get("left")) is not None and (num(d["asked"]) or 0) >= 5 and (num(d["ans"]) or 0) >= 5]; allr = sum(num(d.get("left")) or 0 for d in cnt_) / A * 100; hi = [[d["team"], pct(x)] for x, d in sorted(L, key=lambda y: -y[0]) if x > allr * 1.5 and x > 0]
                r.rule("Starting value: a team is named when it loses people 1.5 times as fast as the company.")
                r.table("Teams that lose people fastest (company: %s)" % pct(allr), ["Team", "Left in 12 months"], hi, 8)
            if rate < 80: r.next("Tell people what changed because of the last survey, then ask again. Do not add more surveys.", Sug("Head of People"), today + dt.timedelta(days=14))
            elif fell: r.next("Ask the %s team what changed, within 48 hours." % cell(fell[0][1]), Sug("team lead"), today + dt.timedelta(days=2))
        else:
            T = [(y - x).days for d in t.rows if (x := t.date(d, "open")) and (y := t.date(d, "fill")) and y >= x]; av = st.median(T) if T else None; slip = []; op = []
            for d in t.rows:
                x = t.date(d, "open")
                if not x or t.date(d, "fill"): continue
                age = (today - x).days; past = av is not None and age > av; due = x + dt.timedelta(days=round(av)) if av is not None and not past else None; need = t.date(d, "need"); k = (due - need).days if due and need else (today - need).days if past and need else None; op.append([d["role"], d.get("team", ""), age, "past the usual %d days, so ask" % round(av) if past else due.isoformat() if due else "unknown"])
                if k and k > 0: slip.append((k, d, due))
            slip.sort(key=lambda x: -x[0]); r.fact("open_roles", len(op)); r.fact("late_projects", [[d.get("proj"), k, d["role"]] for k, d, _ in slip if not blank(d.get("proj"))]); r.fact("late_open", [d["role"] for _, d, due in slip if not due])
            if av is None: r.limit("No filled roles with dates, so time to fill is unknown and nothing can be forecast.")
            else:
                r.fact("time_to_fill", av); r.say("Usual time to fill a role: %d days (the middle value of %d filled roles)." % (round(av), len(T)))
                if len(T) < 5: r.limit("Time to fill rests on %d filled roles only." % len(T))
            r.track("roles", "open roles", [(d["role"], "filled" if t.date(d, "fill") else "") for d in t.rows], [(d["role"], "will be about %d days late" % k if due else "already %d days late, with no date in sight" % k, "", []) for k, d, due in slip])
            wt = lambda q: cell(q[1].get("proj")) if not blank(q[1].get("proj")) else "The team"
            head.append(("%s waits on a %s you will not have until about %s, %d days late." % (wt(slip[0]), cell(slip[0][1]["role"]), slip[0][2].isoformat(), slip[0][0]) if slip[0][2] else "%s waits on a %s that is already %d days late. The role has been open longer than usual, so no date can be forecast." % (wt(slip[0]), cell(slip[0][1]["role"]), slip[0][0])) if slip else ("Open roles: %d. None is forecast to miss its date." if av is not None else "Open roles: %d. Nothing can be forecast, because no filled role in the file has both dates.") % len(op) + (" %d of them %s already been open longer than usual, so ask for a real date." % (len(L_), "has" if len(L_) == 1 else "have") if (L_ := [x for x in op if x[3].startswith("past")]) else ""))
            r.table("Projects that will slip because of hiring", ["Role", "Project", "Needed by", "Likely filled", "Days late"], [[d["role"], d.get("proj", ""), t.date(d, "need").isoformat(), due.isoformat() if due else "no forecast, open longer than usual", k] for k, d, due in slip]); r.table("Open roles", ["Role", "Team", "Days open", "Likely filled"], op, 20)
            if slip and not r.d["next"]: r.next("Move the date of the project or bring in cover for the %s role." % cell(slip[0][1]["role"]), Sug("hiring manager"), today + dt.timedelta(days=7))
    for k_, h_ in zip(kinds, head): heads["survey results" if k_ == "p" else "open roles"] = h_
    r.d["heads"] = heads
    if "p" not in kinds: keep(r, ["pulse_rate", "pulse_ok"], [], ("Pulse response rate",), "survey results")
    if "r" not in kinds: keep(r, ["open_roles", "late_projects", "late_open", "time_to_fill"], ["roles"], (), "open roles")
    r.head(" ".join(head)); r.rule("Published: 80 percent response floor, team leads review within 48 hours, time to fill moves project dates."); r.rule("Our own limit: groups under five answers are hidden in every table, and no person is ever scored."); r.limit("Scores show how people answered, not why."); r.rule("If you track representation or pay equity, use it to look for problems and get employment counsel before tying it to anyone's job or pay.")
    return r, note

# ---------------------------------------------------------------- Module 12
DA = {"name": ["data", "data set", "dataset", "data asset", "what", "name"], "system": ["system", "where", "stored in", "tool", "location"], "personal": ["personal", "personal data", "about people"], "whose": ["about whom", "whose", "people type"], "tier": ["tier", "classification", "label"], "pia": ["privacy review", "pia", "privacy review done", "assessed"], "live": ["live", "in use", "status"], "ai": ["used by ai", "ai use", "ai tool"], "owner": ["owner", "data owner"]}
RK = {"risk": ["risk", "threat", "scenario"], "like": ["likelihood", "probability", "chance"], "imp": ["impact", "damage"], "owner": ["owner"], "due": ["due", "due date", "fix by"]}
TIERS = ["Public", "Internal", "Confidential", "Restricted"]; HOW = {"Public": "no limits", "Internal": "normal access control", "Confidential": "encrypt, access by role", "Restricted": "strongest encryption, need to know only, log every access"}
def m12(files, a, today):
    r = Result("M12", "Cyber, Data Privacy and Security", today, files); note = None; head = []; red = dimband("Compliance Baseline") == "red"; kinds = []; heads = {}
    if red: r.read("M01", "Compliance Baseline is red, so customer personal data counts as Restricted.")
    for f in files:
        try: t = Table(f, RK, ["risk", "like", "imp"], a["map"], a["dates"]); kind = "k"
        except Err: t = Table(f, DA, ["name", "system"], a["map"], a["dates"]); kind = "d"
        note = Notes((note.ts if note else []) + [t])
        if kind in kinds: raise Err("both files hold %s. Put them into one file, because the second would replace the first." % ("risks" if kind == "k" else "data sets"))
        kinds.append(kind)
        if kind == "k":
            R = []
            for d in t.rows:
                w = {"very low": 1, "rare": 1, "minor": 1, "low": 1, "unlikely": 2, "medium": 3, "med": 3, "moderate": 3, "possible": 3, "likely": 4, "major": 4, "high": 5, "very high": 5, "severe": 5, "critical": 5, "certain": 5, "almost certain": 5}; x = num(d["like"]); y = num(d["imp"]); x = w.get(norm(d["like"])) if x is None else x; y = w.get(norm(d["imp"])) if y is None else y
                if x is None or y is None or not (1 <= x <= 5 and 1 <= y <= 5): r.limit("Risk \"%s\" needs likelihood and impact from 1 to 5." % cell(d["risk"])); continue
                R.append((x * y, d))
            R.sort(key=lambda z: -z[0]); r.table("Risks, worst first", ["Risk", "Score of 25", "Owner", "Fix by"], [[d["risk"], "%g" % s, d.get("owner") or "NO OWNER", t.date(d, "due").isoformat() if not blank(d.get("due")) and t.date(d, "due") else d.get("due") or "NO DATE"] for s, d in R]); r.fact("risks", len(R)); r.evidence("Threat Model Currency", "%d risks scored, %d with an owner." % (len(R), sum(not blank(d.get("owner")) for _, d in R)))
            r.track("risks", "risks", [(d["risk"], "") for d in t.rows], [(d["risk"], "nobody owns the fix", "", ["owner"]) for _, d in R if blank(d.get("owner"))], ["owner"] if t.has("owner") else [])
            lt = sorted(((today - g).days, d) for _, d in R if (g := t.date(d, "due") if not blank(d.get("due")) else None) and g < today); lt.sort(key=lambda q: -q[0])
            if lt: r.say("Past their fix date: %s." % "; ".join("%s, %d days" % (cell(d["risk"]), n_) for n_, d in lt[:10])); r.fact("risks_late", len(lt)); r.d["next"] or r.next("Fix \"%s\", or agree a new date. It is %d days past the date in the file." % (cell(lt[0][1]["risk"]), lt[0][0]), (lt[0][1].get("owner") if not blank(lt[0][1].get("owner")) else "") or Sug("security lead"), today + dt.timedelta(days=7), lt[0][1]["risk"])
            if R: head.append("Top risk: %s." % cell(R[0][1]["risk"])); heads["risk list"] = head[-1]
            continue
        rows = []; nopia = []; low = []; unk = []; guess = 0; dead = []; partly = []; stopai = []; cnt = {}; oddl = []
        for d in t.rows:
            n = norm(d["name"] + " " + d.get("whose", "")); pers = yes(d.get("personal")); why = ""
            if re.search(r"(?<!machine )(?<!system )(?<!server )(?<!equipment )(?<!client )(?<!customer )(?<!account )(?<!site )(?<!project )(?<!business )(?<!pipeline )\bhealth\b|\bhealthcare\b|medical|\bpatients?\b|\bpayments?\b|(?<!business )(?<!score )(?<!report )(?<!time )(?<!job )\bcards?\b|cardholder|bank account|social security|\bssns?\b|passport|trade secret|password|biometric|(?<!business )(?<!excel )(?<!spreadsheet )(?<!sheet )(?<!pricing )(?<!price )\bformulas?\b|\bformulations?\b|\brecipes?\b", n): T = 3; why = "the name points to health, payment, identity or trade secrets"
            elif re.search(r"financ|invoice|contract|payroll|salary|customer|client|pricing|legal|employee|personnel|hr\b", n) or pers: T = 2; why = "financial, contract or personal data"
            elif re.search(r"marketing|published|brochure|website|press|public", n): T = 0; why = "meant to be public"
            elif re.search(r"operat|schedule|process|inventory|internal|project|procedure", n): T = 1; why = "day-to-day business data"
            else: T = 1; why = "not recognised, so check it"; unk.append(d["name"])
            if red and (pers or (yes(d.get("personal")) is None and re.search(r"contact|address|list|record|profile|email|phone|personal", n))) and re.search(r"customer|client|patient|consumer", n) and T < 3: T = 3; why = "customer personal data while compliance is red"
            lb = norm(d.get("tier")); have = next((i for i, x in enumerate(TIERS) if norm(x) == lb), None)
            if have is None and lb: have = 3 if re.search(r"secret|restricted|highly|sensitive|critical|regulated", lb) else 2 if re.search(r"confidential|private", lb) else 1 if re.search(r"internal", lb) else 0 if re.search(r"^(public|open)\b", lb) else 1 if lb == "low" else 2 if lb in ("medium", "moderate") else 3 if lb == "high" else None
            if have is None and lb and not blank(lb): oddl.append(cell(d["tier"])); have = 2
            if have is not None and have < T: low.append([d["_row"], d["name"], TIERS[have], TIERS[T]])
            T = max(T, have if have is not None else 0); cnt[T] = cnt.get(T, 0) + 1; al = alive(d.get("live")); live = al is not False; guess += al is None; dead += [d["name"]] if retired(d.get("live")) else []; pia = yes(d.get("pia"))
            if T >= 2 and live and pia is not True: nopia.append([d["_row"], d["system"], d["name"], TIERS[T], "no" if pia is False else "not recorded"])
            au = d.get("ai", ""); usesai = yes(au) or (yes(au) is None and not blank(au) and not re.search(r"^(no|not|none|never|without|nothing)\b", norm(au)))
            if T == 3 and usesai and d["name"] not in dead: stopai.append([d["_row"], au if yes(au) is None else "AI on " + d["system"], d["name"], d["system"]])
            rows.append((T, [d["_row"], d["name"], d["system"], TIERS[T], HOW[TIERS[T]], why]))
        rows.sort(key=lambda x: -x[0]); r.table("AI and connections to pause, because of the data they touch", ["Row", "AI use", "Data", "System"], stopai); r.table("Live without a privacy review", ["Row", "System", "Data", "Tier", "Review"], nopia); r.table("Labelled too low", ["Row", "Data", "Label now", "Should be"], low); r.table("Every data set and how to handle it", ["Row", "Data", "System", "Tier", "Handling", "Because"], [x[1] for x in rows], 40)
        head.append("%d data sets: %d Restricted, %d Confidential. %d live systems hold sensitive data with no privacy review on record.%s" % (len(rows), cnt.get(3, 0), cnt.get(2, 0), len({norm(x[1]) for x in nopia}), " AI uses to pause: %d." % len(stopai) if stopai else ""))
        r.fact("tiers", {TIERS[k]: v for k, v in cnt.items()}); r.fact("restricted_systems", sorted({x[1][2] for x in rows if x[0] == 3})); r.evidence("Data Classification Enforcement", "%d data sets placed in tiers, %d were labelled too low." % (len(rows), len(low))); r.evidence("PIA Gating", "%d sensitive data sets are live without a recorded privacy review." % len(nopia))
        r.track("data sets", "data sets", [(d["name"], "retired" if d["name"] in dead else "") for d in t.rows], [(x[2], "live with no privacy review on record (%s)" % x[1], "", ["privacy review"]) for x in nopia], ["privacy review"] if t.has("pia") else [])
        heads["data list"] = head[-1]
        if not t.has("live"): r.say("Assumed, not read: no column says which data sets are in use, so all %d were counted as live." % len(rows))
        elif guess: r.say("Assumed, not read: %d data sets do not say whether they are in use, or use a word that was not understood, so they were counted as live." % guess)
        if dead: r.say("No longer in use, so not counted as live: %s. Check that the data is deleted or locked away." % ", ".join(cell(x) for x in dead[:8]))
        if nopia: r.signal("PIA status signal", "event", "%d open privacy reviews." % len(nopia))
        inv = fact("M04", "tools", []); miss = [x for x in inv if norm(x) not in {norm(d["system"]) for d in t.rows}]
        if miss: r.read("M04", "The tool list has %d tools." % len(inv)); r.say("Tools in your Module 4 list with no data recorded here: %s." % ", ".join(cell(x) for x in miss[:12]))
        reg = [x[0] for x in fact("M07", "ai_uses", [])]
        if reg:
            seen = " ; ".join(norm(d.get("ai")) for d in t.rows); un = [x for x in reg if norm(x) not in seen]; r.read("M07", "The AI register holds %d uses." % len(reg))
            if un: r.say("AI uses in the Module 7 register with no data recorded here: %s." % ", ".join(cell(x) for x in un[:12]))
        if oddl: r.say("These labels were not understood, so the data was put in Confidential or higher: %s. Say which of the four tiers each one means." % ", ".join(dict.fromkeys(oddl)))
        if unk: r.limit("Not recognised and set to Internal until someone checks: %s." % "; ".join(cell(x) for x in unk[:8]))
        if stopai: r.next("Pause \"%s\" until the data owner has assessed it." % cell(stopai[0][1]), Sug("security lead"), today, stopai[0][2])
        elif nopia: r.next("Do the privacy review for %s first." % cell(nopia[0][1] if not blank(nopia[0][1]) else nopia[0][2] or "row %d" % nopia[0][0]), Sug("security lead"), today + dt.timedelta(days=14))
    if True:
        r.d["heads"] = heads
        if "d" not in kinds: keep(r, ["tiers", "restricted_systems"], ["data sets"], ("PIA status signal",), "data list")
        if "k" not in kinds: keep(r, ["risks", "risks_late"], ["risks"], (), "risk list")
    team = a.get("team") or {}
    need = ["incident lead", "backup lead", "system owner", "legal contact", "insurer contact", "communications"]; miss = [x for x in need if not team.get(x)]
    if team or a.get("incident"):
        w = lambda k: team.get(k) or "NOT NAMED"
        r.table("First hour and first day, if something happens", ["When", "Do this", "Who"], [["0 to 15 min", "Confirm it is real. Rate it critical, high, medium or low", w("incident lead")], ["15 to 30 min", "Critical or high: cut the affected system off", w("system owner")], ["30 to 60 min", "Save logs and copies. Write down times", w("system owner")], ["Hour 1 to 4", "Find what was reached and how many people it affects", w("incident lead")], ["Hour 1 to 4", "Call the lawyer. They decide who must be told and by when", w("legal contact")], ["Hour 4 to 24", "Remove the cause. Tell staff what to do and not do", w("communications")], ["Hour 4 to 24", "Tell the insurer", w("insurer contact")]]); r.fact("incident_gaps", miss)
        if miss: r.say("Names missing from the incident sheet: %s. Fill them in before you need them." % ", ".join(miss))
        r.evidence("Incident Response Readiness", "%d of %d incident roles are named." % (len(need) - len(miss), len(need)))
    if not (team or a.get("incident")): keep(r, ["incident_gaps"], (), (), "incident sheet")
    if not head: head.append("Incident sheet ready." if not miss else "The incident sheet still misses %d of %d names." % (len(miss), len(need)))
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
for _n, _k, _v in (("AIF", "bowner", ["lead", "business lead", "business mgr", "business manager"]), ("DEALS", "next", ["to do"]), ("DEALS", "amount", ["val"]), ("DEALS", "lost", ["declined reason", "decline reason"]), ("DEALS", "owner", ["assigned to", "account manager"]), ("KPIS", "owner", ["account manager", "acct mgr", "assigned to"]), ("PROJ", "owner", ["account manager", "assigned to", "project manager"])): ALSO.setdefault(_n, {}).setdefault(_k, []).extend(_v)
for _n, _d in ALSO.items():
    for _k, _v in _d.items(): globals()[_n][_k] += ["=" + _x for _x in _v]
def _t(**k): return {f: t for t, fs in k.items() for f in fs.split()}
for _f, _d in ((DEALS, _t(n="amount days", d="created close closed entered posted", t="name stage", w="status")), (SOPS, _t(d="review", n="people", t="name area owner code", w="written")), (KPIS, _t(t="metric owner", n="target amber red")), (CUST, _t(t="name", d="updated")), (TOOLSF, _t(t="name owner", n="cost")),
    (CL, _t(t="name owner", n="rev u1 u2 u0 nps late", s="sat", c="out", d="start first renew", w="status")), (OW, _t(t="name", n="open amount paid days", d="due date", w="status")), (EARN, _t(t="line type", n="amount")), (AIF, _t(t="name", y="connects auto review personal restricted", n="roi ready sens err effort base acc inc")),
    (PROJ, _t(t="name owner", n="budget spent plan tier", c="c1 c2", y="rel rev ai", w="state")), (CH, _t(t="name owner groups", n="people target active", d="live", y="cust")), (PU, _t(t="team", n="asked ans now prev left")), (RO, _t(t="role team", d="open fill need")), (DA, _t(x="name", t="system", k="tier", y="personal pia")), (RK, _t(t="risk owner", d="due"))): TYPES[id(_f)] = _d
for _f, _d in ((DEALS, {"close": "the expected close date", "next": "the next step", "entered": "the date the present stage began"}), (CL, {"u2": "usage or orders now", "u1": "usage or orders before", "out": "an outcome or health colour", "late": "days late in paying", "nps": "an NPS or satisfaction score"}), (OW, {"due": "the due date"}),
    (SOPS, {"review": "the last review date", "people": "how many people can do it", "written": "written or draft"}), (AIF, {"auto": "runs by itself or on a schedule", "account": "personal or company account", "connects": "connected to company systems", "review": "a person reviews the output", "personal": "personal data", "restricted": "restricted data", "inc": "incidents in the last 30 days"}),
    (PROJ, {"spent": "spent so far", "plan": "planned spend to date", "c1": "the previous checkpoint colour", "c2": "the latest checkpoint colour", "rel": "money already released", "state": "whether it is active, stopped or finished"}), (CH, {"people": "people affected", "live": "the go-live date", "cust": "customers affected", "active": "people really using it"}), (PU, {"prev": "the earlier score", "now": "the present score"}),
    (RO, {"need": "the date needed", "proj": "the project that waits"}), (DA, {"personal": "personal data yes or no", "tier": "the classification", "pia": "privacy review done", "ai": "which AI uses it"}), (RK, {"due": "the due date"})): WANT[id(_f)] = _d
WANT[id(DEALS)]["days"] = "the days in the present stage"
