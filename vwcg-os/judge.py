# Copyright 2026 World Consulting Group
# SPDX-License-Identifier: Apache-2.0
"""Judges open deals that are late, or that have no closing date. Your own won deals come first, cited public figures second, silence third.
The sources give the figures. The step from a figure to a limit is ours, and every result says so. It never closes a deal."""
import datetime as dt, json, os, statistics as st
from toolkit import *
SELLS = {"software": "software by subscription", "services": "professional services", "quotes": "service and repair work sold by quote", "government": "contracts with the US federal government", "other": "something else"}
OUT, ASK, NONE = "Take it out of the forecast until the buyer names a new closing date", "Ask the buyer for a closing date", "No judgment"
LATE, GRACE, OWN = 90, 14, 10   # days late before a deal leaves the forecast, days to ask first, own won deals needed
SOFT = ((10000, 35, 50), (50000, 70, 100), (500000, 150, 190), (None, 180, None))   # yearly value below, ask past, out past
SIZES = {"government": (10000, 50000, 250000, 1000000, 10000000), None: (10000, 50000, 500000)}
def data(): return rd(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "deal-days.json"))
def band(x, sells):
    """Which size group an amount belongs to. The upper edge belongs to the next group."""
    return None if x is None or x <= 0 else sum(x >= e for e in SIZES.get(sells, SIZES[None]))
def trade_of(s):
    """A trade by its four-digit NAICS number or by words of its name."""
    g = data()["government"]; n = norm(s); hit = [k for k in g if n[:4] == k and n.isdigit()] or [k for k, v in g.items() if n and norm(v["trade"]) == n] or [k for k, v in g.items() if len(n) > 3 and re.search(r"\b" + re.escape(n), norm(v["trade"]))]
    if len(hit) != 1: raise Err("%s. Write one of these with --trade: %s. If your trade is not in the list, leave --trade out, and government deals get no judgment." % ("no trade called '%s' is in the record" % s if not hit else "'%s' fits more than one trade" % s, "; ".join("%s %s" % (k, v["trade"]) for k, v in g.items())))
    return hit[0]
def own_days(won, sells, start, end):
    """Days from the start to the signature of the company's own won deals, by size. Deals that were typed in after they were won show 0 days, so a group that is half 0 or more is not used."""
    o = {}
    for d in won:
        s, e, b = start(d), end(d), band(d["_amt"], sells)
        if s and e and e >= s and b is not None: o.setdefault(b, []).append((e - s).days)
    r = {}
    for b, v in o.items():
        if len(v) >= OWN and sum(x == 0 for x in v) * 2 < len(v): ask = st.quantiles(v, n=4, method="inclusive")[2]; r[b] = (ask, max(ask, 2 * st.mean(v)), len(v))
    return r
