# Install and first run

1. Download the ZIP file from [the free edition page](https://phdblog.com/wcgos/free-edition/). That page has the current install steps with no GitHub knowledge needed.
2. Add the ZIP to your AI assistant as a skill. The assistant must be able to run Python.
3. Start a new chat, attach one export and say: **"Run VWCG OS on this file."**

## What good looks like
With the deals of our invented sample company, the first line reads:

> **Your open pipeline says $110,000. Take out the deals that break a rule (2) and $40,000 is left (36.4%).**

Try it with the same file: [pipeline.csv](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/example/files/pipeline.csv).

## No assistant?
The scripts run alone with Python 3.8 or newer. There is nothing else to install.

```
python3 vwcg-os/vwcg.py look pipeline.csv
python3 vwcg-os/vwcg.py run M06 pipeline.csv
```

`look` says which module fits the file. When it is not sure, it says so and lists the columns.

## Questions worth asking first
- "Here are our open deals. How much of this pipeline is real?"
- "Here is our aging report. Who do I call first?"
- "Here are the customer lists from two systems. Do they match?"
- "This is the new export. What was fixed since last month?"

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
