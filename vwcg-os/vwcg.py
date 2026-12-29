#!/usr/bin/env python3
# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""VWCG OS free edition. Python 3.8+, standard library only, no network. Data stays in ./vwcg-os-data

  look FILE...                 which module can use this file
  run M06 FILE... [options]    run a module tool: M02 to M12, or OWED for unpaid invoices
  vision vision.json           check the one-page vision (Module 1)
  init | questions M01 | score answers.json [--second other.json] | report | compare
  ai-check use.json            one AI use, one ruling
  chain                        how one finding changes the other modules
  since [FILE...] [--start D]  what was fixed, what is still open and what is new since an earlier run
  week | friday | month | quarter [--start DATE]
  work [sync | start N --owner NAME | close N --result met|missed --by NAME]
  action [add "TEXT" --owner NAME --by DATE | done N --checked NAME | carry N --reason TEXT]
  exception [add --rule R --reason W --asked A --approved B --end DATE]
  page                         one web page with everything, to open or print
Options for run: --map field="Column name"  --dates dmy|mdy  --inventory (M04)  --names A,B (M04)  --window DAYS (M05)
  --early "Stage,Stage" --proposal "Stage" --target N (M06)  --cash N --income N --costs N (M08)  --goal N (M10)  --team team.json (M12)
