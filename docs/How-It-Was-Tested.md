# How it was tested

All companies below are invented. No client data was used.

## The numbers
- **100 invented small companies** in many trades, each with several folders of export files for the modules: deals, clients, invoices, customer lists, procedures, scorecards, projects and more.
- **Made messy on purpose.** Title lines, total rows, notes, blank columns, mixed date styles, currencies, odd headings, several file types, and column names written by nine different AI models.
- **The right answers come from separate code.** It starts from the clean records, which existed before any file was made messy, and never uses the tool. Most totals and colours are worked out in the same run, right after the tool has answered.
- **The tool's questions were answered correctly.** When it did not know a column, a sales stage, a process area or the order of day and month, the test gave the right answer, as an owner would. Dates that could be read both ways were month first in these files. So the table shows what the tool does with correct answers. It does not show that a tool or an assistant reads every messy file alone.

| Round | Company folders | Fully right |
| --- | --- | --- |
| Version 1.1, before this work | 100 | 5 |
| 1, column names the tool had never met | 300 | 261 |
| 2, two more sets of names | 300 | 263 |
| 3, two more sets, with harder dates and numbers | 300 | 298 |
| 4, two more sets | 300 | 297 |
| 5, one new set and one used before | 300 | 299 |
| 6, new folders, on version 1.2 | 300 | **300** |
| 7, the same folders, on version 1.3 with new checks | 300 | **300** |

One folder means 16 file checks, and all 16 have to be right. When the tool only had to say what kind of file it is, "Not sure" was allowed. After every round, each miss was fixed at the cause. In round 6 the folders were new, and the column names came from sets used in earlier rounds. For round 7 the separate code got new checks: passed close dates, columns that were not checked, deals that share a name, project money against the bank, shares without former clients, results that are still not final, and a second month in which each deal was repaired, lost, removed or left alone. Six mistakes were planted in the tool first, and these checks caught all six. Other new sentences are covered by single tests only.

## What was wrong in 1.2
Two full readings before 1.3 found 84 and then 95 points to correct, in the results, the guides and the tests. The tests for the code are in [test_points.py](https://github.com/world-consulting-group/vwcg-os/blob/main/tests/test_points.py), and most of them fail on 1.2. The [list of changes](https://github.com/world-consulting-group/vwcg-os/blob/main/CHANGELOG.md) sums them up.

## First-time readers
Before the release, readers who had not seen the work followed the public steps from the download on, each with the sample and with the files of a different messy company. They were AI models, not business owners. Nine of them, one after the other, found 12, 11, 7, 3, 1, 1, 2, 1 and 2 sentences or numbers that the rows contradict. Each was corrected before the next reader started, and the last reader checked the corrections twice, because the first try left two sentences that were not right in every case.

## The conversations
An AI assistant also had to answer owners in plain words. The first two sets ran on the builds just before 1.2, the third on 1.2 itself. None was repeated for 1.3, so nothing here says how an assistant does with the new version.

- **50 conversations with Claude.** In 42 of them, the main answer matched our key, and one of those had a wrong count further down. In three, Claude gave our figure as one of two possible readings and asked the owner to choose. In four of the five about procedures, Claude placed vague titles in another area, so its coverage figure differed. One was wrong: it reported seven open roles where the file had two.
- **100 conversations with a small, low-cost GPT model.** Of these, 82 gave the right figures. Another 7 placed procedures differently than our key. The last 11 were wrong or incomplete, mostly because of a column or a sales stage that it read wrongly. Use a stronger model when you can. Later, the 332 tool commands from one of these rounds were run again on version 1.2. 324 gave the same output. In the other 8, only the notes about unread columns had changed.
- **100 more conversations with GPT-5.4 mini, an older low-cost model, on version 1.2.** The model gave the right answer in 36 of them. In 37 it gave a wrong figure or list, and in 27 it gave no answer or an incomplete one. Do not use a model of this size for this work.

## What this does not prove
- Invented files are not your files. Your export can hold something nobody thought of.
- The tests show that the arithmetic is right on these files once its questions are answered. They repeat the published rules, so they cannot show that a rule is right, or that our starting limits fit your company. See [Tuning the Limits](Tuning-the-Limits.md).
- An AI can still misread a column. Every result lists the columns it used, so look at that line before you act.

## Check it yourself
The 300 folders, the separate code behind them and the transcripts of the conversations are not published. They are our own internal test. What you can run yourself are the unit tests and ten difficult cases with their files, in [the tests folder](https://github.com/world-consulting-group/vwcg-os/tree/main/tests).

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
