# Changes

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
