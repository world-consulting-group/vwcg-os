# Changes

## 1.4, January 1, 2027
**The tool now judges late deals.** Until now it named an open deal whose close date had passed and left the rest to you. Now each late or undated deal gets one answer: ask the buyer for a closing date, take it out of the forecast until the buyer names one, or no judgment.
- For deals without a closing date, your own won deals come first, from 10 of the same size on, except for quotes. Public figures come second, each with its source. Where neither fits, the tool says so.
- `--sells software`, `services`, `quotes` or `government` tells it what the company sells. `--trade` names the trade for government work.
- A deal that is more than 90 days late with the same closing date leaves the forecast only 14 days after the tool first named it, so there is time to ask. Quotes and government deals have rules of their own.
- Government deals are judged by our own count of public records, for 19 trades in four sizes, 69 groups in all, from $10,000 to $10 million. Outside of these there is no judgment from the record. Past the middle of comparable wins, or past its closing date, the tool asks for a closing date. A deal leaves the forecast only when two signs are both there: it is past nine in ten wins of its size, and past the late day of its trade.
- The software limits for deals without a closing date and the government record work only for files in US dollars. All other limits are the same in every currency. For government deals past their closing date in other currencies, the tool asks and never takes them out.
- When the amounts carry no currency sign, the file does not already name a currency in the column header, and a limit in dollars used them, the result says that they were read as US dollars and asks for the sign. Module 8 says the same about project budgets.
- Every limit from published figures is marked as a rough estimate. For government deals the result says what our count covers and what it does not. [Where the deal limits come from](docs/Where-the-Deal-Limits-Come-From.md) shows what was published and what we chose.

The pipeline, the hygiene score and the velocity are worked out as in 1.3. Apart from that line in Module 8, the other twelve modules did not change.

## 1.3, December 30, 2026
Two full readings of the tool found 84 and then 95 points where a result, a guide or a test was wrong or said more than it could prove. This version corrects them. Most of those in the code were in 1.2 as well.

**What you will notice**
- **NOT FINAL stands on top** when a column was not read, a stage or a procedure could not be placed, or dates could be read two ways. The mark follows the result into the agenda, the monthly review and the company page.
- **The pipeline says what passes and what was not checked.** In the example, $40,000 passes the published rules and $30,000 passes every check. Deals that share a name are listed with the amount at stake. Nothing is taken off.
- **Out of date is said.** When a finding or a score changes, the tool names the results that used it. Results saved by older versions cannot be checked this way, and that is said too.
- **Released money is held against the bank,** with the monthly loss, and unknown spend stays unknown. A tier 4 project is held when the published 12 months of cash are not there.
- **Fixed means fixed.** A client that left, a project that was stopped or a cell that is empty now no longer counts as progress.
- **A missing column is not called missing while it stands in the file.** The result names the columns that it did not use.
- **The example has its own folder** and can no longer mix with your company.

**Figures that can differ from 1.2**
- Shares of revenue leave former clients out. The old figure stands beside them. A client with several rows is judged as one.
- Tools and data that are retired are no longer counted as live. Unknown words are counted as live, and the result says so.
- "Scorecard" is no longer read as card data, and "Google Ads" no longer as "Google Sheets".
- A role that is open longer than usual gets no invented fill date.
- Names in other alphabets are read. Two people with a procedure of the same title count as two.
- A system stays untrusted until it is checked again.
- An AI tool that is connected and runs on a personal or free account has to wait until it moves to a company account.
- When the file has no column for the close date or the next step, the hygiene score says that it is not the full score.
- A row on the scorecard that is named after a person is left out.
- An AI use that does not run yet waits, where 1.2 told you to pause it.
- A stage such as "Contract Finalized" is asked about, because it may mean won.
- AI stays locked while one of the five readiness scores above 1 has no evidence. Outside evidence counts only with its date, and limits loosen only when the person who scored again is named and is somebody else.
- A column name that is not in the file is refused, and so is a file whose first row is a record.
- An income of 0 is accepted.
- "Won't buy" is lost, and "Proposal accepted" or "Quote expired" is asked about. "Not yet paid" is unpaid, and "Credit hold" is no credit.
- One-time gains and unusual income are taken out of earnings. Costs written with a minus are added back.
- "Not written" is not written, "Not active" is not active, and "Contract extended" is a present client.
- Finished projects get no more money, and projects on hold are held.
- Amounts in thousands are refused. Currencies are read from headings too.
- "Nov 24" on a weekly scorecard is a day, not a year. Columns such as YTD or Variance are not readings.
- Outcome scores from 1 to 5 or 1 to 10 are read on their own scale.
- An AI tool with no answer about restricted data is unknown, and under supervised rules a tool that nobody reviews has to wait.
- Two scoring rounds on one day count as one, so the published margin holds.

