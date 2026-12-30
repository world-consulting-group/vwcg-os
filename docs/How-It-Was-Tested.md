# How it was tested

All companies below are invented. No client data was used.

## The numbers
- **100 invented small companies** in many trades, each with several folders of export files for the modules: deals, clients, invoices, customer lists, procedures, scorecards, projects and more.
- **Made messy on purpose.** Title lines, total rows, notes, blank columns, mixed date styles, currencies, odd headings, several file types, and column names written by ten different AI models.
- **The right answers were worked out first** by separate code, before the tool saw a file.

| Round | Company folders | Fully right |
| --- | --- | --- |
| Version 1.1, before this work | 100 | 5 |
| 1, column names the tool had never met | 300 | 261 |
| 2, two more sets of names | 300 | 263 |
| 3, two more sets, with harder dates and numbers | 300 | 298 |
| 4, two more sets | 300 | 297 |
| 5, one new set and one used before | 300 | 299 |
| 6, new folders, on the published version 1.2 | 300 | **300** |

One folder means 16 file checks, and all 16 have to be right. After every round, each miss was fixed at the cause. In the last round the folders were new, and the column names came from sets used in earlier rounds.

## The conversations
An AI assistant also had to answer owners in plain words.

- **50 conversations with Claude.** In 42 of them, the main answer matched our key, and one of those had a wrong count further down. In three, Claude gave our figure as one of two possible readings and asked the owner to choose. In four of the five about procedures, Claude placed vague titles in another area, so its coverage figure differed. One was wrong: it reported seven open roles where the file had two.
- **100 conversations with a small, low-cost GPT model.** Of these, 82 gave the right figures. Another 7 placed procedures differently than our key. The last 11 were wrong or incomplete, mostly because of a column or a sales stage that it read wrongly. Use a stronger model when you can.

The conversations ran on the builds just before the final one.

## What this does not prove
- Invented files are not your files. Your export can hold something nobody thought of.
- The tests show that the arithmetic and the reading are right. They do not show that our starting limits fit your company. See [Tuning the Limits](Tuning-the-Limits.md).
- An AI can still misread a column. Every result lists the columns it used, so look at that line before you act.

## Check it yourself
The unit tests and ten difficult cases with their files are in [the tests folder](https://github.com/world-consulting-group/vwcg-os/tree/main/tests).

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
