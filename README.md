# VWCG OS, free edition

**Before:** the pipeline report says $110,000.
**After one file:** $40,000 passes the rules. Alpha has sat in discovery for 20 days against a limit of 14. Gamma has no close date and no next step. Ann fixes Alpha by January 5.

**Before:** the scorecard shows win rate and delivery, and nobody worries.
**After adding the customer lists and the scorecard:** a third of the CRM records look like copies. So the win rate and the proposal count cannot be trusted yet. **After adding the readiness scores and the AI list:** the churn model reads from the same CRM, which is one more reason why it may not run. Red data hygiene and two recent incidents are the others.

That second one is the point. A problem in one list does not stay there. VWCG OS carries it to the other checks that read it.

The figures come from the invented company in [example](vwcg-os/example). Its days are counted to December 29, 2026, so you see the same figures on any day. They stand for each file on its own. Once the readiness scores of the example are loaded as well, the limit for early deals falls from 14 to 10 days, and the pipeline shows $30,000. Example results stay in a folder of their own and never mix with yours.

## Pick one headache
You do not need 13 files on the first day. Export one thing you already have.

| What keeps you up at night | Give it this file | It runs |
| --- | --- | --- |
| "The pipeline looks full and nothing closes." | your deals | Sales Velocity Engine |
| "Cash feels tight, and the report says we make money." | your unpaid invoices or aging report | Client Success Loop, money owed |
| "Two systems give me two different answers." | the customer list from each | Integrated Tech Stack |
| "I am not sure which clients I am about to lose." | clients with revenue | Client Success Loop |
| "People use AI tools and nobody knows which." | a list of those tools | AI Deployment Canvas |
| "We talk about the same problems every month." | last month's file and this month's. Say what day the older one is from | the comparison, `since` |

## What one answer looks like
This is real output from the invented company, shortened.

> **Your open pipeline says $110,000. Take out the deals that break a rule (2) and $40,000 is left (36.4%). Of that, 1 deal has a close date that already passed ($10,000), so $30,000 passes every rule and check that could be made.**
>
> | Row | Deal | Amount | Stage | Owner | What is wrong |
> | --- | --- | --- | --- | --- | --- |
> | 4 | Alpha | $50,000 | Discovery | Ann | 20 days in Discovery, limit 14 |
> | 6 | Gamma | $20,000 | Proposal | Bob | no close date; no next step; 22 days in Proposal, limit 21 |
> | 7 | Delta | $10,000 | Discovery | Ann | close date already passed |
>
> **Next move:** Fix or close the deals that break a rule (2), starting with "Alpha" (row 4, $50,000). **Owner:** Ann. **By:** 2027-01-05.

Run the next month's file and it tells you what was fixed. A deal that is missing from the new file is not counted as fixed.

## It reads files as they come
Do not clean anything first. Title lines, total rows, customer groups, odd headings and notes at the bottom are expected. Every result lists the columns it used and the ones it did not. If your stages have their own names, say what they mean and run it again. A file it cannot read safely is refused, with the way to fix it. [Export guides for HubSpot, Salesforce, Pipedrive, QuickBooks and Xero](docs/Export-Guides.md) are in the [guides](docs/README.md).

## What it is
A skill for Claude and other AI assistants that can run Python. Thirteen modules, one company folder. You give it files you already have. Scripts do the arithmetic, not the AI. Every result shows the rows behind it, the rule that fired, one next move with an owner and a date, and what it could not tell.

