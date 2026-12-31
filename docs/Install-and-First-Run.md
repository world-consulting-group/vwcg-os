# Install and first run

1. Download the ZIP file from [the free edition page](https://phdblog.com/wcgos/free-edition/). That page has the current install steps with no GitHub knowledge needed.
2. Add the ZIP to your AI assistant as a skill. The assistant must be able to run Python. Use a strong, current model. In our tests a small, older one gave the right answer in only 36 of 100 conversations. That was on version 1.2, and it was not repeated.
3. Start a new chat, attach one export and say: **"Run VWCG OS on this file."**

## What good looks like
With the deals of our invented sample company, the first line reads:

> **Your open pipeline says $110,000. Take out the deals that break a rule (2) and $40,000 is left (36.4%). Of that, 1 deal has a close date that already passed ($10,000), so $30,000 passes every rule and check that could be made.**

Above it stands EXAMPLE, because the company is invented. Its days are counted to December 29, 2026, so the line reads the same on any day, as long as no other example file is loaded. Try it with the same file: [pipeline.csv](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/example/files/pipeline.csv).

## No assistant?
The scripts run alone with Python 3.8 or newer. There is nothing else to install. Unpack the ZIP first. Then open a terminal in the folder that now holds `vwcg-os`, and start with the sample:

```
python3 vwcg-os/vwcg.py look vwcg-os/example/files/pipeline.csv
python3 vwcg-os/vwcg.py run M06 vwcg-os/example/files/pipeline.csv
```

Then give your own file in the place of the sample. On Windows the command may be `py` in the place of `python3`.

When a column has a heading that the tool does not know, it stops and says which one it needs. Tell it with `--map`, once for each column, with the name of the field first and your heading after it:

```
python3 vwcg-os/vwcg.py run M06 deals.csv --map amount="Est. Size" --map owner="Handled by"
```

Your own sales stages are named in the same way, for example `--won "Job Confirmed" --early "First Call"`. The answer always names the fields that you can use.

Once some files are loaded, these need no file:

```
python3 vwcg-os/vwcg.py week
python3 vwcg-os/vwcg.py friday
python3 vwcg-os/vwcg.py chain
python3 vwcg-os/vwcg.py page
```

The limits for AI need your own scores first. `questions M01` prints the questions, and `score answers.json` reads your answers. The file `vwcg-os/example/answers.json` shows the form.

`week` prints the agenda for Monday, `friday` the close-out, `chain` shows how the findings are connected, and `page` writes the company page. When somebody else has checked that a next move is done, `action done M06 --checked "Name"` takes it off the agenda. For the sample, add `--example`. The code of the move stands on the agenda.

`look` says which module fits the file. When it is not sure, it says so and lists the columns.

## Questions worth asking first
- "Here are our open deals. How much of this pipeline is real?"
- "Here is our aging report. Who do I call first?"
- "Here are the customer lists from two systems. Do they match?"
- "This is the new export. What was fixed since last month?"

## Keep the results folder
Results are saved in `vwcg-os-data`. It is the memory of the system: what was open, what was promised and what the AI rules rest on. If your assistant clears its files between chats, ask it for the folder at the end and attach it next time.

No earlier run? Give last month's file first and say what day it is from. From the command line, that is `--today 2026-11-30`. Then give the new file.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
