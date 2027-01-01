# Tuning the limits

Limits marked "Published" come from the module pages. Limits marked "Starting value" are ours, and nobody has proven them for your company. Change them when you have a reason, and write the reason down.

| Setting | Starting value | How to change it |
| --- | --- | --- |
| Which stages are early, proposal, won, lost, or open with no limit | judged from the name | tell the assistant, or `--early`, `--proposal`, `--won`, `--lost`, `--open` |
| Columns that fit no field | asked about | tell the assistant, or `--ignore "Competitor"` |
| What the company sells, for late and undated deals | not said, so only your own won deals and passed dates are used | tell the assistant, or `--sells services`. [Where the limits come from](Where-the-Deal-Limits-Come-From.md) |
| Sales velocity target per day | none | `--target 500` |
| Days until a client should see a first result | none | `--window 30` |
| Share of people who should use a new tool | 80 percent | `--goal 70` |
| Where the newest reading stands | read from the headings | `--newest left` or `--newest right` |
| Slow payer line | more than 25 percent of the open balance over 60 days late | in the code |
| Age limits per stage and client health weights | published, see the module pages | in the code, [tools.py](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/tools.py) |

If you change a published limit in the code, say so beside your results, because they no longer follow the published pages.

Keep one setting for at least a quarter. If the limits move every month, you cannot tell whether the company did.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