"""
import argparse, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import running, toolkit, tools
from toolkit import Err
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = "vwcg-os-data"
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

def band(x, lo, hi, margin, prev=None):
    """Published damping: a colour moves only past the edge by the margin, or after two scorings in a row."""
    new = rawband(x, lo, hi)
    if not prev or prev["band"] == new: return new, False
    order = ["red", "amber", "green"]
    up = order.index(new) > order.index(prev["band"])
    edge = {("red", True): lo, ("amber", True): hi, ("amber", False): lo, ("green", False): hi}[(prev["band"], up)]
    if abs(x - edge) >= margin - 1e-9 or prev.get("raw") == new: return new, False
    return prev["band"], True

def rounds():
    p = os.path.join(DATA, "rounds")
    if not os.path.isdir(p): raise Err("no data here yet: run init first")
    return [json.load(open(os.path.join(p, f), encoding="utf-8")) for f in sorted(os.listdir(p)) if f.endswith(".json")]

def validate(a):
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
            out[m][d] = {"score": float(s), "evidence": (v.get("evidence") or "").strip(), "outside_evidence": v.get("outside_evidence") is True}
    if not out: raise Err("no scores given")
    for k, v in (a.get("measured") or {}).items():
        known = {"revenue_share_largest_client_pct", "pulse_response_rate_pct", "churn_probability_on_funded_project", "leadership_rating_gap", "ai_project_data_sensitivity"}
        if k not in known: raise Err("unknown measured value '%s'. Use: %s" % (k, ", ".join(sorted(known))))
        if isinstance(v, bool) or not isinstance(v, (int, float)): raise Err("%s must be a number" % k)
        top = {"churn_probability_on_funded_project": 1, "leadership_rating_gap": 9, "ai_project_data_sensitivity": 5}.get(k, 100)
        if not 0 <= v <= top: raise Err("%s must be between 0 and %s" % (k, top))
    sig = {base_r["signal"] for x in MODS.values() for base_r in x["routes"]}
    for e in a.get("events") or []:
        if e not in sig: raise Err("unknown event '%s'. Known: %s" % (e, "; ".join(sorted(event_names()))))
    return out

def event_names():
    known = {d["name"] for m in MODS for d in dims(m)} | set(SEC) | {"AERI overall subscore", "Any DNA dimension", "M01.data_hygiene", "DNA variance signal", "Concentration signal", "Concentration flag signal", "Pulse response rate", "Churn probability", "Project Data Sensitivity score"}
    return {r["signal"] for x in MODS.values() for r in x["routes"] if base(r["signal"]) not in known and r["signal"] not in known}

def compute(a, prev=None):
    sc = validate(a); pv = (prev or {}).get("cells", {}); cells, notes, comp = {}, [], {}
    for m in sc:
        for d, v in sc[m].items():
            s = v["score"]
            dna = m == "M01" and (d in SEC or any(x["name"] == d and x["block"] == DNA for x in dims(m)))
            missing = dna and s > EVIDENCE_CAP and not v["outside_evidence"]
            if missing:
                notes.append("%s held at 3.5: a leadership rating needs outside evidence under 12 months old to score green." % d); s = EVIDENCE_CAP
            k = owner_of(m, d); b, held = band(s, 2.0, 3.5, 0.25, pv.get(k))
            if k in SAFETY_CELLS and k in pv and s >= 2.0 and pv[k]["band"] == "red" and not a.get("independent_rescore"):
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
                elif val - edge < 5 and pa.get("raw") != raw: mode = pa["band"]; why = "score improved, but not by the 5-point margin"
                elif raw == "green" and pa["band"] == "red" and val - 70 < 5: mode = "amber"
        aeri = {"value": val, "band": mode, "raw": raw, "note": why}
    if a.get("_second"):
        for m, ds in validate(a["_second"]).items():
            for d, v in ds.items():
                k = owner_of(m, d)
                if k in cells and rawband(v["score"], 2.0, 3.5) != rawband(sc[m][d]["score"], 2.0, 3.5): cells[k]["contested"] = v["score"]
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
    return {"company": a["company"], "date": a.get("date") or datetime.date.today().isoformat(), "scores": sc, "measured": meas, "events": sorted(ev), "cells": cells, "composite": comp, "aeri": aeri, "fired": fired, "notes": notes}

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

def report(res):
    L = ["# VWCG OS report: %s" % res["company"], "", "Scored %s. Colours come from the published VWCG OS anchors, bands and routes." % res["date"], ""]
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
        if fs: L += ["## %s" % t, "", s, "", "| Because of | Module that changes | What changes |", "| --- | --- | --- |"] + ["| %s | %s %s | %s |" % (f["signal"], f["to"], MODS[f["to"]]["name"], re.sub(r"\s*\((?:spine )?RT-[^)]*\)", "", f["does"])) for f in fs] + [""]
    amb = [k.split("|")[1] for k, c in res["cells"].items() if c["band"] == "amber"]
    if amb: L += ["**Check again in 30 days:** " + ", ".join(amb) + ".", ""]
    left = [m for m in MODS if m not in res["composite"]]
    want = sorted({f["to"] for f in res["fired"] if f["to"] in left})
    if left: L += ["## Score next", "", ("Your results point to: " + ", ".join("%s %s" % (m, MODS[m]["name"]) for m in want) + "." if want else "Not scored yet: " + ", ".join(left) + "."), ""]
    L += ["## Limits of this report", "", "- Scores are judgments against written anchors. In published tests with AI scorers and invented companies, scorers did not agree well enough to pass. Have a second person score the same evidence.", "- General business information, provided as is, without warranty. It is not legal, financial, tax, security or other professional advice.", "- AI makes mistakes. Check every result before you act on it. You use it at your own risk. Full terms: DISCLAIMER.md and LICENSE.", "",
          "The system is free. The full playbooks, the working templates and the implementation are the paid work: https://worldconsultinggroup.com", "", "VWCG OS by Kamyar Shah, World Consulting Group: https://phdblog.com/wcgos/. Built with AI tools."]
    return "\n".join(L) + "\n"

def ai_check(u, res):
    for k in ("name", "connects_to_company_systems", "runs_on_schedule", "person_reviews_every_output", "personal_or_regulated_data", "restricted_data"):
        if k not in u: raise Err("use.json needs '%s'" % k)
        if k != "name" and not isinstance(u[k], bool): raise Err("'%s' must be true or false" % k)
    if not res or not res.get("aeri"): raise Err("score Module 1 first: the AI gate needs it")
    b = res["aeri"]["band"]; dep = u["connects_to_company_systems"] or u["runs_on_schedule"] or not u["person_reviews_every_output"]
    L = ["# AI use check: %s" % u["name"], "", "Type: %s" % ("AI deployment (Module 7)" if dep else "assistant use (Module 4)")]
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
        got = []
        try:
            t = toolkit.Table(f, tools.OW, [])
            if tools.is_owed(t): got.append((sum(toolkit.known(t.head[c], tools.OW[n]) for n, c in t.map.items()) + len(t.map) * .5 + (6 if sum(tools.bucket(h) is not None for h in t.head) > 2 else 0), "OWED", "unpaid invoices", t))
        except Err: pass
        for k, (fl, need, what) in FIELDS.items():
            try: t = toolkit.Table(f, fl, need)
            except Err as e:
                if "could not find a column" in str(e): continue
                raise
            exact = sum(toolkit.known(t.head[c], fl[n]) for n, c in t.map.items()); got.append((exact + len(t.map) * .5, k, what, t))
        got.sort(key=lambda x: -x[0]); return got
def best(f): g = fits(f); return g[0][1] if g else None
def look(files):
    L = []
    for f in files:
        got = fits(f); L.append("%s:" % os.path.basename(f))
        if not got:
            rows, _ = toolkit.read_rows(f); full = lambda r: sum(bool(str(x).strip()) for x in r); wide = max((full(r) for r in rows[:60]), default=0); top = next((r for r in rows[:25] if full(r) >= max(1, wide * .6)), [])
            L.append("  Not sure what this file is. Columns: %s. Choose the module by what the columns mean, then map every column when you run it." % "; ".join(re.sub(r"\s+", " ", str(x)).strip() for x in top[:20] if str(x).strip())); continue
        t0 = got[0][3]; hs = [h for h in t0.head if h]; sure = (len(t0.map) + (sum(toolkit.in_time([h]) is not None or toolkit.parse_date(h) is not None or bool(re.match(r"^(w|wk|week|q)? ?\d", toolkit.norm(h))) for h in t0.free) if got[0][1] == "M03" else 0)) >= .65 * len(hs) and (got[0][1] == "M03" or sum(toolkit.known(t0.head[c], (tools.OW if got[0][1] == "OWED" else FIELDS[got[0][1]][0])[n]) for n, c in t0.map.items()) * 2 >= len(t0.map)) and ((got[0][1] == "OWED" and ("inv" in t0.map or sum(tools.bucket(h) is not None for h in t0.head) > 2 or ("open" in t0.map and bool(re.search(r"balance|open|outstanding|owed|unpaid|due|receivable", toolkit.norm(t0.head[t0.map["open"]])))))) or got[0][1] != "OWED" and all(toolkit.known(t0.head[t0.map[n]], FIELDS[got[0][1]][0][n]) for n in FIELDS[got[0][1]][1])) and (got[0][1] != "M07" or any(k in t0.map for k in ("task", "account", "connects", "auto"))) and (len(got) < 2 or got[0][0] > got[1][0] + .9)
        if not sure: L.append("  Not sure what this file is. Columns: %s. Choose the module by what the columns mean, not by the order here." % "; ".join(re.sub(r"\s+", " ", h) for h in hs[:20]))
        for i, (_, k, what, t) in enumerate(got[:3]): L.append("  %s run %s   looks like %s, %d records" % (("best:" if sure else "maybe:") if not i else "also:", k.replace(" roles", "").replace(" risks", ""), what, len(t.rows)))
    return "\n".join(L)
def vision(v, today):
    r = toolkit.Result("M01", "Intelligent Foundations", today, ["vision.json"]); p = []; ns = str(v.get("north_star") or "").strip(); n = len(ns.split())
    if not ns: p.append("There is no destination sentence. Write one.")
    else:
        if n > 15: p.append("The destination has %d words. The limit is 15, so cut %d." % (n, n - 15))
        if not re.search(r"\d|zero|half|double|first", ns, re.I): p.append("The destination has no number in it, so nobody can tell when you arrive. Add one with a date.")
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
    r.rule("Published: 15 words or fewer, three pillars, one number each, assumptions named."); r.rule("Our own check: an owner per pillar and a break point per assumption."); r.limit("This checks the form of the vision. It cannot tell whether the goal is the right one."); r.evidence("Documentation Completeness", "One-page vision exists, %d checks failed." % len(p))
    if p: r.next("Rewrite the vision on one page and check it again. Start here: " + p[0], "CEO", today + datetime.timedelta(days=14))
    return r

def main(argv=None):
    for o in (sys.stdout, sys.stderr):   # Windows consoles default to a code page that cannot print every name
        if hasattr(o, "reconfigure"): o.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="vwcg.py COMMAND ...")
    ap.add_argument("cmd"); ap.add_argument("rest", nargs="*"); ap.add_argument("--map", action="append", default=[]); ap.add_argument("--inventory", action="store_true")
    for o in ("out", "second", "names", "early", "proposal", "won", "lost", "places", "team", "owner", "by", "result", "checked", "reason", "rule", "asked", "approved", "end", "start", "today"): ap.add_argument("--" + o)
    ap.add_argument("--dates", choices=["dmy", "mdy"])
    for o in ("target", "cash", "income", "costs", "goal"): ap.add_argument("--" + o, type=float)
    ap.add_argument("--window", type=int); a, more = ap.parse_known_args(argv)
    if any(x.startswith("-") for x in more): ap.error("unknown option: " + " ".join(more))
    a.rest += more; c, R = a.cmd, a.rest
    try:
        today = running.day(a.today, "--today") if a.today else datetime.date.today()
        def need(n, what):
            if len(R) < n: raise Err("%s needs %s" % (c, what))
        js = lambda f: json.load(open(f, encoding="utf-8-sig"))
        def save(r, notes=(), used=""):
            toolkit.store(r); t = running.render(r.d, MODS, notes, used)
            if a.out: open(a.out, "w", encoding="utf-8").write(t)
            print(t if not a.out else "%s\nwrote %s" % (r.d["headline"], a.out))
        def out(t):
            if a.out:
                with open(a.out, "w", encoding="utf-8") as f: f.write(t)
                print("wrote " + a.out)
            else: print(t)
        if c == "init": os.makedirs(os.path.join(DATA, "rounds"), exist_ok=True); print("ready: %s" % DATA)
        elif c == "look": need(1, "a file"); print(look(R))
        elif c == "run":
            need(1, "a module and a file"); m = R[0].upper(); fs = R[1:]
            if m == "M01": raise Err("Module 1 uses: vision, questions M01, score")
            if m == "M13": raise Err("Module 13 uses: week, friday, month, quarter, chain, work")
            if m in ("M05", "UNPAID") and fs and "=" not in fs[0] and os.path.exists(fs[0]):
                try: m = "OWED" if m == "UNPAID" or (tools.is_owed(toolkit.Table(fs[0], tools.OW, [])) and "OWED" == best(fs[0])) else m
                except Err: pass
            if m not in ["M%02d" % i for i in range(2, 13)] + ["OWED"]: raise Err("tools exist for M02 to M12, and OWED for unpaid invoices")
            if not fs and m != "M09": raise Err("give a file")
            mp = {}
            ex = [x for x in fs if "=" in x and not os.path.exists(x)]; fs = [x for x in fs if x not in ex]   # accept every way people write the column list
            a.map = [y for x in a.map + ex for y in (re.split(r"[,;]\s*(?=\w+=)", x))]
            for x in a.map:
                if "=" not in x: raise Err("use --map field=\"Column name\"")
                k, v = x.split("=", 1); mp[k.strip()] = v.strip()
            opt = dict(map=mp, dates=a.dates, inventory=a.inventory, names=[x.strip() for x in a.names.split(",")] if a.names else None, window=a.window, early=a.early, proposal=a.proposal, won=a.won, lost=a.lost, places=js(a.places) if a.places else None, target=a.target, cash=a.cash, income=a.income, costs=a.costs, goal=a.goal, team=js(a.team) if a.team else None)
            if opt["names"] and len(opt["names"]) < len(fs): raise Err("--names needs one name per file")
            r, t = getattr(tools, m.lower())(fs, opt, today)
            if t and getattr(t, "asof", None) and (today - t.asof).days > 31: t.notes.append("The file says it is from %s, %d days ago. Everything about dates is measured against today, so export it again before you act." % (t.asof.isoformat(), (today - t.asof).days))
            save(r, t.notes if t else (), (t.used() + ((" In the second file: " + r.d["columns2"]) if r.d.get("columns2") else "")) if t else "")
        elif c == "vision": need(1, "vision.json"); save(vision(js(R[0]), today))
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
            need(1, "answers.json"); os.makedirs(os.path.join(DATA, "rounds"), exist_ok=True); old = rounds(); ans = js(R[0])
            if not isinstance(ans, dict): raise Err("answers.json must be one object")
            if a.second: ans["_second"] = js(a.second); ans["_second"].setdefault("company", ans.get("company"))
            if old and old[-1]["company"] != ans.get("company"): raise Err("this folder holds %s. Use another folder for another company." % old[-1]["company"])
            res = compute(ans, old[-1] if old else None)
            with open(os.path.join(DATA, "rounds", "%03d-%s.json" % (len(old) + 1, res["date"])), "x", encoding="utf-8") as f: json.dump(res, f, indent=1, ensure_ascii=False)
            n = running.work_sync(*queue(res)); print("saved round %d. New work proposed: %d. Next: report" % (len(old) + 1, n))
        elif c in ("report", "compare", "ai-check"):
            rs = rounds()
            if not rs: raise Err("nothing scored yet: run score first")
            if c == "compare":
                if len(rs) < 2: raise Err("compare needs two scoring rounds")
                out(compare(rs[-2], rs[-1]))
            elif c == "ai-check": need(1, "use.json"); out(ai_check(js(R[0]), next((x for x in reversed(rs) if x.get("aeri")), None)))
            else: out(report(rs[-1]))
        elif c == "since":
            for f in R:   # a file given here is read first, then compared
                m = best(f)
                if not m or m in ("M04", "M09", "M11", "M12"): raise Err("run the new file first, then use since without a file")
                r, t = (tools.owed if m == "OWED" else getattr(tools, m.lower()[:3]))([f], dict(map={}, dates=a.dates, inventory=" --inventory" in m, names=None, window=None, early=None, proposal=None, target=a.target, cash=a.cash, income=a.income, costs=a.costs, goal=a.goal, team=None), today); toolkit.store(r)
            out(running.since(MODS, today, running.day(a.start, "--start") if a.start else None))
        elif c == "chain": out(running.chain(MODS))
        elif c == "week": out(running.monday(MODS, today))
        elif c == "friday": out(running.friday(today))
        elif c == "month": out(running.month(MODS, today))
        elif c == "quarter": out(running.quarter(running.day(a.start, "--start") if a.start else today))
        elif c == "page":
            p = os.path.join(DATA, "rounds"); rs = rounds() if os.path.isdir(p) else []; print("wrote " + running.page(MODS, rs[-1] if rs else None, MODE, today))
        elif c == "work":
            w = R[0] if R else "list"
            if w == "sync": print("new work proposed: %d" % running.work_sync(*queue(rounds()[-1] if rounds() else (_ for _ in ()).throw(Err("nothing scored yet")))))
            elif w == "start": need(2, "a number"); x = running.work_start(R[1], a.owner, today); print("running: %s, %s, due %s" % (x["name"], x["owner"], x["due"]))
            elif w == "close": need(2, "a number"); x = running.work_close(R[1], a.result, a.by, today); print("%s: %s" % (x["state"], x["name"]))
            elif w == "list": out("\n".join(["# Work", ""] + running.table(["No.", "Work", "State", "Owner", "Due", "Because", "Done when"], [[x["id"], x["name"] + (" (safety)" if x["safety"] else ""), x["state"], x["owner"] or x["role"], x.get("due", "%d weeks" % x["weeks"]), ", ".join(x["why"]), x["outcome"]] for x in running.get("work")])))
            else: raise Err("work takes sync, start or close")
        elif c == "action":
            w = R[0] if R else "list"
            if w == "add": need(2, "the text"); print("action %d saved" % running.act_add(" ".join(R[1:]), a.owner, a.by, today)["id"])
            elif w == "done": need(2, "a number"); running.act_set(R[1], "done", a.checked, "", today); print("done")
            elif w == "carry": need(2, "a number"); running.act_set(R[1], "carried", "", a.reason, today); print("carried")
            elif w == "list": out("\n".join(["# Actions", ""] + running.table(["No.", "Action", "Owner", "By", "State"], [[x["id"], x["what"], x["owner"], x["by"], x["state"]] for x in running.get("actions")])))
            else: raise Err("action takes add, done or carry")
        elif c == "exception":
            if R and R[0] == "add": x = running.exc_add(a.rule, a.reason, a.asked, a.approved, a.end, today); print("exception %d saved, ends %s%s" % (x["id"], x["end"], ", last renewal" if x["renewal"] else ""))
            else: out("\n".join(["# Exceptions", ""] + running.table(["Rule", "Reason", "Asked", "Approved", "Ends"], [[x["rule"], x["reason"], x["asked"], x["approved"], x["end"]] for x in running.get("exceptions")])))
        else: raise Err("unknown command '%s'. Run with -h to see them." % c)
    except (Err, OSError, json.JSONDecodeError, UnicodeDecodeError, toolkit.zipfile.BadZipFile) as e: print("error: %s" % e, file=sys.stderr); return 2
    return 0
if __name__ == "__main__": sys.exit(main())
