# How one finding travels

Here is one bad list, followed through the [sample company](https://github.com/world-consulting-group/vwcg-os/tree/main/vwcg-os/example/files). The company is invented. The output is real, from version 1.3, shortened.

```mermaid
flowchart LR
  A["Two customer lists"] --> B["CRM fails the check: a third looks like copies"]
  B --> C["Scorecard: win rate cannot be trusted yet"]
  B --> D["AI tools: a model that reads the CRM may not go ahead"]
  E["Unpaid invoices"] --> F["Clients who pay very late are not offered for more sales"]
  E --> G["Cash runway shown with and without late money"]
  B --> H["Buyer questions: why does the CRM hold copies?"]
```

## Before the first file: the readiness scores
What AI may do depends on the scores of module 1. They were loaded first, from the example. Without them, a connected AI tool waits for a score, or is paused after incidents, and the link from the CRM to the AI tools stays invisible. The scores also make the limit for early deals stricter, so the pipeline figure differs from the one on the front page.

## Step 1. Two customer lists
> **In CRM and not in Accounting: 2 customers. In Accounting and not in CRM: 4. Likely copies: 2.**

The two files were named CRM and Accounting when they were loaded (`--names CRM,Accounting`). Both lists have six records, so a simple count sees no problem. Matching them one by one finds it. The CRM is now marked as a source that cannot be trusted.

## Step 2. The scorecard
The scorecard was loaded after the lists. It adds a table that nobody asked for:

| Row | Metric | Source |
| --- | --- | --- |
| 2 | Proposals sent | CRM |
| 3 | Win rate | CRM |

The win rate is not wrong because of the sales team. It is unproven because of the list behind it.

## Step 3. The unpaid invoices
> **Clients owe you $58,000. $33,000 of it is past due, and $14,000 is more than 90 days late.**

The client check uses these invoices too. A client with more than a quarter of its balance over 60 days late is not offered for more sales. In the sample, no such client had the signs of one to sell more to, so the list stays the same.

## Step 4. The AI tools
| Use | Ruling | Because |
| --- | --- | --- |
| Churn model | PAUSE | it reads from CRM, which failed the Module 4 data check; 2 incidents |

Three things hold it back: the bad list, two incidents and red data hygiene, which the full result names too. The list or the hygiene alone would make it wait. The incidents pause it. The published rule for incidents is a return to a supervised pilot, and the pause until a person has looked is our own stricter rule.

## Step 5. The cash
Projects come after the invoices, so the late money is already known. Three figures were typed in: $120,000 in the bank, $80,000 income a month and $100,000 costs a month.

> **Release 2, hold 2, freeze 1 of 6 projects. [...] The bank does not cover it: the projects marked release still need $179,000 and there is $120,000 in cash.**

RELEASE means that the gate is met. It does not mean that the money is there.

| Case | Cash used a month | Lasts | Note |
| --- | --- | --- | --- |
| As now | $20,000 | 6.0 months | under the 12 months that tier 4 needs |
| If the $19,000 that is up to 90 days late comes in | $20,000 | 7.0 months | not in the bank yet |
| If every overdue invoice is paid, also the $14,000 over 90 days late | $20,000 | 7.7 months | do not plan on this one |
| Income down 10% | $28,000 | 4.3 months | under the 12 months that tier 4 needs |
| Income down 20% | $36,000 | 3.3 months | under the 12 months that tier 4 needs |

The first line is the one to plan on. It does not take off the money still to be spent on projects.

## See it yourself
Load them in this order: readiness scores, customer lists, invoices, scorecard, clients, AI tools, projects with the three cash figures. Then ask: **"Show me how the findings are connected."**

From the command line, in the folder that holds `vwcg-os`:

```
python3 vwcg-os/vwcg.py score vwcg-os/example/answers.json
python3 vwcg-os/vwcg.py run M04 vwcg-os/example/files/customers-crm.csv vwcg-os/example/files/customers-accounting.csv --names CRM,Accounting
python3 vwcg-os/vwcg.py run OWED vwcg-os/example/files/unpaid-invoices.csv
python3 vwcg-os/vwcg.py run M03 vwcg-os/example/files/scorecard.csv
python3 vwcg-os/vwcg.py run M05 vwcg-os/example/files/clients.csv
python3 vwcg-os/vwcg.py run M07 vwcg-os/example/files/ai-uses.csv
python3 vwcg-os/vwcg.py run M08 vwcg-os/example/files/projects.csv --cash 120000 --income 80000 --costs 100000
python3 vwcg-os/vwcg.py chain --example
```

The sample keeps its results in a folder of its own, `vwcg-os-data-example`, so they never mix with yours.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
