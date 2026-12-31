# When a file is refused

A clear no is better than a wrong number. The first table lists files that are refused. The second lists files that are read, with NOT FINAL on top until you answer.

## Refused

| Message | What to do |
| --- | --- |
| Could not find a column for ... | Tell the assistant what your columns mean. It then maps them. Without an assistant, add `--map amount="Your heading"` to the command. |
| Mixes currencies | Export one currency at a time. A total across currencies would be wrong. |
| Mixes day-first and month-first dates | Fix the export. Nobody can know which way 03/04 was meant. |
| An old Excel file or protected with a password | Open it, save it as .xlsx or CSV without a password. |
| Not a real Excel file, or a web page under another name | Open it in Excel and save it as .xlsx. |
| Files of the same kind given together | Put the rows into one file. Reading only one of them would look like the whole. |
| Cells hold a formula without a saved result | Open the file in Excel, save it, and load it again. |
| Counts its dates from 1904 | Save the sheet as CSV. |
| Amounts in thousands or millions | This is about a whole column that is written in thousands, such as 50 for 50,000. Write the amounts in full. Every limit would be wrong otherwise. |
| No column is called ... | A column name that was given with `--map` was mistyped, so nothing was read. Correct it. A wrong name after `--ignore` does not stop the run, and the result says that there was nothing to ignore. |
| The first row looks like a record | It holds dates, numbers or private values where the names of the columns should be. Put one row with column names on top. |
| The column seems to hold people | The scorecard takes numbers, never people. |
| Too large to be days | Export the date on which the stage began. |

## Read, and NOT FINAL until you answer

| Message | What to do |
| --- | --- |
| Dates could be read two ways | They were read month first. Say which comes first, day or month. |
| Columns left unread | Say what they mean, or that they fit nothing. This is asked while a figure is missing that can change the result, such as a date, a next step, usage or money spent. The columns that were not read are listed then, except for the ones that hold record numbers, comments or the like, because the tool cannot know which one it is. Once you have named columns yourself, it only asks about a column whose values fit what is missing. The rest stands under "What this could not tell". A missing owner or lost reason is named under "What this could not tell", together with the columns that were not used, and does not hold the result up. |
| Stages that nobody could place | Say which mean won, lost, early, proposal, or open with no limit. |
| Amounts such as 1.234 were read as thousands | Say whether the dot marks thousands or decimals. |
| All NPS values are between 0 and 10 | Say whether they are single survey answers or NPS scores from -100 to 100. |
| The headings do not say which reading is the newest | Say whether it stands on the left or on the right. |
| More than one column fits | Say which one is right. |

Still stuck? Open an [issue](https://github.com/world-consulting-group/vwcg-os/issues) with the type of file and your column headings. **Do not paste the full message.** It can hold values from your file. Never post client names or amounts.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
