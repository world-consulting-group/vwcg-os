# Money owed and client health
Module 5 has two parts. Load the invoices first, because late payers change the second part.

## Part 1. Money owed to you
> **Clients owe you $58,000. $33,000 of it is past due, and $14,000 is more than 90 days late.**

It reads a list of unpaid invoices, or an aging report from QuickBooks or Xero as it comes out.

| Column | Needed? | Also read under these names |
| --- | --- | --- |
| customer | **yes** | customer, client, customer name, client name, customer full name, contact |
| open balance | **yes** | open balance, balance due, amount due, outstanding, balance, unpaid |
| due date | **yes** | due date, payment due, due |
| invoice number | optional | invoice, invoice number, invoice no, invoice id, document number, num |
| status | optional | status, invoice status |
| account manager | optional | account manager, account owner, owner, sales rep, rep |
| notes or dispute | optional | notes, note, comment, memo, dispute |

- The client with the most money over 60 days late comes first. After that, the one with the most past due.
- Unused credits are shown apart, so that you ask for the right amount.
- An invoice in dispute is marked. Settle that before you call about money.
- A slow payer has more than 25 percent of its open balance over 60 days late. This is a starting value.
- An invoice file that was loaded more than 45 days ago is not used for client health. The result says so, and slow payers are still not offered for more sales.

## Part 2. Client health
> **$100,000 of revenue sits with clients in the red, and $400,000 with clients in amber.**

| Column | Needed? | Also read under these names |
| --- | --- | --- |
| client | **yes** | client, customer, account, client name, customer name, company |
| revenue | **yes** | revenue, annual revenue, trailing 12 month revenue, ttm revenue, revenue last 12 months, sales |
| usage or orders before | optional | usage before, usage prior, previous usage, usage last quarter, orders before, prior usage |
| usage or orders now | optional | usage now, current usage, usage, usage this quarter, orders now, orders |
| outcome: red, amber or green | optional | outcome, results, outcome score, goal progress |
| NPS | optional | nps |
| satisfaction | optional | satisfaction, csat, relationship |
| days late | optional | days late, days overdue, invoice days late, days past due, invoice age |
| status | optional | status, active, client status |
| account manager | optional | owner, account owner, account manager, csm |

Health is usage 30, outcome 30, relationship 20 and payment 20. Red is under 40, green is above 70. A client needs at least two of the four parts to get a score. A client at 15 percent of revenue or more is flagged as a concentration. Former clients are left out of these shares, and the figure that counts them stands beside it. A client with several rows is judged as one. Revenue and usage are added up, and the worst of the other signs counts. A client that pays more than 30 days late is not offered for more sales.

## Rules in full
[phdblog.com: Client Success Loop](https://phdblog.com/wcgos/client-success-loop/)

---
**Found a mess?** The result names the first thing to fix, who owns it and by when. That part is free and yours to keep. If you want the full playbook put to work in your company, that is what [World Consulting Group](https://worldconsultinggroup.com) does.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