| Module | Give it | Get back |
| --- | --- | --- |
| 1 Intelligent Foundations | answers on 14 dimensions, your one-page vision | heat map, what AI may do now, where two leaders disagree |
| 2 SOP Codex | your list of procedures | what is missing, in the order to write it |
| 3 KPI Precision Grid | your scorecard | reds, early drops, numbers AI can inflate |
| 4 Integrated Tech Stack | two customer exports, or your software list | duplicates, missing customers, cost, tools nobody owns |
| 5 Client Success Loop | clients with revenue | revenue at risk, concentration, who may expand |
| 5, second part: money owed to you | unpaid invoices or an aging report | who pays late, how much is over 90 days late, whom to call first |
| 6 Sales Velocity Engine | your deals | the pipeline that passes the rules, deals that may be entered twice, what slows it, and which late deals to ask about or take out of the forecast |
| 7 AI Deployment Canvas | the AI tools people use | go, wait or pause for each one |
| 8 Agile Capital Allocation | projects and budgets | release, hold or freeze, whether the cash covers it, and how long cash lasts |
| 9 Exit and Acquisition Layer | earnings lines | restated earnings, questions a buyer will ask |
| 10 Change Enablement Sprint | go-live dates | a dated plan, overload, launches that too few people use |
| 11 People and Culture Analytics | survey results, open roles | whether to trust the survey, projects that hiring delays |
| 12 Cyber, Data Privacy and Security | where your data lives | four tiers, missing privacy reviews, an incident sheet |
| 13 Core Execution | nothing new | what was fixed since the last run, Monday agenda, Friday close-out, monthly reviews, 90-day calendar |

The rules are published in full at [phdblog.com/wcgos](https://phdblog.com/wcgos/).

## Start
1. Download [vwcg-os.zip](https://phdblog.com/downloads/vwcg-os.zip).
2. Add it to your AI assistant as a skill. [Install steps with no GitHub knowledge needed](https://phdblog.com/wcgos/free-edition/).
3. Attach one export and say: "Run VWCG OS on this file."

No assistant? The scripts run alone with Python 3.8 or newer. Nothing to install. Unpack the ZIP, open a terminal in the folder that holds `vwcg-os`, and start with the sample:

```
python3 vwcg-os/vwcg.py look vwcg-os/example/files/pipeline.csv
python3 vwcg-os/vwcg.py run M06 vwcg-os/example/files/pipeline.csv
python3 vwcg-os/vwcg.py chain
```

`chain` shows how the findings are connected. After the next export of the same file, `since` shows what was fixed.

## Your data
The scripts send nothing anywhere. They save results in a folder called `vwcg-os-data`, in the folder where the command runs. It holds the names of clients and staff, amounts and notes about disputes from your files, and every earlier run, so treat it like the files themselves. **Keep it.** Without it, next month has nothing to compare with. If your AI assistant clears its workspace between chats, download the folder and give it back next time. The AI service you use does process what it reads, under its own terms.

## What it will not do
It does not score or rank named employees, value your company, or give legal, financial, tax or security advice. Module 1 scores are judgments, and two people can score the same company differently. The tool shows where they do.

Deals without a closing date are judged by your own won deals first, except quotes, and by public figures second. For deals past their closing date, fixed day limits apply, and quotes and government deals have rules of their own. Public figures are a rough estimate for your company, and [every source is named](docs/Where-the-Deal-Limits-Come-From.md).

Starting values that are ours and not yet proven are marked "starting value" in every result. Tune them to your company.

## Free and paid
Everything here is free, including for business use. It shows what is broken, who owns it and when it is done. The full playbooks, working templates and the implementation itself are the paid work of [World Consulting Group](https://worldconsultinggroup.com).

## Tests
`python3 tests/test_vwcg.py`, `python3 tests/test_judge.py`, `python3 tests/test_points.py` and `python3 tests/test_tools.py`. The last one needs `openpyxl` to make test files. [How it was tested](docs/How-It-Was-Tested.md) says what the tests show and what they do not.

## Something is wrong or missing?
[Report it here](https://github.com/world-consulting-group/vwcg-os/issues/new/choose), with invented rows and never with real client data. A security or privacy problem goes to the [private form](SECURITY.md). How to help with the code stands in [CONTRIBUTING.md](CONTRIBUTING.md). No GitHub account? [Write to us](https://www.worldconsultinggroup.com/contact-us/).

## License and disclaimer

Free to use, change, share and build on under the [Apache License 2.0](LICENSE). Keep the license and [NOTICE](NOTICE) with your copy.

VWCG OS is provided as is, for general business information only. It is not legal, financial, tax, security or other professional advice. AI makes mistakes, so check every result before you act on it. You use it at your own risk, and the authors accept no liability to the fullest extent the law allows. Read the full [DISCLAIMER](DISCLAIMER.md).
