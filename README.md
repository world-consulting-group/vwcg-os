# VWCG OS, free edition

**Before:** the pipeline report says $110,000.
**After one file:** $40,000 is real. Alpha has sat in discovery for 20 days against a limit of 14. Gamma has no close date and no next step. Ann fixes Alpha by January 5.

**Before:** the scorecard shows win rate and delivery, and nobody worries.
**After adding the customer lists and the AI list:** a third of the CRM records look like copies. So the win rate and the proposal count cannot be trusted yet, and the churn model that reads from the CRM is paused.

That second one is the point. Most business tools find a problem and leave it where it is. VWCG OS carries it to every other part of the company that depends on it.

The figures come from the invented company in [example/files](vwcg-os/example/files). Run it yourself.

## What it is
A skill for Claude and other AI assistants that can run Python. Thirteen modules, one company folder. You give it files you already have. Scripts do the arithmetic, not the AI. Every result shows the rows behind it, the rule that fired, one next move with an owner and a date, and what it could not tell.

| Module | Give it | Get back |
| --- | --- | --- |
| 1 Intelligent Foundations | answers on 14 dimensions, your one-page vision | heat map, what AI may do now, where two leaders disagree |
| 2 SOP Codex | your list of procedures | what is missing, in the order to write it |
| 3 KPI Precision Grid | your scorecard | reds, early drops, numbers AI can inflate |
| 4 Integrated Tech Stack | two customer exports, or your software list | duplicates, missing customers, cost, tools nobody owns |
| 5 Client Success Loop | clients with revenue | revenue at risk, concentration, who may expand |
| 6 Sales Velocity Engine | your deals | the pipeline that is real, and what slows it |
| 7 AI Deployment Canvas | the AI tools people use | go, wait or pause for each one |
| 8 Agile Capital Allocation | projects and budgets | release, hold or freeze, and how long cash lasts |
| 9 Exit and Acquisition Layer | earnings lines | restated earnings, questions a buyer will ask |
| 10 Change Enablement Sprint | go-live dates | a dated plan, overload, launches nobody uses |
| 11 People and Culture Analytics | survey results, open roles | whether to trust the survey, projects that hiring delays |
| 12 Cyber, Data Privacy and Security | where your data lives | four tiers, missing privacy reviews, an incident sheet |
| 13 Core Execution | nothing new | Monday agenda, Friday close-out, monthly reviews, 90-day calendar |

The rules are published in full at [phdblog.com/wcgos](https://phdblog.com/wcgos/).

## Start
1. Download `vwcg-os.zip` from the [latest release](../../releases/latest).
2. Add it to your AI assistant as a skill. [Install steps with no GitHub knowledge needed](https://phdblog.com/wcgos/free-edition/).
3. Attach one export and say: "Run VWCG OS on this file."

No assistant? The scripts run alone with Python 3.8 or newer. Nothing to install.

```
python3 vwcg-os/vwcg.py look pipeline.csv
python3 vwcg-os/vwcg.py run M06 pipeline.csv
python3 vwcg-os/vwcg.py chain
```

## Your data
The scripts send nothing anywhere. They save results in a folder called `vwcg-os-data` beside your files. The AI service you use does process what it reads, under its own terms.

## What it will not do
It does not score or rank named employees, value your company, or give legal, financial, tax or security advice. Module 1 scores are judgments, and two people can score the same company differently. The tool shows where they do.

Starting values that are ours and not yet proven are marked "starting value" in every result. Tune them to your company.

## Free and paid
Everything here is free, including for business use. It shows what is broken, who owns it and when it is done. The full playbooks, working templates and the implementation itself are the paid work of [World Consulting Group](https://worldconsultinggroup.com).

## Tests
`python3 tests/test_vwcg.py` and `python3 tests/test_tools.py`. The second one needs `openpyxl` to make test files.

## License and disclaimer

Free to use, change, share and build on under the [Apache License 2.0](LICENSE). Keep the license and [NOTICE](NOTICE) with your copy.

VWCG OS is provided as is, for general business information only. It is not legal, financial, tax, security or other professional advice. AI makes mistakes, so check every result before you act on it. You use it at your own risk, and the authors accept no liability to the fullest extent the law allows. Read the full [DISCLAIMER](DISCLAIMER.md).
