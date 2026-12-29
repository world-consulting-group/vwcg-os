# How one finding travels

Most tools find a problem and leave it where it is. Here is one bad list, followed through the [sample company](https://github.com/world-consulting-group/vwcg-os/tree/main/vwcg-os/example/files). The company is invented. The output is real.

```mermaid
flowchart LR
  A["Two customer lists"] --> B["CRM fails the check: a third looks like copies"]
  B --> C["Scorecard: win rate cannot be trusted yet"]
  B --> D["AI tools: a model that reads the CRM has to wait"]
  E["Unpaid invoices"] --> F["Late payers are not offered for more sales"]
  E --> G["Cash runway shown with and without late money"]
  C --> H["Buyer questions: why does the CRM hold copies?"]
```

## Step 1. Two customer lists
> **In CRM and not in Accounting: 2 customers. In Accounting and not in CRM: 4. Likely copies: 2.**

Both lists have six records, so a simple count sees no problem. Matching them one by one finds it. The CRM is now marked as a source that cannot be trusted.

## Step 2. The scorecard
The scorecard was loaded after the lists. It adds a table that nobody asked for:

| Row | Metric | Source |
| --- | --- | --- |
| 2 | Proposals sent | CRM |
| 3 | Win rate | CRM |

The win rate is not wrong because of the sales team. It is unproven because of the list behind it.

## Step 3. The unpaid invoices
> **Clients owe you $58,000. $33,000 of it is past due, and $14,000 is more than 90 days late.**

## Step 4. The cash
Projects and cash come after the invoices, so the late money is already known:

| Case | Cash used a month | Lasts | Note |
| --- | --- | --- | --- |
| As now | $20,000 | 6.0 months | under the 12 months that tier 4 needs |
| If the $19,000 that is up to 90 days late comes in | $20,000 | 7.0 months | not in the bank yet |
| If every overdue invoice is paid, also the $14,000 over 90 days late | $20,000 | 7.7 months | do not plan on this one |
| Income down 10% | $28,000 | 4.3 months | under the 12 months that tier 4 needs |
| Income down 20% | $36,000 | 3.3 months | under the 12 months that tier 4 needs |

The first line is the one to plan on.

## See it yourself
Load the files in this order: customer lists, invoices, scorecard, clients, AI tools, projects. Then ask: **"Show me how the findings are connected."** From the command line, that is `chain`.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
