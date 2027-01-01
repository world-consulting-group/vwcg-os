# Where the deal limits come from
Module 6 judges open deals that are late, or that have no closing date. This page shows every published figure behind it, who published it, and which step is ours. The government days are our own count, explained further down. All sources were read on December 31, 2026.

**The short version.** For deals past their closing date, except quotes and government deals, fixed day limits apply whatever your own numbers say. For deals with no closing date, your own won deals come first, from ten of one size on, and then public figures. Quotes never use your own won deals. Where nothing fits, the tool says "no judgment". It only gives a ruling. It never closes a deal and does not change your file, so you can put any deal back.

**An educated guess, not a measurement of your company.** Private companies do not have to publish how long their deals take, so there is no central record. Published figures measure in different ways. We compared them for eight types of business, and [the full comparison](#the-eight-types-of-business-we-compared) stands below. In six, the highest figure was at least 30 percent above the lowest. The widest gap was for manufacturers, with 37.1 days in one source and 130 in another. Many of the sources count software firms. Your own numbers are better, and even they carry a margin of error. Take every limit here for what it is, a rough estimate.

## The rules
| Situation | Ask the buyer for a closing date | Out of the forecast until the buyer names one |
| --- | --- | --- |
| Past its closing date, except quotes and government deals | at once | more than 90 days late with the same date, and at least 14 days after the tool first named the deal |
| No closing date, 10 or more won deals of your own of that size. This replaces the rows below, except for quotes | past the day by which three in four were signed | past twice their average, or past the day on the left if that one is later |
| No closing date, software, under $10,000 a year | past 35 days | past 50 |
| Software, $10,000 to $50,000 | past 70 | past 100 |
| Software, $50,000 to $500,000 | past 150 | past 190 |
| Software, $500,000 and more | past 180 | never for its age |
| No closing date, professional services | past 120 | past 180 |
| Service and repair work sold by quote | once more than 7 days have passed and again past 30, or when the date has passed | never |
| US federal government requests | past the middle of comparable wins, or when the date has passed | only past nine in ten wins of its size **and** past the late day of its trade |
| Anything else without a closing date | no judgment | no judgment |

Days count from the day the deal was opened in your list, for government deals from the day the request was posted. A closing date that is still ahead counts as an answer, so such a deal gets no ruling.

For your own won deals, three steps are our choice: the number of 10, the day for three in four, and twice the average.

The 180 days for software hold for every deal of $500,000 and more. That includes deals above $1 million, where the source gives 284 days. One limit for the whole group is our choice.

"Of that size" means one of four groups: under $10,000, $10,000 to $50,000, $50,000 to $500,000, and $500,000 or more. An amount on an edge belongs to the higher group.

With `--sells government` there are six groups: under $10,000, $10,000 to $50,000, $50,000 to $250,000, $250,000 to $1 million, $1 million to $10 million, and $10 million or more. All six serve your own won deals. The government record covers only the four from $10,000 to $10 million, and a deal of exactly $10 million counts in the last of these.

**Your file stays as it is.** The tool reads your export and saves its results in a folder of its own. It writes to another file only when you name one with `--out`, so never name your export there. The tool opens no network connection. The AI assistant that runs it does read the data, under the terms of its own provider.

**Files in another currency.** Two kinds of limits work only for a file in US dollars: the software limits for deals without a closing date, and the government record. In any other currency this happens:
- **Past its closing date.** The same as in dollars, with one difference. A government deal is asked about and never taken out.
- **No closing date, 10 or more won deals of your own of that size.** Your own days are used, in any currency, except for quotes. The edges of the size groups stay the same numbers and are not converted.
- **No closing date, software or government, without those won deals.** No judgment.
- **No closing date, professional services or quotes.** The same days as in the table, because they do not depend on the amount.

The tool looks for a currency in the amounts and, if it finds none there, in the heading of the amount column. One sign counts for the whole column. A separate currency column is not read. An amount without a currency sign is read as dollars, if the file does not already name a currency in the column header. When a limit in dollars then met such an amount, the result says so and asks you to add the sign. A file whose amounts carry the signs of two currencies is refused.

Government deals also need their trade: run the tool with `--sells government --trade`, followed by the trade in words or its four-digit NAICS number.

## What was published, and what we chose
| Published figure | Source | What we made of it |
| --- | --- | --- |
| Of deals past their closing date, 18 percent were won at one week, 13 at one month, 8 at three months | [Ebsta and Pavilion, 2025](https://benchmarks.ebsta.com/2025-gtm-benchmarks), 655,000 opportunities, mostly technology firms | Asking at once, the 90 days and the 14 days are all our choice. The percentages describe past deals and are not the chance of yours |
| Software deals took 20, 45 and 90 days in the middle, by yearly value. The slowest quarter began at 35, 70 and 150 | [Revspire, 2026](https://www.revspire.io/research/b2b-saas-win-rate-sales-cycle-benchmark), about 40 software companies, October 2025 to September 2026 | That is a small sample. The three groups of the source are under $10,000, $10,000 to $50,000, and everything above $50,000. We use the last one only up to $500,000. We ask past the day on which the slowest quarter begins. We take out past about twice the average, and that average is our own rough estimate. We took the mean of the three points Revspire gives, the fastest quarter, the middle and the slowest quarter. That makes about 22, 47 and 95 days, and we rounded twice that up to the next ten. Both steps are our choice |
| Deals past twice the average age: 3 percent won | [Ebsta, 2023](https://www.ebsta.com/wp-content/uploads/2023/02/2023-B2B-Sales-Benchmark-Report.pdf), mostly technology firms | The idea of "twice the average". Nobody has measured the 3 percent at our exact days |
| Software deals above $500,000: 184 days in the middle up to $1 million, 284 above | [Visionary Marketing, 2026](https://visionary-marketing.co.uk/blog/abm-statistics-2026), 1,180 won deals of 38 companies. We took its figures for deals without account-based marketing | Ask past 180 days, never out for its age. Both are our choice. The 180 days sit just under the 184. They also hold above $1 million, where the source says 284, so there the tool asks long before the middle deal was won |
| Service firms needed 91 days in 2024 and 87 in 2025, from qualified lead to signature | [SPI Research](https://spiresearch.com), Professional Services Maturity Benchmark, 2026 report, a yearly survey | Ask past 120 days, which is our own choice, about a third above the published days. Out past 180, about twice the average, which is our choice too |
| Won quotes were accepted after 2 days in the middle. Lost quotes were marked lost after 29 | [Level](https://levelcfo.com/blog/quote-follow-up-7-day-rule/), 794 contractors | Reminders after 7 and 30 days, both our choice. The 7 follows the advice of Level, and the 30 follows its 29 days. The 29 days say when somebody marked a quote as lost, not when it was lost, so none is taken out |

**Where the clocks start.** The tool counts from the day the deal was opened in your list. Not every source does the same:
- **Past the closing date.** Both count from the closing date, so there is no gap.
- **Software under $500,000.** Revspire counts from the day the opportunity was created. This fits when the deal entered your list on the day the opportunity was created. One survey disagrees. [Norwest, 2023](https://www.norwest.com/blog/2023-b2b-sales-marketing-benchmark-report/) asked sales leaders and reports five months and more for software deals of $25,000 to $50,000. That is more than three times the 45 days of Revspire. We did not use it, because a survey asks for memory and Revspire counts records. Norwest does not state the number of answers.
- **Software above $500,000.** Visionary Marketing does not say on which day its count starts. Its stages begin with first awareness, which can come before the deal is opened. So our 180 days may come late for deals up to $1 million. Above that they can come early, because the source has 284 days there.
- **Professional services.** The published clock starts at the qualified lead, and the tool starts at the day the deal was opened. If you open deals later than that, our 120 and 180 days come late. If you open them earlier, they come early.
- **Quotes.** Level counts from the day the quote was sent. If you open the deal before you send the quote, our reminders come early.
- **Government requests.** Both count from the day the request was posted.
- **Your own won deals.** Both count from the opening day in your list.

## The eight types of business we compared
The sources do not all count from the same starting day, and some do not say which day it is. The last column divides the highest figure by the lowest.

| Type of business | Days in each source | Highest divided by lowest |
| --- | --- | --- |
| Manufacturing | Focus Digital 130, First Page Sage 127, Ebsta 96, Pipedrive 37.1 | 3.50 |
| Financial services | Ebsta 206, Focus Digital 98, First Page Sage 91 | 2.26 |
| Management consulting | Focus Digital 103, SPI Research 80.3, First Page Sage 52 | 1.98 |
| Healthcare | Ebsta 138, Focus Digital 125, First Page Sage 74 | 1.86 |
| IT services | Focus Digital 121, Ebsta 97, SPI Research 88.8, First Page Sage 69 | 1.75 |
| Software | Ebsta 97, Focus Digital 90, First Page Sage 69 | 1.41 |
| Marketing and advertising agencies | SPI Research 75, First Page Sage 60 | 1.25 |
| Construction | First Page Sage 150, Focus Digital 134 | 1.12 |

- **[Ebsta, 2021 report](https://www.ebsta.com/wp-content/uploads/2021/08/Ebsta-B2B-Sales-Benchmark-Report-2021.pdf).** Customer records. It gives one figure for software and IT together, so the same 97 stands in both rows.
- **[First Page Sage, 2026](https://firstpagesage.com/seo-blog/sales-pipeline-velocity-metrics/).** It mixes its own clients with the research of others. Its figure for software and technology stands in two rows. Consulting uses its figure for professional services, and construction the one for real estate and construction.
- **[Focus Digital, 2026](https://focus-digital.co/average-sales-cycle-length-by-industry/).** The page does not say how it counted. IT services uses its figure for technology.
- **[Pipedrive, press release of 2018](https://industrytoday.com/manufacturing-industry-knows-close-deal/).** Its data is from 2017, so it is old.
- **[SPI Research](https://spiresearch.com).** Averages of its survey years 2020, 2021, 2023, 2024 and 2025. For agencies we had only 2020, 2021 and 2023.

No limit rests on this table. It only shows how far the sources lie apart. Architecture and engineering is missing, because we found one source for it, SPI Research with 84.7 days, and nothing to compare it with.

## A split by trade, tested and left out
A split by trade for private deals was tested and left out. You can repeat the test with the table above and the 84.7 days for architecture and engineering. Together they hold 25 figures.
- **What was predicted.** The 20 figures of the six types with three or more sources. Each one was left out once.
- **With the split.** We predicted it by the middle of the other figures of its own type.
- **With one number for everybody.** We predicted it by the middle of all 24 other figures.
- **The miss.** This is the gap between prediction and figure, as a percentage of the figure. The middle of the 20 misses was 30 percent with the split and 24 percent without it.

The test is a little unfair to the split, which had only two or three figures to go by. For private construction we found no source that shows whom it counted, so there is no construction limit.

## Government deals
This part is our own count of public records of the US federal government. We counted 20 trades of construction and services, and the tool uses 19 of them. The wins are competed awards to small firms, from $10,000 to $10 million. The requests are followed whoever won them.
- **How long wins take.** 267,282 contract awards of fiscal 2021 to 2025 from [USAspending.gov](https://www.usaspending.gov) passed the filter below, in all trades together. Of these, 42,662 belong to our 20 trades, and we split them by trade and size. To test the split, we predicted the middle day of 2025 from the four years before it. That was possible in 65 groups, those with 100 or more wins before 2025 and 30 or more in it. With trade and size together, the average error was 9.5 percent, where groups with more wins in 2025 count more. With trade alone it was 21.2 percent. With one number for everybody it was 47.3 percent. The days in the tool use all five years, so this 9.5 percent does not measure them. The tool holds 19 of the 20 trades. Automotive repair is left out, because only 50 percent of its award notices could be linked to a request. Seven groups with fewer than 100 wins are left out as well.
- **When a request goes cold.** 42,459 requests from [SAM.gov](https://sam.gov), awarded or not, each followed for 545 days, which is about 18 months. An award after that day does not count. That length is our choice. We fixed it before we saw a result, and we stopped at requests from June 2024, so that the last ones could be followed just as long. The late day is the day from which fewer than 1 in 4 requests that are still open end in an award. That line of 1 in 4 is our choice, and so are the middle and the nine in ten.
- **Why both days are needed.** In 50 of 69 groups the late day comes after nine in ten wins. One sign alone would drop live deals.
- **Its limits.** It says nothing about your chance to win, about private buyers, or about awards without competition. Trade by trade, we compared 2022 and 2023 with early 2024. In 8 of 20 trades, the share of open requests that still ended in an award moved by more than 10 points at one of the days we checked. So read the 1 in 4 as a rough line and never as the chance of one deal. We use the dates as they stand in the public records. Only the nine in ten day is corrected for dates that are missing. Many small wins carry no request date.

**How the records were counted**
- **Wins.** From the contract files of USAspending.gov, October 2020 to September 2025, we kept an award only when all of this was true:
  - It is a purchase order or a definitive contract, and the record is the first one of that award and no later change. Each award counts once.
  - The contracting officer marked the winner as a small business.
  - It was competed. Records marked as not competed or not open to competition are out, and so are records without an entry.
  - It shows 1 to 100 offers, and a value with all options from $10,000 to $10 million.
  - It has a request date, and the award came 1 to 730 days after it. The clock runs from the one to the other.
- **The 20 trades.** A trade needed 300 or more such wins, 50 or more in each year, and no year more than 35 percent away from its five-year middle. The middle days of defense and civil buyers could differ by 25 percent at most. Trades that sell goods are out.
- **Nine in ten.** This is the latest of three figures: as counted, corrected for missing request dates, and with wins of more than 730 days.
- **Requests.** From SAM.gov we took the first notice of each request in these trades, posted from January 2022 to June 2024. Only solicitations and combined synopsis and solicitation notices count, and one request number counts once. We compared only the letters and digits of a number and left out numbers with fewer than eight. A request counts as awarded when any firm of any size won it within 545 days, by the same request number in the contract files or by an award notice.
- **Missing links.** Not every award can be linked to its request. Of the requests with a published award notice, we found 89 percent in the contract files. A second test, from the awards back to the requests, found 86 percent. So we raised the linked awards as if only 86 percent had been found, or the rate of the trade where that is lower.
- **The late day.** We worked it out four times: for all requests, without the ones that were cancelled and never awarded, for 2022 and 2023 alone, and for early 2024 alone. The latest of the four days is the one in the tool.
- **Two different counts.** In the file, `wins` counts awards to small firms and `requests` counts requests to everybody. Do not divide one by the other.

The sources are public, but our scripts are not. The steps above name the filters, but not every detail of the corrections. So nobody can repeat our exact count from this page alone, and nobody outside has checked it. Treat these days as provisional, and hold them against your own deals.

All days for the 19 trades are in [deal-days.json](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/data/deal-days.json).

## Change a limit
The limits stand in the first lines of [judge.py](https://github.com/world-consulting-group/vwcg-os/blob/main/vwcg-os/judge.py). The better way is to export your won deals with the day each was opened and won. From 10 of one size on, your own days take over.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
