# Reading a result

Every result has the same parts, in the same order. Some of them, such as "Check this first", appear only when there is something to say.

1. **The headline.** One sentence with the number that matters.
2. **Check this first.** It appears only when something about the file could change the answer. Read it before the numbers. When the open point can change them, the result starts with NOT FINAL. Settle it and run the file again.
3. **The rows.** The names behind the number, with the row in your file, so that you can check any of them.
4. **Next move.** One action with an owner and a date.
5. **What this changes elsewhere.** See [How One Finding Travels](How-One-Finding-Travels.md). If this result changes something that another module used, it says which one to run again. That works for results made with 1.3 or later.
6. **What this could not tell.** The limits, in plain words.
7. **Rules used.** "Published" means that the rule is on the module page. "Starting value" means that it is our first setting, not a proven fact. See [Tuning the Limits](Tuning-the-Limits.md).
8. **Columns read.** Which of your columns were used and which were not. If a column that matters is under "Columns not used", say what it means and ask for the run again.
9. **Version and day.** Which version made it, and the day that all days late are counted to.

## What leaves the agenda
A next move is on the Monday agenda from the week before it is due. The later ones are named in one line below it. It stays there until a new file is loaded, or until somebody other than its owner confirms it: `action done M06 --checked NAME`. The finding itself stays open until a new file shows that it is gone.

## What was fixed
Run the same kind of file again next month. The result then starts with "Compared with the run of". It sorts last month's problems into fixed, still open with the days late, off the list without being fixed, no longer in the file, and cannot tell.

A deal that is missing from the new file is **not** counted as fixed. Neither is a deal that was lost, a client that left or a project that was stopped. A cell that is empty now cannot be judged. A number whose target was changed is not called fixed. Use the same meanings for columns and stages as last time, or nothing is called fixed. A result that is NOT FINAL is compared only with an earlier one that had the same open points. If the new file is a partial export or lacks a column, the comparison says so. It then judges only the records that it can see, and gives no verdict on the totals.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