def judge(r, t, opens, won, a, today, cur):
    """Adds one ruling for each open deal that is late or has no closing date, and says what each ruling rests on."""
    sells = a.get("sells"); gov = sells == "government"; D = data(); src = D["sources"]; used = []; rows = []; miss = {}; seen0 = {}; dollars = []   # filled when a limit in US dollars met an amount
    if a.get("trade") and not gov: raise Err("--trade belongs to --sells government")
    trade = D["government"][trade_of(a["trade"])] if a.get("trade") else None
    for x in past("M06"):   # the day each late deal was first seen late with this same date
        if x["date"] < today.isoformat():
            for k, v in (x["facts"].get("seen_late") or {}).items(): seen0[k] = min(v, seen0.get(k, v))
    begin = "posted" if gov else "created"; start = lambda d: t.date(d, begin)
    plan = t.has("close") and not t.has("closed") and re.search(r"expect|estimat|forecast|project|target|anticipat|planned", norm(t.head[t.map["close"]]))
    own = {} if plan else own_days(won, sells, start, lambda d: t.date(d, "closed") or d["_cl"])
    if plan and len(won) >= OWN: r.limit("Your own won deals were not used to judge open ones, because the file has only an expected date for them. Export the date each deal was won.")
    typed = sum((e := t.date(d, "closed") or d["_cl"]) is not None and e == start(d) for d in won)
    if not plan and typed * 2 >= len(won) >= OWN: r.limit("Of your %d won deals, %d were opened and won on the same day, so they were probably typed in afterwards. Groups where that holds for half or more were not used to judge open deals." % (len(won), typed))
    late = {}; say = lambda k: used.append(k) if k not in used else None
    def skip(why): miss[why] = miss.get(why, 0) + 1; return NONE, why
    def by_age(d, mine=True):
        """(ruling, reason) from the days a deal has been open. mine=False leaves the company's own won deals aside."""
        s = start(d)
        if s is None: return skip("the day the buyer's request was posted is not in the file" if gov else "the day the deal was opened is not in the file")
        n = (today - s).days; b = band(d["_amt"], sells)
        if n < 0: return skip("the opening day is still to come")
        if mine and sells != "quotes" and b in own:
            ask, out, c = own[b]; say("own"); w = "%d days open. Three in four of your %d won deals of this size were signed by day %d. The limit for taking it out is day %d" % (n, c, ask, out)
            return (OUT if n > out else ASK if n > ask else None), w
        if sells == "quotes":
            say("level"); return (ASK if n > 7 else None), "%d days open, reminder %s" % (n, "after 30 days, the second one" if n > 30 else "after 7 days")
        if sells == "services":
            say("spi"); return (OUT if n > 180 else ASK if n > 120 else None), "%d days open. Ask past 120, out past 180" % n
        if sells == "software":
            if cur != "$": return skip("the outside figures for software are in US dollars")
            if b is None: return skip("the amount is missing, and the limit depends on the size")
            dollars.append(1); top, ask, out = SOFT[b]; [say(k) for k in (("revspire", "ebsta23") if out else ("visionary",))]
            return (OUT if out and n > out else ASK if n > ask else None), "%d days open. For this size: ask past %d, %s" % (n, ask, "out past %d" % out if out else "never out for its age")
        if gov:
            if trade is None: return skip("the trade was not given. Name it with --trade, in words or by its four-digit NAICS number")
            if cur != "$": return skip("the government record is in US dollars")
            if b is None: return skip("the amount is missing, and the government record goes by size")
            dollars.append(1)
            if b == 0 or d["_amt"] > 10000000: return skip("the government record covers $10,000 to $10 million")
            c = trade["sizes"][min(b, 4) - 1]
            if c is None: return skip("the record holds too few wins of this trade and size")
            mid, nine, wins = c; say("usa"); say("sam"); ld = trade["late_day"]; w = "%d days since the request. Half of %s comparable wins came by day %d, nine in ten by day %d. From day %d on, fewer than 1 in 4 open requests of this trade still ended in an award" % (n, "{:,}".format(wins), mid, nine, ld)
            return (OUT if n > nine and n > ld else ASK if n > mid else None), w
        return skip("no outside figure fits, and there are fewer than %d won deals of this size with both dates" % OWN)
    for d in opens:
        cl = d["_cl"]
        if cl is not None and cl >= today: continue   # a date ahead is an answer
        if cl is not None:
            n = (today - cl).days; k = norm(d["name"]) + "|" + cl.isoformat(); first = seen0.get(k, today.isoformat()); late[k] = min(first, late.get(k, first)); known_ = (today - dt.date.fromisoformat(first)).days; w = "%d days past its closing date" % n
            if gov:
                v, x = by_age(d, False); v = OUT if v == OUT else ASK; w += ". " + x if v == OUT or "days since" in x else ""
            elif sells == "quotes" or n <= LATE: v = ASK
            elif known_ >= GRACE: v = OUT; w += ", and still the same date %d days after the tool first named it" % known_
            else: v = ASK; w += ". Without a new date it leaves the forecast on %s" % (dt.date.fromisoformat(first) + dt.timedelta(days=GRACE)).isoformat()
            say("level") if sells == "quotes" else None if gov else say("ebsta25")
        else:
            v, w = by_age(d); w = "No closing date. " + w[0].upper() + w[1:]
        if v: rows.append((d, v, w))
    r.fact("seen_late", late)
    if dollars and NOCUR in t.notes: r.limit(NOSIGN)
    if not rows: return
    rank = {OUT: 0, ASK: 1, NONE: 2}; rows.sort(key=lambda x: (rank[x[1]], -(x[0]["_amt"] or 0))); out, ask = ([d for d, v, _ in rows if v == z] for z in (OUT, ASK)); val = lambda v: usd(sum(d["_amt"] or 0 for d in v), cur)
    if out or ask: r.say("Late or undated deals: %s. \"Still reviewing\" is not a date. Nothing is closed, and you can put any deal back." % ", and ".join((["take %d out of the forecast until the buyer names a new closing date (%s)" % (len(out), val(out))] if out else []) + (["ask the buyer about %d%s (%s)" % (len(ask), " more" if out else "", val(ask))] if ask else [])))
    r.table("What to do with each late or undated deal", ["Row", "Deal", "Amount", "What to do", "Why"], [[d["_row"], d["name"], usd(d["_amt"], cur), v, w] for d, v, w in rows])
    r.fact("judged_out", sorted(norm(d["name"]) for d in out)); r.fact("judged_out_value", round(sum(d["_amt"] or 0 for d in out), 2))
    for w, n in miss.items(): r.limit("No judgment on the age of %d deal%s: %s." % (n, "" if n == 1 else "s", w))
    if sells is None and any(x.startswith("no outside figure") for x in miss): r.limit("Say what the company sells, and deals without a closing date can be judged by their age: %s." % ", ".join(SELLS[k] for k in list(SELLS)[:4]))
    lims = {"ebsta25": "Late deals. Of deals in this source that were past their closing date, 18 percent were won at one week, 13 at one month and 8 at three months. That describes past deals and is not the chance of yours. Our limits: ask at once, out after more than %d days late, and only %d days after the tool first named the deal." % (LATE, GRACE),
        "revspire": "Software by yearly value. Won deals took 20, 45 and 90 days in the middle, and the slowest quarter began at 35, 70 and 150. Our limits: ask past the slowest quarter, out past about twice the average, which we estimated from three points.", "ebsta23": "Deals past twice the average age: 3 percent were won in this source. We took the idea of twice the average from it.",
        "visionary": "Software deals above $500,000 a year took 184 days in the middle up to $1 million and 284 above. So the tool asks past 180 days and never takes one out for its age.", "spi": "Professional services. 91 days on average in 2024 and 87 in 2025, from the qualified lead to the signature. Our limits: ask past 120, out past about twice the average.",
        "level": "Quotes. Won quotes were accepted after 2 days in the middle, and lost ones were marked lost after 29. Our reminders: after 7 and after 30 days. No figure says when a quote is dead, so none is taken out.",
        "usa": "Government wins of small firms after competition, by trade and size. It says how long real wins took, and nothing about your chance to win.", "sam": "Government requests, awarded or not, by trade. A deal goes out only when it is past nine in ten wins of its size and also past this late day."}
    for k in used:
        if k == "own": r.rule("Your own won deals, %d or more of the same size: ask past the day by which three in four were signed, out past twice their average, or past that first day if it comes later. The two limits are our choice." % OWN)
        else: r.rule("%s Source: %s, %s, read %s." % (lims[k], src[k][0], src[k][1], D["read"]))
    if [k for k in used if k != "own"]:
        names = [src[k][0].split(",")[0] for k in used if k != "own"]; names = list(dict.fromkeys(names))
        if set(used) - {"own", "usa", "sam"}: r.limit("The limits for late and undated deals are an educated guess. Private companies do not have to publish how long their deals take, so there is no central record. The limits used here rest on %s, and the step from their figures to the limit is ours. Many such sources count software firms, they measure in different ways, and they often differ by 30 percent or more, for manufacturers by more than three times. Your own numbers are better, and even they carry a margin of error. Take it for what it is, a rough estimate." % " and ".join(names))
        if set(used) & {"usa", "sam"}: r.limit("The government record covers competed federal requests won by small firms. It says nothing about private buyers, about sole-source awards or about your chance to win. Many small wins in it have no request date.")
    if "own" in used and not t.has("closed"): r.limit("The column \"%s\" was read as the day your won deals were signed, because the file has no separate column for it. If it holds the expected day, export the day each deal was won." % cell(t.head[t.map["close"]]))
    if sells == "software": r.limit("Amounts were read as the value of one year. If they cover several years, the limits are too long for these deals.")
    if own or sells: r.limit("The whole file was judged as one kind of business%s. If you sell very different things, run each one on its own." % (": " + SELLS[sells] if sells else ""))
