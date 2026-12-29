# Tuning the limits

Limits marked "Published" come from the module pages. Limits marked "Starting value" are ours, and nobody has proven them for your company. Change them when you have a reason, and write the reason down.

| Setting | Starting value | How to change it |
| --- | --- | --- |
| Which stages are early, proposal, won or lost | judged from the name | tell the assistant, or `--early`, `--proposal`, `--won`, `--lost` |
| Sales velocity target per day | none | `--target 500` |
| Days until a client should see a first result | none | `--window 30` |
| Share of people who should use a new tool | 80 percent | `--goal 70` |
| Age limits per stage, client health weights, slow payer line | see the module pages | in the code, [tools.py](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/tools.py) |

Keep one setting for at least a quarter. If the limits move every month, you cannot tell whether the company did.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
