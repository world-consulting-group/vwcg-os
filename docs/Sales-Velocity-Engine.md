# Sales Velocity Engine
Module 6. It answers one question: how much of this pipeline passes the rules?

> **Your open pipeline says $110,000. Take out the deals that break a rule (2) and $40,000 is left (36.4%). Of that, 1 deal has a close date that already passed ($10,000), so $30,000 passes every rule and check that could be made.**

## Columns it reads
| Column | Needed? | Also read under these names |
| --- | --- | --- |
| deal | **yes** | deal name, opportunity name, deal, opportunity, name, title |
| amount | **yes** | amount, deal value, value, deal amount, opportunity amount, price |
| stage | **yes** | stage, deal stage, pipeline stage, stage name |
| expected close date | optional | close date, expected close date, closing date, expected close, closed date, close |
| next step | optional | next step, next activity, next action, next steps, next activity date |
| days in stage | optional | days in stage, time in stage, stage duration, age in stage |
| date the stage began | optional | stage entered, date entered stage, date entered current stage, stage change date, last stage change date |
| created | optional | created, create date, created date, date created, created on, created at |
| request posted, for government deals | optional | request date, solicitation date, posted date, posting date, rfp date |
| owner | optional | owner, deal owner, opportunity owner, rep, sales rep, account executive |
| lost reason | optional | lost reason, loss reason, closed lost reason, reason lost, lost reason code |

At least one of close date, next step or time in stage has to be there. Include won and lost deals to get a win rate and a cycle length.

## Limits
Published limits and our own starting values are marked in every result.
- An open deal needs a close date and a next step.
- Early stages: 14 days. Proposal stages: 21 days. With a red forecast score in module 1, early stages get 10 days.
- Hygiene target: 90 percent of these fields clean.
- A close date that has passed is our own check. Such a deal passes the published rules and is named apart.
- Deals that share a name are listed, because they may be entered twice. Nothing is taken off.
- Win rate and velocity appear from 10 closed deals on.

## Late deals, and deals with no closing date
New in 1.4. Each open deal that is past its closing date, or has none, gets one of three answers: ask the buyer for a closing date, take it out of the forecast until the buyer names one, or no judgment.

Say what your company sells, so that the age of a deal can be judged: software by subscription, professional services, service and repair work sold by quote, or contracts with the US federal government. Tell your assistant, or use `--sells software`, `services`, `quotes` or `government`. Government deals also need the trade, for example `--trade "Waste collection"`, and the day the request was posted.

- For deals with no closing date, your own won deals come first, from 10 of the same size on, for every kind except quotes. Include the day each was opened and won.
- Where the rules provide a public figure, the tool uses it, names the source beside the result, and says that the limit is a rough estimate. For government deals it says instead what our count covers and what it does not.
- "Still reviewing" is not a date.
- Nothing is closed and your file is not changed, so you can put any deal back.
- The pipeline that passes the published rules is worked out as before. This ruling stands beside it.

[Where the deal limits come from](Where-the-Deal-Limits-Come-From.md) shows every figure, its source and what we chose ourselves.

## Your stage names
Names such as "Closed Won", "Proposal" or "Discovery" are understood. "Booked", "Signed" and "Accepted" count as won, and the result says so. A name such as "Proposal accepted" or "On hold" can mean several things. The result lists every name it could not place and counts it as open until you say what it means. Tell your assistant, for example: *"Retained means won, Did Not Retain means lost, On hold is open with no limit."* From the command line, put a semicolon between the names.

## Rules in full
[phdblog.com: Sales Velocity Engine](https://phdblog.com/wcgos/sales-velocity-engine/)

---
**Found a mess?** The result names the first thing to fix, who owns it and by when. That part is free and yours to keep. If you want the full playbook put to work in your company, that is what [World Consulting Group](https://worldconsultinggroup.com) does.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
