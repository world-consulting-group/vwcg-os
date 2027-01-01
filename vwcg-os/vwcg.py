#!/usr/bin/env python3
# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""VWCG OS free edition. Python 3.8+, standard library only, no network. Data stays in ./vwcg-os-data

  look FILE...                 which module can use this file
  run M06 FILE [options]       run a module tool: M02 to M12, or OWED for unpaid invoices
  vision vision.json           check the one-page vision (Module 1)
  init | questions M01 | score answers.json [--second other.json] | report | compare
  ai-check use.json            one AI use, one ruling
  chain                        how one finding changes the other modules
  since [FILE] [--start D]     what was fixed, what is still open and what is new since an earlier run
  week | friday | month | quarter [--start DATE]
  work [sync | start N --owner NAME | close N --result met|missed --by NAME | drop N --reason TEXT]
  action [add "TEXT" --owner NAME --by DATE | done N|M06 --checked NAME | carry N --reason TEXT --by NEWDATE]
  exception [add --rule R --reason W --asked A --approved B --end DATE]
  page                         one web page with everything, to open or print
Options for run: --map field="Column name"  --dates dmy|mdy  --inventory (M04)  --names A,B (M04)  --window DAYS (M05)
  --early "Stage,Stage" --proposal "Stage" --won "Stage" --lost "Stage" --open "Stage" (M06): what your stage names mean. --open: a deal is open there and has no age limit
  --sells software|services|quotes|government|other (M06)  what the company sells, so that deals without a closing date can be judged by age    --trade "NAME or NAICS number" for government
  --ignore "Column;Column"     these columns fit no field, so they do not keep a result from being final
  --places FILE (M02) the area of each procedure, as JSON    --target N (M06) sales velocity per day that you want  --cash N --income N --costs N (M08)  --goal N (M10)  --team team.json (M12)
  --today DATE                 count days to this date: your own date, or for last month's file the day it was made. The newer run stays the current one
  --example                    show the week, chain or page of the invented example, which is kept apart in vwcg-os-data-example
  --newest left|right (M03)    where the newest reading stands, when the headings do not say
  --nps answer|score (M05)     whether NPS values from 0 to 10 are single survey answers or scores from -100 to 100
  --dot thousands|decimals     what the dot means in amounts such as 1.234
  --goal N (M10)               share of target users that counts as used, 80 unless you say otherwise