**Safety and privacy**
- Errors and `look` show sample values, and hold back columns and values that look private.
- The hold on AI limits survives a scoring round without module 1. Scores older than a quarter are named.
- Exceptions for AI limits, pauses, privacy and restricted data are refused in more wordings.
- The table that added up broken deals per sales person is gone.
- The scorecard refuses a list of people. A file whose first row holds private values in the place of headings is refused, and nothing from it is shown.
- The list of customers that are missing from one system no longer holds email addresses.
- Text that gives orders to an AI is taken out of the result.
- Several files of one kind are refused, because reading only the first looked like the whole.

**Smaller**
- `run FILE`, `M05 FILE`, `--open`, `--ignore`, `--example`, `--version` and `work drop`. A carried action needs a new date and stays on the agenda. A finished next move can be taken off it.
- Every table that is cut has its full list in the lists folder. Example results that an older version left among yours are moved out, and you are told.
- Large numbers are written out. A suggested owner is called a suggestion. Every result names the version and the day it counts to.
- A workbook is refused when a number that is needed is a formula without a saved result. Dates that could be read two ways are read month first and marked NOT FINAL.

Results saved by earlier versions still work.

## 1.2, December 29, 2026
Tested on 100 invented small companies, with export files as messy as real ones. Most of this version is what those tests found.
- **Files are read as they come.** Reports from QuickBooks and Xero with customer groups, notes at the bottom, repeated headings, title rows, hidden sheets, and several hundred more column names.
- **You see what was read.** Every result lists the columns it used, the ones it did not use and the fields still open. `--map` works for two files at once.
- **Your stage names count.** `--won`, `--lost`, `--early` and `--proposal` take the names your company uses. A stage nobody could place is reported, not guessed.
- **Procedures are placed by meaning.** Your assistant assigns each title to one of the 14 areas, and the result shows the full table.
- **A clear no instead of a wrong number.** Password files, old .xls files, web pages saved as Excel, formulas with no saved result, 1904 dates and times that cannot be days are refused with the way to fix them.
- **Warnings come first.** Columns that were left unread, stages that nobody could place and exports that are over a month old are named above the numbers.
- Open roles past the usual time to fill are named, not forecast.
- `look` says "maybe" or "Not sure" when the file could be more than one thing.
- Corrected: scorecard rows where late or on-time in the name decided the wrong direction.

Results saved by 1.0 and 1.1 still work.

## 1.1, December 29, 2026
- **What was fixed since last time.** `since` compares each check with an earlier run: still open, cleared, new, and no longer in the file. A record that is missing is never counted as fixed. The Monday agenda now starts with what was promised and is still open.
- **Money owed to you.** Reads unpaid invoices or an aging report. Late payers are no longer offered as clients to sell more to, and the cash runway shows itself with and without the late money.
- A shorter way in, and a real sample of the output, in the README.

Results saved by version 1.0 still work. Their numbers can be compared. Single findings can be followed from the first run with 1.1.

## 1.0, December 29, 2026
- First public release.