"""
import argparse, contextlib, datetime, hashlib, json, os, re, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import running, toolkit, tools
from toolkit import Err
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = "vwcg-os-data"
def setdata(p):
    """Example runs live in their own folder, so that an invented company never mixes with a real one."""
    global DATA
    DATA = toolkit.DATA = running.DATA = tools.DATA = p
EXAMPLE_DAY = datetime.date(2026, 12, 29)   # the sample has fixed dates, so its days are counted to this one and it reads the same next year
def _same(f):
    with open(f, "rb") as h: return h.read().replace(b"\r", b"").replace(b"\xef\xbb\xbf", b"").strip()
def is_example(f):
    """True for an example file and for an unchanged copy of one, wherever it stands."""
    if not os.path.isfile(f): return False
    x = _same(f); d = os.path.join(HERE, "example")
    return any(x == _same(os.path.join(r, n)) for r, _, ns in os.walk(d) for n in ns)
def apart():
    """Versions before 1.3 kept the invented example among real results. What is certainly from the example moves to its own folder."""
    D0 = "vwcg-os-data"; X = os.path.join("vwcg-os-data-example", "saved-by-an-older-version"); ex = os.path.join(HERE, "example", "files"); n = 0
    if not os.path.isdir(D0) or not os.path.isdir(ex): return ""
    words = {f: _same(os.path.join(ex, f)).decode("utf-8", "replace") for f in os.listdir(ex)}
    def mine(d):
        """True when every file has the name of an example file and every name in the result stands in it."""
        if "version" in d or not d.get("files") or not all(f in words for f in d["files"]): return False
        t = {c.strip().strip('"') for f in d["files"] for l in words[f].split("\n") for c in re.split("[,;]", l)} | {" ".join(words[f] for f in d["files"])}; al = [v[0] for s in (d.get("track") or {}).values() for v in s.get("all", {}).values() if s.get("label") != "process areas"]
        if not al:   # 1.0 kept no list of names, so they are taken from the tables
            key = ("Metric", "Deal", "Project", "Line", "Team", "Role", "Customer", "Client", "Use", "Change", "Procedure", "Data", "Risk"); al = [str(r[i]) for tb in d.get("tables", []) for i in [next((i for i, c in enumerate(tb["cols"]) if c in key and (c != "Change" or i < 2)), None)] if i is not None for r in tb["rows"] if str(r[i]) not in ("Reported earnings", "Adjusted earnings", "(blank)", "")]
        whole = next(x for x in t if "\n" in x); return len(set(al)) >= 2 and all(x in t or "," in x and x in whole for x in al)
    for r, _, ns in list(os.walk(D0)):
        for f in ns:
            p = os.path.join(r, f)
            if not f.endswith(".json") or os.path.basename(os.path.dirname(p)) not in ("results", "history", "rounds"): continue
            d = toolkit.rd(p)
            if mine(d) or os.path.basename(r) == "rounds" and "Example Fabrication" in str(d.get("company")):
                q = os.path.join(X, os.path.relpath(p, D0)); os.makedirs(os.path.dirname(q), exist_ok=True); os.replace(p, q); n += 1
    if n and os.path.isdir(os.path.join(X, "rounds")) and not os.listdir(os.path.join(D0, "rounds")) and os.path.exists(os.path.join(D0, "work.json")): os.replace(os.path.join(D0, "work.json"), os.path.join(X, "work.json"))
    return "%d saved results of the invented example stood among yours, from an older version. They were moved to %s." % (n, X) if n else ""
def pick_folder(files):
    ex = [is_example(f) for f in files if os.path.isfile(f)]
    if any(ex) and not all(ex): raise Err("one of these files belongs to the invented example company and another does not. Run them apart.")
    setdata("vwcg-os-data-example" if any(ex) else "vwcg-os-data")
MODS = json.load(open(os.path.join(HERE, "data", "modules.json"), encoding="utf-8"))
SAFETY_PB = {"PB-M07-02", "PB-M12-02", "PB-M12-03"}
AERI = "AI Readiness Index block (weight 0.40)"
DNA = "Leadership DNA Radar block (weight 0.30)"
SEC = [s["name"] for s in MODS["M01"]["secondary"]]
EVIDENCE_CAP = 3.5
SAFETY_CELLS = {"M01|Data Hygiene", "M01|Compliance Baseline"}

def base(s): return re.sub(r"\s*\(.*?\)", "", s).strip()
def dims(m): return MODS[m]["dims"]
def owner_of(m, d): return m + "|" + d
def rawband(x, lo, hi): return "red" if x < lo else ("amber" if x <= hi else "green")

def band(x, lo, hi, margin, prev=None, today=None):
    """Published damping: a colour moves only past the edge by the margin, or after two scorings in a row. Two on one day count as one."""
    new = rawband(x, lo, hi)
    if not prev or prev["band"] == new: return new, False
    order = ["red", "amber", "green"]
    up = order.index(new) > order.index(prev["band"])
    edge = {("red", True): lo, ("amber", True): hi, ("amber", False): lo, ("green", False): hi}[(prev["band"], up)]
    if abs(x - edge) >= margin - 1e-9 or prev.get("raw") == new and prev.get("day", "") != today: return new, False
    return prev["band"], True

def carry(rs):
    """What still holds from all earlier rounds: the last AI gate and the last colour of every cell, whichever round held them."""
    p = {"cells": {}, "aeri": None}
    for r in rs:
        p["cells"].update({k: dict(c, day=r["date"]) for k, c in (r.get("cells") or {}).items()}); p["aeri"] = dict(r["aeri"], day=r["date"]) if r.get("aeri") else p["aeri"]
        p["scorer"] = r.get("scorer") or p.get("scorer", "")
    return p if rs else None
def rounds():
    p = os.path.join(DATA, "rounds")
    if not os.path.isdir(p): raise Err("no data here yet: run init first")
    return [toolkit.rd(os.path.join(p, f)) for f in sorted(os.listdir(p), key=lambda f: (int(f.split("-")[0]) if f.split("-")[0].isdigit() else 0, f)) if f.endswith(".json")]

KEYED = re.compile(r"((?:passport|licen[cs]e|account|acct|card|iban|routing|sort code|tax id|ein|policy|member|patient|employee)\W{0,3}(?:no|num|number|nr|id)?\W{0,3})(?=[A-Z0-9-]*\d)[A-Z0-9][A-Z0-9-]{4,}", re.I)   # a word that names a private number, and the number after it
def second_(a, prev):
    """True when somebody other than the scorer of the round before is named."""
    n = str(a.get("rescored_by") or "").strip(); return bool(a.get("independent_rescore") and n) and toolkit.norm(n) != toolkit.norm((prev or {}).get("scorer") or "")
def usable(ev):
    """Evidence that is empty once the private parts are out is no evidence."""
    return "" if "(removed)" in ev and len(re.findall(r"\w{2,}", ev.replace("(removed)", " "))) < 2 else ev
def validate(a, day=None):
    if not a.get("company"): raise Err("answers need a company name")
    out = {}
    for m, sc in (a.get("scores") or {}).items():
        if m not in MODS: raise Err("unknown module %s" % m)
        names = [d["name"] for d in dims(m)] + (SEC if m == "M01" else [])
        for d in sc:
            if d not in names: raise Err("%s has no dimension called '%s'" % (m, d))
        miss = [d["name"] for d in dims(m) if d["name"] not in sc]
        if m == "M01" and set(sc) == {d["name"] for d in dims(m) if d["block"] == AERI}: miss = []   # AI readiness alone needs these five and no invented rest
        if miss: raise Err("%s is incomplete, missing: %s. Score every dimension or leave the module out." % (m, ", ".join(miss)))
        out[m] = {}
        for d, v in sc.items():
            v = v if isinstance(v, dict) else {"score": v}
            s = v.get("score")
            if isinstance(s, bool) or not isinstance(s, (int, float)) or not 0 <= s <= 5: raise Err("%s / %s: score must be 0 to 5" % (m, d))
            if s * 2 != int(s * 2): raise Err("%s / %s: use half points" % (m, d))
            if m == "M03" and s != int(s): raise Err("M03 / %s: Module 3 uses whole points" % d)
            ev_ = str(v.get("evidence") or "").strip(); od_ = v.get("outside_evidence_date"); age_ = ((day or datetime.date.today()) - running.day(od_, "outside_evidence_date")).days if od_ else 0; late_ = age_ > 366
            out[m][d] = {"score": float(s), "evidence": "" if toolkit.ODD.search(ev_) else usable(re.sub(r"\b\d{3}-\d{2}-\d{4}\b|\S+@\S+\.\S+|\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,8}(?: ?[A-Z0-9]{1,3})?\b|(?<![\d$.,])\+?\(?\d(?:[ ().-]{0,2}\d){8,}(?![\d,])", lambda q: q[0] if toolkit.parse_date(q[0]) else "(removed)", KEYED.sub(lambda q: q[1] + "(removed)", ev_))), "outside_evidence": v.get("outside_evidence") is True and bool(od_) and not late_, "undated": v.get("outside_evidence") is True and not od_}
    if not out: raise Err("no scores given")
    for k, v in (a.get("measured") or {}).items():
        known = {"revenue_share_largest_client_pct", "pulse_response_rate_pct", "churn_probability_on_funded_project", "leadership_rating_gap", "ai_project_data_sensitivity"}
        if k not in known: raise Err("unknown measured value '%s'. Use: %s" % (k, ", ".join(sorted(known))))
        if isinstance(v, bool) or not isinstance(v, (int, float)): raise Err("%s must be a number" % k)
        top = {"churn_probability_on_funded_project": 1, "leadership_rating_gap": 9, "ai_project_data_sensitivity": 5}.get(k, 100)
        if not 0 <= v <= top: raise Err("%s must be between 0 and %s" % (k, top))
    sig = event_names()
    for e in a.get("events") or []:
        if e not in sig: raise Err("unknown event '%s'. Known: %s" % (e, "; ".join(sorted(event_names()))))
    return out

def event_names():
    known = {d["name"] for m in MODS for d in dims(m)} | set(SEC) | {"AERI overall subscore", "Any DNA dimension", "M01.data_hygiene", "DNA variance signal", "Concentration signal", "Concentration flag signal", "Pulse response rate", "Churn probability", "Project Data Sensitivity score"}
    return {r["signal"] for x in MODS.values() for r in x["routes"] if base(r["signal"]) not in known and r["signal"] not in known}

def compute(a, prev=None, today=None):
    day_ = (today or datetime.date.today()).isoformat(); sc = validate(a, today); pv = (prev or {}).get("cells", {}); cells, notes, comp = {}, [], {}
    for m in sc:
        for d, v in sc[m].items():
            s = v["score"]
            dna = m == "M01" and (d in SEC or any(x["name"] == d and x["block"] == DNA for x in dims(m)))
            missing = dna and s > EVIDENCE_CAP and not v["outside_evidence"]
            if missing:
                notes.append("%s held at 3.5: a leadership rating needs outside evidence under 12 months old to score green.%s" % (d, " The answers name outside evidence without its date (outside_evidence_date), so it did not count." if v["undated"] else "")); s = EVIDENCE_CAP
            k = owner_of(m, d); b, held = band(s, 2.0, 3.5, 0.25, pv.get(k), day_)
            if k in SAFETY_CELLS and k in pv and s >= 2.0 and pv[k]["band"] == "red" and not second_(a, prev):
                b, held = "red", True; notes.append("%s stays red: it drives a safety limit, which loosens only after an independent re-score." % d)
            elif k in SAFETY_CELLS and s < 2.0: b, held = "red", False
            if missing: b = rawband(s, 2.0, 3.5); held = False
            cells[k] = {"score": s, "band": b, "raw": rawband(s, 2.0, 3.5), "held": held, "evidence": v["evidence"], "missing_evidence": missing}
        if all(d["name"] in sc[m] for d in dims(m)): comp[m] = round(sum(cells[owner_of(m, d["name"])]["score"] * d["weight"] for d in dims(m)), 2)
    aeri = None
    if "M01" in sc:
        block = [d for d in dims("M01") if d["block"] == AERI]; w = sum(d["weight"] for d in block)
        val = round(sum(cells[owner_of("M01", d["name"])]["score"] * d["weight"] for d in block) / w / 5 * 100, 1)
        pa = (prev or {}).get("aeri"); raw = rawband(val, 40, 70); mode = raw; why = ""
        order = ["red", "amber", "green"]
        if pa:
            if order.index(raw) < order.index(pa["band"]): mode = raw; why = "tightened on first reading"
            elif order.index(raw) > order.index(pa["band"]):
                edge = 40 if pa["band"] == "red" else 70
                if not a.get("independent_rescore"): mode = pa["band"]; why = "score improved, but AI limits loosen only after an independent re-score"
                elif not str(a.get("rescored_by") or "").strip(): mode = pa["band"]; why = "score improved, but the answers do not name who scored again (rescored_by)"
                elif not second_(a, prev): mode = pa["band"]; why = "score improved, but %s scored both times" % toolkit.cell(str(a["rescored_by"]))
                elif val - edge < 5 and (pa.get("raw") != raw or pa.get("day") == day_): mode = pa["band"]; why = "score improved, but not by the 5-point margin"
                elif raw == "green" and pa["band"] == "red" and val - 70 < 5: mode = "amber"; why = "loosened after a second scoring by %s" % toolkit.cell(str(a["rescored_by"]))
                else: why = "loosened after a second scoring by %s" % toolkit.cell(str(a["rescored_by"]))
        aeri = {"value": val, "band": mode, "raw": raw, "note": why}
    weak = [d["name"] for d in dims("M01") if d["block"] == AERI and "M01" in sc and sc["M01"][d["name"]]["score"] > 1 and not sc["M01"][d["name"]]["evidence"]] if aeri else []
    if weak:   # a score that nobody can check never opens a gate
        aeri["note"] = "%s%d of the 5 scores behind it have no evidence: %s. Add one sentence of evidence for each, or score them 0 or 1" % ("locked, because " if aeri["band"] != "red" else "", len(weak), ", ".join(weak)); aeri["band"] = "red"
    if a.get("_second"):
        for m, ds in validate(a["_second"], today).items():
            for d, v in ds.items():
                k = owner_of(m, d); capped = m == "M01" and (d in SEC or any(x["name"] == d and x["block"] == DNA for x in dims(m))) and not v["outside_evidence"]; two = min(v["score"], EVIDENCE_CAP) if capped else v["score"]   # the same evidence rule for both scorers
                if k in cells and rawband(two, 2.0, 3.5) != rawband(cells[k]["score"], 2.0, 3.5): cells[k]["contested"] = two
                elif k in cells and abs(two - cells[k]["score"]) >= 1: cells[k]["apart"] = two
    fired = []
    meas = a.get("measured") or {}; ev = set(a.get("events") or [])
    def bnd(m, d): return cells.get(owner_of(m, d), {}).get("band")
    for m, x in MODS.items():
        for r in x["routes"]:
            s, c = r["signal"], r["cond"]; hit = []; kind = "proposal"
            if s == "AERI overall subscore":
                if aeri and {"< 40": "red", "40-70": "amber", "> 70": "green"}[re.match(r"(< 40|40-70|> 70)", c)[1]] == aeri["band"]: hit = ["AI Readiness %s" % aeri["value"]]; kind = "safety"
            elif s == "Any DNA dimension":
                hit = [d["name"] for d in dims("M01") if d["block"] == DNA and bnd("M01", d["name"]) == "red"]
            elif s == "M01.data_hygiene": hit = ["Data Hygiene"] if bnd("M01", "Data Hygiene") == "red" else []
            elif s == "DNA variance signal": hit = ["Leadership rating gap %s" % meas["leadership_rating_gap"]] if meas.get("leadership_rating_gap", 0) > 3 else []
            elif s in ("Concentration signal", "Concentration flag signal"):
                v = meas.get("revenue_share_largest_client_pct", 0); hit = ["Largest client %s%% of revenue" % v] if v >= 15 else []; kind = "measured"
            elif s == "Pulse response rate": hit = ["Pulse response %s%%" % meas["pulse_response_rate_pct"]] if meas.get("pulse_response_rate_pct", 100) < 80 else []; kind = "measured"
            elif s == "Churn probability": hit = ["Churn probability %s" % meas["churn_probability_on_funded_project"]] if meas.get("churn_probability_on_funded_project", 0) >= 0.6 else []; kind = "measured"
            elif s == "Project Data Sensitivity score": hit = ["Data sensitivity %s" % meas["ai_project_data_sensitivity"]] if meas.get("ai_project_data_sensitivity", 0) >= 4 else []; kind = "safety"
            elif s in ev and s in event_names(): hit = [s]; kind = "measured"
            elif bnd(m, base(s)) and c in ("red", "amber") and bnd(m, base(s)) == c: hit = [base(s)]
            if hit and kind == "proposal" and (r["pb"] in ("PB-M07-02", "PB-M12-02") and s in ("Data Hygiene", "Compliance Baseline")): kind = "safety"
            for h in hit: fired.append({"from": m, "signal": h, "to": r["to"], "pb": r["pb"], "does": r["does"], "kind": kind, "red": c.startswith(("red", "< 40", "largest"))})
    return {"company": a["company"], "date": (today or datetime.date.today()).isoformat(), "scores": sc, "measured": meas, "events": sorted(ev), "cells": cells, "scorer": str(a.get("rescored_by") or a.get("scored_by") or "").strip(), "composite": comp, "aeri": aeri, "fired": fired, "notes": notes}

def queue(res):
    """Red playbooks only, at most three running per owner, ranked by how many modules the red reaches."""
    reach = {}
    for f in res["fired"]: reach.setdefault(f["signal"], set()).add(f["to"])
    pbs = {}
    for f in res["fired"]:
        p = MODS[f["pb"][3:6]]["playbooks"][f["pb"]]
        if "standing" in p["owner"] or f["pb"] == "PB-M01-08" or not f["red"]: continue
        e = pbs.setdefault(f["pb"], {"pb": f["pb"], "name": base(p["name"]), "why": [], "rank": 0, "own": p["owner"], "outcome": p["outcome"], "url": MODS[f["pb"][3:6]]["url"]})
        if f["signal"] not in e["why"]: e["why"].append(f["signal"])
        e["rank"] = max(e["rank"], len(reach[f["signal"]]))
    run, wait, n = [], [], {}
    for e in sorted(pbs.values(), key=lambda e: (e["pb"] not in SAFETY_PB, -e["rank"], e["pb"])):
        o = re.split(r",| with | as | per |\(", e["own"])[0].replace(" sponsor", "").strip(); e["owner"] = o
        e["safety"] = e["pb"] in SAFETY_PB
        if e["safety"]: run.append(e)
        elif n.get(o, 0) < 3: n[o] = n.get(o, 0) + 1; run.append(e)
        else: wait.append(e)
    return run, wait

MODE = {"red": "LOCKED. No new AI deployments. Existing models advise only. Finish Modules 2, 3 and 4 first.",
        "amber": "SUPERVISED. Low-risk pilots only. A person reviews every pilot output. Bias and drift checks run monthly.",
        "green": "FULL. Standard governance. Checks run quarterly."}
ASSIST = "People may use a general AI assistant on a company-approved account in every mode. A person reviews every output. Nothing goes out as a company commitment while the gate is locked."

def judged(res):
    """Every signal that this round could judge."""
    lab = {"revenue_share_largest_client_pct": "Largest client ", "pulse_response_rate_pct": "Pulse response ", "churn_probability_on_funded_project": "Churn probability ", "leadership_rating_gap": "Leadership rating gap ", "ai_project_data_sensitivity": "Data sensitivity "}
    return {k.split("|")[1] for k in res["cells"]} | ({"AI Readiness"} if res["aeri"] else set()) | {lab[k] for k in res.get("measured") or {} if k in lab}
def report(res):
    L = ["# VWCG OS report: %s" % res["company"], ""] + ([running.MARK["example"], ""] if running.example() else []) + ["Scored %s. Colours come from the published VWCG OS anchors, bands and routes." % res["date"], ""]
    g_ = None if res["aeri"] else toolkit.gate_round()
    if g_: L += ["## What AI may do now", "", "**%s** (from the scores of %s, because this round did not score AI readiness)" % (MODE[g_["aeri"]["band"]], g_["date"]), "", ASSIST, ""]
    if res["aeri"]:
        a = res["aeri"]; L += ["## What AI may do now", "", "**%s** (AI Readiness %s of 100%s)" % (MODE[a["band"]], a["value"], ", " + a["note"] if a["note"] else ""), "", ASSIST, ""]
        for d, t in (("Data Hygiene", "Machine learning models stay restricted until data hygiene improves."), ("Compliance Baseline", "Any model that reads customer personal data keeps a person in the loop. That data defaults to the Restricted tier.")):
            if res["cells"].get("M01|" + d, {}).get("band") == "red": L += ["- " + t]
        L += [""]
    if "M01" not in res["composite"] and res["aeri"]: L += ["Only the five AI readiness questions were scored. The other nine questions of Intelligent Foundations are open.", ""] + ["- %s: %.1f, %s. %s" % (k.split("|")[1], c["score"], c["band"].upper(), c["evidence"] or "No evidence given.") for k, c in res["cells"].items() if k.startswith("M01|")] + [""]
    L += ["## Heat map", ""]
    for m in MODS:
        if m not in res["composite"]: continue
        L += ["### %s %s: %.2f of 5" % (m, MODS[m]["name"], res["composite"][m]), "", "| Dimension | Score | Colour | Evidence |", "| --- | ---: | --- | --- |"]
        for k, c in res["cells"].items():
            if k.startswith(m + "|"): L.append("| %s | %.1f | %s%s | %s |" % (k.split("|")[1], c["score"], c["band"].upper(), " (held)" if c["held"] else "", (c["evidence"] or "none given").replace("|", "/").replace("\n", " ")))
        L += [""]
    if res["notes"]: L += ["Notes:"] + ["- " + n for n in res["notes"]] + [""]
    con = [(k.split("|")[1], c["score"], c["contested"]) for k, c in res["cells"].items() if "contested" in c]
    gap = [(k.split("|")[1], c["score"], c["apart"]) for k, c in res["cells"].items() if "apart" in c]
    if gap: L += ["**Two scorers are a full point or more apart, in the same colour:** " + "; ".join("%s (%.1f against %.1f)" % x for x in gap) + ". The colour stands, but compare the evidence.", ""]
    if con: L += ["**Two scorers disagree on the colour here, so settle these before you act on them:** " + "; ".join("%s (%.1f against %.1f)" % x for x in con) + ".", ""]
    noev = [k.split("|")[1] for k, c in res["cells"].items() if not c["evidence"]]
    if noev: L += ["%d of %d scores have no evidence recorded. Treat those as opinions." % (len(noev), len(res["cells"])), ""]
    run, wait = queue(res)
    L += ["## Work to open", "", "Leadership confirms each playbook before its clock starts. Safety playbooks start now.", ""]
    if not run: L += ["Nothing scored red. Hold, and score again next quarter.", ""]
    for e in run: L += ["### %s%s" % (e["name"], " (safety, never waits)" if e["safety"] else ""), "", "- **Why:** %s" % ", ".join(e["why"]), "- **Owner and time:** %s" % e["own"], "- **Done when:** %s" % e["outcome"], "- **Method:** %s" % e["url"], ""]
    if wait: L += ["**Waiting, because an owner runs at most three at once:** " + "; ".join("%s (%s)" % (e["name"], e["owner"]) for e in wait) + ".", ""]
    groups = (("safety", "Limits that apply now", "These tighten on the first reading."), ("measured", "Triggered by a measured value or event", "These act on the reading."), ("proposal", "Proposed changes", "Leadership confirms or rejects each one at the next review. None takes effect on its own."))
    for k, t, s in groups:
        fs = [f for f in res["fired"] if f["kind"] == k]
        if fs: L += ["## %s" % t, "", s, "", "| Because of | Module that changes | What changes |", "| --- | --- | --- |"] + ["| %s | %s %s | %s |" % (f["signal"], f["to"], MODS[f["to"]]["name"], re.sub(r"Fires when any named owner or key role", "Fires when any key role", re.sub(r"\s*\((?:spine )?RT-[^)]*\)", "", f["does"]))) for f in fs] + [""]
    amb = [k.split("|")[1] for k, c in res["cells"].items() if c["band"] == "amber"]
    if amb: L += ["**Check again in 30 days:** " + ", ".join(amb) + ".", ""]
    part = "M01" in res["scores"] and "M01" not in res["composite"]; left = [m for m in MODS if m not in res["composite"] and not (part and m == "M01")]
    want = sorted({f["to"] for f in res["fired"] if f["to"] in left})
    if left: L += ["## Score next", "", ("Your results point to: " + ", ".join("%s %s" % (m, MODS[m]["name"]) for m in want) + "." if want else "Not scored yet: " + ", ".join(left) + ".") + (" The other nine questions of M01 are open too." if part else ""), ""]
    L += ["## Limits of this report", "", "- Scores are judgments against written anchors. In our published test with AI scorers and invented companies, 12 of 48 pairs disagreed too often, and the rule allows none (https://phdblog.com/wcgos/intelligent-foundations/). Have a second person score the same evidence.", "- General business information, provided as is, without warranty. It is not legal, financial, tax, security or other professional advice.", "- AI makes mistakes. Check every result before you act on it. You use it at your own risk. Full terms: DISCLAIMER.md and LICENSE.", "",
          "The system is free. The full playbooks, the working templates and the implementation are the paid work: https://worldconsultinggroup.com", "", "VWCG OS by Kamyar Shah, World Consulting Group: https://phdblog.com/wcgos/. Built with AI tools."]
    return "\n".join(L) + "\n"

def ai_check(u, res):
    for k in ("name", "connects_to_company_systems", "runs_on_schedule", "person_reviews_every_output", "personal_or_regulated_data", "restricted_data"):
        if k not in u: raise Err("use.json needs '%s'" % k)
        if k != "name" and not isinstance(u[k], bool): raise Err("'%s' must be true or false" % k)
    if not res or not res.get("aeri"): raise Err("score Module 1 first: the AI gate needs it")
    b = res["aeri"]["band"]; dep = u["connects_to_company_systems"] or u["runs_on_schedule"] or not u["person_reviews_every_output"]
    L = ["# AI use check: %s" % u["name"], ""] + ([running.MARK["example"], ""] if running.example() else []) + ["Type: %s" % ("AI deployment (Module 7)" if dep else "assistant use (Module 4)")]
    if u["restricted_data"]: v = "PAUSE NOW. Restricted data is involved. The Module 12 owner assesses it first."
    elif not dep: v = "YES, on a company-approved account, after a privacy impact assessment. Advisory only, and a person reviews every output."
    elif b == "red": v = "WAIT. The gate is locked. Finish the foundation work in Modules 2, 3 and 4."
    elif not isinstance(u.get("grid"), dict): v = "NOT YET. Score it on the use-case grid first."
    elif b == "amber" and (u["grid"].get("data_sensitivity", 5) >= 4 or u["grid"].get("error_tolerance", 5) >= 4): v = "NOT IN THIS MODE. Supervised mode allows low-risk use cases only."
    else: v = "YES, START IN THE SANDBOX with historical or synthetic data." + (" A person reviews every pilot output." if b == "amber" else "")
    L += ["", "**%s**" % v, ""]
    g = u.get("grid")
    if isinstance(g, dict):
        ks = ("roi", "data_readiness", "data_sensitivity", "error_tolerance", "effort")
        for k in ks:
            if type(g.get(k)) is not int or not 1 <= g[k] <= 5: raise Err("grid needs %s as a whole number 1 to 5" % k)
        L += ["Grid rank: %d of 25." % (g["roi"] + g["data_readiness"] + sum(6 - g[k] for k in ks[2:])), ""]
        if dep and g["error_tolerance"] >= 4: L += ["- Mistakes are costly here. Retrain or pause it if accuracy falls more than 3 points below its first baseline."]
        if dep and g["data_sensitivity"] >= 4: L += ["- Restricted-tier handling applies from the pilot stage."]
    cells = res["cells"]
    if dep and cells.get("M01|Data Hygiene", {}).get("band") == "red": L += ["- Data hygiene is red, so machine learning models stay restricted."]
    if dep and u["personal_or_regulated_data"] and cells.get("M01|Compliance Baseline", {}).get("band") == "red": L += ["- Compliance is red. A person stays in the loop on every output."]
    L += ["- General information, not advice. Check it before you act. See DISCLAIMER.md.", "- Record it in an AI register with a technical owner and a business owner."] + (["- Complete a privacy impact assessment before it goes live.", "- Write the kill switch and rollback plan before any wider rollout."] if dep else [])
    return "\n".join(L) + "\n"

def compare(a, b):
    L = ["# %s: %s against %s" % (b["company"], b["date"], a["date"]), "", "| Module | Dimension | Before | Now |", "| --- | --- | --- | --- |"]
    n = 0
    for k, c in b["cells"].items():
        p = a["cells"].get(k)
        if p and (p["band"] != c["band"] or p["score"] != c["score"]):
            n += 1; m, d = k.split("|"); L.append("| %s | %s | %.1f %s | %.1f %s |" % (m, d, p["score"], p["band"].upper(), c["score"], c["band"].upper()))
    if not n: L = L[:2] + ["No score changed."]
    still = [k.split("|")[1] for k, c in b["cells"].items() if c["band"] == "red" and a["cells"].get(k, {}).get("band") == "red"]
    if still: L += ["", "**Red two rounds running, so each needs an active playbook now:** " + ", ".join(still) + "."]
    if a.get("aeri") and b.get("aeri"): L += ["", "AI Readiness: %s to %s. Mode now: %s" % (a["aeri"]["value"], b["aeri"]["value"], MODE[b["aeri"]["band"]])]
    return "\n".join(L) + "\n"

FIELDS = {"M02": (tools.SOPS, ["name"], "procedures"), "M03": (tools.KPIS, ["metric", "target"], "a scorecard"), "M04": (tools.CUST, ["name", "email"], "customers. Give a second system too, if you have one"), "M04 --inventory": (tools.TOOLSF, ["name", "cost"], "a list of software"), "M05": (tools.CL, ["name", "rev"], "clients with revenue"), "M06": (tools.DEALS, ["name", "amount", "stage"], "deals"), "M07": (tools.AIF, ["name", "review"], "AI uses"), "M08": (tools.PROJ, ["name", "budget"], "projects"), "M09": (tools.EARN, ["line", "amount", "type"], "earnings with adjustments"), "M10": (tools.CH, ["name", "live"], "changes"), "M11": (tools.PU, ["team", "asked", "ans"], "survey results"), "M11 roles": (tools.RO, ["role", "open"], "open roles"), "M12": (tools.DA, ["name", "system"], "data sets"), "M12 risks": (tools.RK, ["risk", "like", "imp"], "risks")}
def fits(f):
        got = []; bad_ = None
        try:
            t = toolkit.Table(f, tools.OW, [])
            if tools.is_owed(t): got.append((sum(toolkit.known(t.head[c], tools.OW[n]) for n, c in t.map.items()) + len(t.map) * .5 + (6 if len(tools.buckets(t.head)) > 2 else 0), "OWED", "unpaid invoices", t))
        except Err: pass
        for k, (fl, need, what) in FIELDS.items():
            try: t = toolkit.Table(f, fl, need)
            except Err as e:
                if "could not find a column" not in str(e): bad_ = e
                continue
            exact = sum(toolkit.known(t.head[c], fl[n]) for n, c in t.map.items()); got.append((exact + len(t.map) * .5, k, what, t))
        if not got and bad_: raise bad_
        got.sort(key=lambda x: -x[0]); return got
def best(f): g = fits(f); return g[0][1] if g else None
def tabs(f):
    """The widest tab of a workbook, because the first one often holds only notes."""
    b = ([], 0)
    for w in range(40):
        rows, _ = toolkit.read_rows(f, w)
        if not rows: break
        k = max((sum(bool(str(x).strip()) for x in r) for r in rows[:60]), default=0)
        if k > b[1]: b = (rows, k)
        if open(f, "rb").read(2) != b"PK": break
    return b[0]
def helps(ks):
    n = lambda k: k.replace(" roles", "").replace(" risks", "")
    return ["  Fields of %s%s: %s" % (n(k), " (%s)" % FIELDS[k][2].split(".")[0] if k in FIELDS else " (unpaid invoices)", toolkit.fieldlist(FIELDS[k][0] if k in FIELDS else tools.OW)) for k in ks]
def look(files):
    L = []
    for f in files:
        got = fits(f); L.append("%s:" % os.path.basename(f))
        if not got:
            rows = tabs(f)
            if rows and any(map(toolkit.secret, next((r for r in rows[:25] if sum(bool(str(x).strip()) for x in r) > 1), []))): L.append("  Not sure what this file is: " + toolkit.NOHEAD); continue
            full = lambda r: sum(bool(str(x).strip()) for x in r); wide = max((full(r) for r in rows[:60]), default=0); top = next((r for r in rows[:25] if full(r) >= max(1, wide * .6)), [])
            L.append("  Not sure what this file is. Columns: %s. Choose the module by what the columns mean, then map every column when you run it." % "; ".join(re.sub(r"\s+", " ", str(toolkit.tame(x))).strip() + toolkit.sample_of(x, [r[c] for r in rows[rows.index(top) + 1:][:40] if c < len(r)], 3) for c, x in enumerate(top[:20]) if str(x).strip()) + (" and %d more" % (len(top) - 20) if len(top) > 20 else "")); L += helps(list(FIELDS) + ["OWED"]); continue
        t0 = got[0][3]; hs = [h for h in t0.head if h]; sure = (len(t0.map) + (sum(bool(re.match(r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", toolkit.norm(h))) or toolkit.parse_date(h) is not None or bool(re.match(r"^(w|wk|week|q)? ?\d", toolkit.norm(h))) for h in t0.free) if got[0][1] == "M03" else 0)) >= .65 * len(hs) and (got[0][1] == "M03" or sum(toolkit.known(t0.head[c], (tools.OW if got[0][1] == "OWED" else FIELDS[got[0][1]][0])[n]) for n, c in t0.map.items()) * 2 >= len(t0.map)) and ((got[0][1] == "OWED" and ("inv" in t0.map or len(tools.buckets(t0.head)) > 2 or ("open" in t0.map and bool(re.search(r"balance|open|outstanding|owed|unpaid|due|receivable", toolkit.norm(t0.head[t0.map["open"]])))))) or got[0][1] != "OWED" and all(toolkit.known(t0.head[t0.map[n]], FIELDS[got[0][1]][0][n]) for n in FIELDS[got[0][1]][1])) and (got[0][1] != "M07" or any(k in t0.map for k in ("task", "account", "connects", "auto"))) and (len(got) < 2 or got[0][0] > got[1][0] + .9)
        if not sure: L.append("  Not sure what this file is. Columns: %s. Choose the module by what the columns mean, not by the order here." % "; ".join(re.sub(r"\s+", " ", h) + toolkit.sample_of(h, [d["_raw"][c] for d in t0.rows[:40]], 3) for c, h in enumerate(t0.head[:20]) if h) + (" and %d more" % (len(t0.head) - 20) if len(t0.head) > 20 else ""))
        for i, (_, k, what, t) in enumerate(got[:3]): L.append("  %s run %s   looks like %s, %d records" % (("best:" if sure else "maybe:") if not i else "also:", k.replace(" roles", "").replace(" risks", ""), what, len(t.rows)))
        near = []
        if not sure:   # a module whose needed column has an unusual heading can still be the right one
            for k, (fl, need, what) in FIELDS.items():
                if any(k == x[1] for x in got): continue
                try: t = toolkit.Table(f, fl, [])
                except Err: continue
                ex = sum(toolkit.known(t.head[c], fl[n]) for n, c in t.map.items())
                if ex >= 3 and ex > sum(toolkit.known(t0.head[c], (tools.OW if got[0][1] == "OWED" else FIELDS[got[0][1]][0])[n]) for n, c in t0.map.items()): near.append((ex, k, what, [n for n in need if n not in t.map]))
        for ex, k, what, miss in sorted(near, reverse=True)[:1]: L.append("  or:    run %s   %d headings fit %s. Not recognised yet: %s." % (k, ex, what, ", ".join(miss)))
        if not sure: L += helps([k for _, k, _, _ in sorted(near, reverse=True)[:1]] + [k for _, k, _, _ in got[:3]])
    return "\n".join(L)
def vision(v, today):
    r = toolkit.Result("M01", "Intelligent Foundations", today, ["vision.json"]); p = []; ns = str(v.get("north_star") or "").strip(); n = len(ns.split())
    if not ns: p.append("There is no destination sentence. Write one.")
    else:
        if n > 15: p.append("The destination has %d words. The limit is 15, so cut %d." % (n, n - 15))
        if not re.search(r"\d|zero|half|double", ns, re.I): p.append("The destination has no number in it, so nobody can tell when you arrive. Add one with a date.")
    pl = v.get("pillars") or []
    if len(pl) != 3: p.append("Pillars named: %d. It must be exactly three." % len(pl))
    for i, x in enumerate(pl, 1):
        if not str(x.get("kpi") or "").strip(): p.append("Pillar %d has no number of its own." % i)
        if not str(x.get("owner") or "").strip(): p.append("Pillar %d has no owner." % i)
    asm = v.get("assumptions") or []
    if not asm: p.append("No assumption is named. Every plan rests on some.")
    for i, x in enumerate(asm, 1):
        if not str(x.get("breaks_if") or "").strip(): p.append("Assumption %d does not say what would prove it wrong." % i)
        if x.get("broken") is True: r.signal("Vision Canvas assumption broken", "event", toolkit.cell(x.get("text")))
    r.head("The one-page vision passes every check." if not p else "Checks the one-page vision fails: %d." % len(p))
    for x in p: r.say(x)
    r.rule("Published: 15 words or fewer, three pillars, one number each, assumptions named."); r.rule("Our own check: an owner per pillar and a break point per assumption."); r.limit("The vision holds no scores. What AI may do stays open until Module 1 is scored.") if not toolkit.gate_round() else None; r.limit("This checks the form of the vision. It cannot tell whether the goal is the right one."); r.evidence("Documentation Completeness", "One-page vision exists, %d checks failed." % len(p))
    if p: r.next("Rewrite the vision on one page and check it again. Start here: " + p[0], toolkit.Sug("CEO"), today + datetime.timedelta(days=14))
    return r

@contextlib.contextmanager
def alone():
    """One command at a time in one folder, so that two that start together do not overwrite each other. The system frees the lock when a run is cut off."""
    p = os.path.join(tempfile.gettempdir(), "vwcg-os-%s.lock" % hashlib.sha1(os.path.abspath(".").encode("utf-8", "replace")).hexdigest()[:16]); end = time.time() + 60
    try: f = open(p, "a+")
    except OSError: yield True; return   # no place for a lock: a single person at a time is the usual case
    try: import fcntl; take = lambda: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError: import msvcrt; take = lambda: (f.seek(0), msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1))
    try:
        while True:
            try: take(); break
            except OSError:
                if time.time() > end: yield False; return
                time.sleep(.05)
        yield True
    finally: f.close()
def main(argv=None):
    with alone() as free:
        if free: return _main(argv)
    print("error: another run is still working in this folder. Wait until it is done, then try again.", file=sys.stderr); return 2
def _main(argv=None):
    for o in (sys.stdout, sys.stderr):   # Windows consoles default to a code page that cannot print every name
        if hasattr(o, "reconfigure"): o.reconfigure(encoding="utf-8", errors="replace")
    setdata("vwcg-os-data"); toolkit.IGNORE = []; toolkit.DOT = None
    ap = argparse.ArgumentParser(description="VWCG OS %s\n" % toolkit.VERSION + __doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="vwcg.py COMMAND ...")
    ap.add_argument("cmd"); ap.add_argument("rest", nargs="*"); ap.add_argument("--map", action="append", default=[]); ap.add_argument("--inventory", action="store_true"); ap.add_argument("--example", action="store_true"); ap.add_argument("--version", action="version", version="VWCG OS " + toolkit.VERSION); ap.add_argument("--ignore", action="append", default=[])
    for o in ("out", "second", "names", "early", "proposal", "won", "lost", "open", "places", "team", "owner", "by", "result", "checked", "reason", "rule", "asked", "approved", "end", "start", "today", "trade"): ap.add_argument("--" + o)
    ap.add_argument("--sells", choices=["software", "services", "quotes", "government", "other"]); ap.add_argument("--dates", choices=["dmy", "mdy"]); ap.add_argument("--newest", choices=["left", "right"]); ap.add_argument("--nps", choices=["answer", "score"]); ap.add_argument("--dot", choices=["thousands", "decimals"])
    for o in ("target", "cash", "income", "costs", "goal"): ap.add_argument("--" + o, type=float)
    ap.add_argument("--window", type=int); a, more = ap.parse_known_args(argv)
    if any(x.startswith("-") for x in more): ap.error("unknown option: " + " ".join(more))
    a.rest += more; c, R = a.cmd, a.rest
    try:
        real_ = running.day(a.today, "--today") if a.today else datetime.date.today(); today = real_
        def need(n, what):
            if len(R) < n: raise Err("%s needs %s" % (c, what))
        moved_ = apart() if c not in ("look", "questions", "ai-check") else ""
        if moved_: print(moved_ + "\n")
        if a.example or not os.path.isdir("vwcg-os-data") and os.path.isdir("vwcg-os-data-example") and (c in ("week", "friday", "month", "quarter", "chain", "page", "report", "compare", "since") or c == "work" and R[:1] in ([], ["list"])): setdata("vwcg-os-data-example")
        if running.example() and not a.today: today = EXAMPLE_DAY
        toolkit.IGNORE = [y.strip() for x in a.ignore for y in x.split(";") if y.strip()]
        js = lambda f: json.loads(f) if f.lstrip().startswith("{") else json.load(open(f, encoding="utf-8-sig"))
        if re.match(r"^(m\d\d|owed)$", c, re.I): c, R = "run", [c] + R   # "M06 deals.csv" means: run M06 deals.csv
        if c == "run" and R and not re.match(r"^(m\d\d|owed|unpaid)$", R[0], re.I) and os.path.isfile(R[0]):   # a file and no module
            said = look(R[:1])
            if "  best: run " not in said: raise Err("name the module before the file, for example: run M03 %s\n%s" % (R[0], said))
            b = best(R[0]); a.inventory = a.inventory or "--inventory" in b; R = [b.split()[0]] + R
        def save(r, notes=(), used="", quiet=False):
            q = toolkit.open_points(notes)
            if q: r.d["not_final"] = q
            if running.example(): r.d["example"] = True
            if (today - datetime.date.today()).days > 1: r.limit("Days are counted to %s, which is still to come. If that is a mistake, run it again with the right date. It takes the place of this one." % today.isoformat())
            if not toolkit.store(r): r.say("The newer run on file stays the current one, and its lists were not changed. Run the newer file once more, so that it is compared with this one.")
            t = running.render(r.d, MODS, notes, used)
            if quiet: return
            if a.out:
                with open(a.out, "w", encoding="utf-8") as f: f.write(t)
                src = [x for x in t.split("\n") if x.startswith(("NOT FINAL.", "EXAMPLE."))]
                print("%s%s\nwrote %s" % ("".join(x + "\n" for x in src), r.d["headline"], a.out))
            else: print(t)
        def go(m, fs, quiet=False):
            """One way to read a file, for run and for since, so that both keep every choice and every warning."""
            nonlocal today
            if m == "M01": raise Err("Module 1 uses: vision, questions M01, score")
            if m == "M13": raise Err("Module 13 uses: week, friday, month, quarter, chain, work")
            if m in ("M05", "UNPAID") and fs and "=" not in fs[0] and os.path.exists(fs[0]):
                try: m = "OWED" if m == "UNPAID" or (tools.is_owed(toolkit.Table(fs[0], tools.OW, [])) and "OWED" == best(fs[0])) else m
                except Err: pass
            if m not in ["M%02d" % i for i in range(2, 13)] + ["OWED"]: raise Err("tools exist for M02 to M12, and OWED for unpaid invoices")
            if not fs and m != "M09" and not (m == "M12" and a.team): raise Err("give a file")
            mp = {}
            ex = [x for x in fs if "=" in x and not os.path.exists(x)]; fs = [x for x in fs if x not in ex]   # accept every way people write the column list
            most = 1 if a.inventory else {"M04": 2, "M11": 2, "M12": 2}.get(m, 1)
            if len(fs) > most: raise Err("%s reads %s at a time, and %d were given. Nothing was read, because a part would look like the whole. Put rows of the same kind into one file, then run it again." % ("this check", "one file" if most == 1 else "two files", len(fs)))
            for x in [y for x in a.map + ex for y in (re.split(r"[,;]\s*(?=\w+=)", x))]:
                if "=" not in x: raise Err("use --map field=\"Column name\"")
                k, v = x.split("=", 1); mp[k.strip()] = v.strip()
            pick_folder(fs) if fs and not a.example else None
            today = EXAMPLE_DAY if running.example() and not a.today else real_
            slot_ = toolkit.load(m); toolkit.QUIET = bool(slot_ and today.isoformat() < slot_["date"] <= datetime.date.today().isoformat()); toolkit.MULTI = len(fs) > 1
            toolkit.DOT = a.dot; opt = dict(map=mp, dates=a.dates, inventory=a.inventory, names=[x.strip() for x in a.names.split(",")] if a.names else None, window=a.window, early=a.early, proposal=a.proposal, won=a.won, lost=a.lost, open=a.open, sells=a.sells, trade=a.trade, places=js(a.places) if a.places else None, target=a.target, cash=a.cash, income=a.income, costs=a.costs, goal=a.goal, newest=a.newest, nps=a.nps, team=js(a.team) if a.team else None)
            if opt["names"] and len(opt["names"]) < len(fs): raise Err("--names needs one name per file")
            r, t = getattr(tools, m.lower())(fs, opt, today)
            if t and getattr(t, "asof", None) and (today - t.asof).days > 31: t.notes.append("The file says it is from %s, %d days ago. Everything about dates is measured against today, so export it again before you act." % (t.asof.isoformat(), (today - t.asof).days))
            said = {"columns": mp, "dates": {"dmy": "day first", "mdy": "month first"}.get(a.dates), "the dot marks": a.dot, "columns that fit nothing": "; ".join(toolkit.IGNORE), **{k: opt[k] for k in ("names", "window", "early", "proposal", "won", "lost", "open", "sells", "trade", "target", "cash", "income", "costs", "goal", "newest", "nps")}, "process areas": "from a list" if a.places else None, "software list": True if a.inventory else None}
            r.d["options"] = {k: ", ".join(v) if isinstance(v, list) else v for k, v in said.items() if v not in (None, "", {}, [])}
            was_ = running.choices(slot_) if slot_ else ""
            if was_ and was_ != running.choices(r.d) and not (slot_.get("not_final") and slot_["date"] == today.isoformat()): r.limit("The run of %s was made with these choices: %s. If they are still right, make the same ones again, so that the two can be compared." % (slot_["date"], was_))
            save(r, t.notes if t else (), (t.used() + ((" In the second file: " + r.d["columns2"]) if r.d.get("columns2") else "")) if t else "", quiet)
        def out(t):
            if a.out:
                with open(a.out, "w", encoding="utf-8") as f: f.write(t)
                print("wrote " + a.out)
            else: print(t)
        if c == "init": os.makedirs(os.path.join(DATA, "rounds"), exist_ok=True); print("ready: %s" % DATA)
        elif c == "look": need(1, "a file"); print(look(R))
        elif c == "run":
            need(1, "a module and a file"); go(R[0].upper(), R[1:])
        elif c == "vision": need(1, "vision.json"); a.example or pick_folder(R[:1]); today = EXAMPLE_DAY if running.example() and not a.today else real_; save(vision(js(R[0]), today))
        elif c == "questions":
            need(1, "a module"); m = R[0].upper(); five = m == "AI"; m = "M01" if five else m
            if m not in MODS: raise Err("modules are M01 to M13")
            ev = {d: (r["module"], r["date"], x) for r in running.results() for d, x in r["evidence"].items()}
            print("# %s %s\n%s\n" % (m, MODS[m]["name"], MODS[m]["url"]))
            for d in dims(m):
                if five and d["block"] != AERI: continue
                print("## %s\nLook at: %s\n1: %s\n3: %s\n5: %s" % (d["name"], d["measures"], d["a1"], d["a3"], d["a5"]))
                if d["name"] in ev: print("On file: %s (%s, %s)" % (ev[d["name"]][2], ev[d["name"]][0], ev[d["name"]][1]))
                print()
            if m == "M01" and not five:
                print("Optional signals, not in the composite:\n")
                for d in MODS[m]["secondary"]: print("## %s\n1: %s\n3: %s\n5: %s\n" % (d["name"], d["a1"], d["a3"], d["a5"]))
        elif c == "score":
            need(1, "answers.json"); ans = js(R[0]); inv = isinstance(ans, dict) and "Example Fabrication" in str(ans.get("company")); setdata("vwcg-os-data-example" if inv or a.example else "vwcg-os-data"); os.makedirs(os.path.join(DATA, "rounds"), exist_ok=True); old = rounds(); today = EXAMPLE_DAY if running.example() and not a.today else real_
            if not isinstance(ans, dict): raise Err("answers.json must be one object")
            own_ = running.day(ans["date"], "the date in the answers") if ans.get("date") and not a.today and not running.example() else None
            if own_ and own_ > today: raise Err("the date in the answers, %s, is still to come" % own_)
            today = own_ or today
            if a.second: ans["_second"] = js(a.second); ans["_second"].setdefault("company", ans.get("company"))
            cn = lambda x: toolkit.company(x) or toolkit.norm(x)
            if old and old[-1]["date"] > today.isoformat(): raise Err("a scoring round of %s is already on file, and this one is from %s. Rounds have to be entered in the order of their dates, because the AI limits build on the round before." % (old[-1]["date"], today.isoformat()))
            if old and cn(old[-1]["company"]) != cn(ans.get("company")): raise Err("this folder holds %s. Use another folder for another company." % old[-1]["company"])
            res = compute(ans, carry(old), today)
            toolkit.wr(os.path.join(DATA, "rounds", "%03d-%s.json" % (len(old) + 1, res["date"])), res)
            if res["aeri"] and "no evidence" in res["aeri"]["note"]: print("AI stays locked, because it rests on scores without evidence. Add the evidence, or score them 0 or 1.")
            n = running.work_sync(*queue(res), judged(res)); print("saved round %d, dated %s. New work proposed: %d. Next: report%s" % (len(old) + 1, res["date"], n, "".join("\nRun again, because the scores changed: %s %s." % (t, running.nm(MODS, t)) for m, t, _ in running.stale() if m == "M01")))
        elif c in ("report", "compare", "ai-check"):
            rs = rounds()
            if not rs: raise Err("nothing scored yet: run score first")
            if c == "compare":
                if len(rs) < 2: raise Err("compare needs two scoring rounds")
                b_ = rs[-1]; a_ = next((x for x in reversed(rs[:-1]) if set(x["cells"]) & set(b_["cells"])), None)
                if not a_: raise Err("the newest round holds %s, and no earlier round scored that. There is nothing to compare." % ", ".join(sorted({k.split("|")[0] for k in b_["cells"]})))
                rest_ = sorted({k.split("|")[0] for x in rs[:-1] for k in x["cells"]} - {k.split("|")[0] for k in b_["cells"]}); out(compare(a_, b_) + ("\nNot scored in the newest round, so not compared: %s.\n" % ", ".join(rest_) if rest_ else ""))
            elif c == "ai-check": need(1, "use.json"); out(ai_check(js(R[0]), next((x for x in reversed(rs) if x.get("aeri")), None)))
            else: out(report(rs[-1]))
        elif c == "since":
            for f in R:   # a file given here is read first, exactly as run reads it, then compared
                m = best(f)
                if not m or m.split()[0] in ("M04", "M09", "M11", "M12"): raise Err("run the new file first, then use since without a file")
                go(m.split()[0], [f], quiet=True)
            out(running.since(MODS, today, running.day(a.start, "--start") if a.start else None))
        elif c == "chain": out(running.chain(MODS))
        elif c == "week": out(running.monday(MODS, today))
        elif c == "friday": out(running.friday(today, MODS))
        elif c == "month": out(running.month(MODS, today))
        elif c == "quarter": out(running.quarter(running.day(a.start, "--start") if a.start else today))
        elif c == "page":
            p = os.path.join(DATA, "rounds"); rs = rounds() if os.path.isdir(p) else []; print("wrote " + running.page(MODS, rs[-1] if rs else None, MODE, today))
        elif c == "work":
            w = R[0] if R else "list"
            rs = rounds() if w == "sync" else []
            if w == "sync" and not rs: raise Err("nothing scored yet")
            if w == "sync": print("new work proposed: %d" % running.work_sync(*queue(rs[-1]), judged(rs[-1])))
            elif w == "start": need(2, "a number"); x = running.work_start(R[1], a.owner, today); print("running: %s, %s, due %s" % (x["name"], x["owner"], x["due"]))
            elif w == "drop": need(2, "a number"); x = running.work_drop(R[1], a.reason, today); print("dropped: %s" % x["name"])
            elif w == "close": need(2, "a number"); x = running.work_close(R[1], a.result, a.by, today); print("%s: %s%s" % (x["state"], x["name"], ". The limit itself stays until a new score clears its cause" if x["safety"] else ""))
            elif w == "list": out("\n".join(["# Work", ""] + running.table(["No.", "Work", "State", "Owner", "Due", "Because", "Done when"], [[x["id"], x["name"] + (" (safety)" if x["safety"] else ""), x["state"], x["owner"] or x["role"], x.get("due", "%d weeks" % x["weeks"]), ", ".join(x["why"]), x["outcome"]] for x in running.get("work")])))
            else: raise Err("work takes sync, start, close or drop")
        elif c == "action":
            w = R[0] if R else "list"
            if w == "add": need(2, "the text"); print("action %d saved" % running.act_add(" ".join(R[1:]), a.owner, a.by, today)["id"])
            elif w == "done" and len(R) > 1 and re.match(r"^(m\d\d|owed)$", R[1], re.I): running.move_set(R[1], a.checked, today); print("done. The finding stays open until a new file shows that it is gone")
            elif w == "done": need(2, "a number"); running.act_set(R[1], "done", a.checked, "", today); print("done")
            elif w == "carry": need(2, "a number"); running.act_set(R[1], "carried", "", a.reason, today, a.by); print("carried")
            elif w == "list": out("\n".join(["# Actions", ""] + running.table(["No.", "Action", "Owner", "By", "State"], [[x["id"], x["what"], x["owner"], x["by"], x["state"]] for x in running.get("actions")])))
            else: raise Err("action takes add, done or carry")
        elif c == "exception":
            if R and R[0] == "add": x = running.exc_add(a.rule, a.reason, a.asked, a.approved, a.end, today); print("exception %d saved, ends %s%s" % (x["id"], x["end"], ", last renewal" if x["renewal"] else ""))
            else: out("\n".join(["# Exceptions", ""] + running.table(["Rule", "Reason", "Asked", "Approved", "Ends"], [[x["rule"], x["reason"], x["asked"], x["approved"], x["end"] + (", ended, so the rule applies again" if x["end"] < today.isoformat() else "")] for x in running.get("exceptions")])))
        else: raise Err("unknown command '%s'. Run with -h to see them." % c)
    except (Err, OSError, json.JSONDecodeError, UnicodeDecodeError, toolkit.zipfile.BadZipFile) as e: print("error: %s" % e, file=sys.stderr); return 2
    return 0
if __name__ == "__main__": sys.exit(main())
