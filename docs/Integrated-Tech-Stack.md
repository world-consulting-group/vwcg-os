# Integrated Tech Stack
Module 4. Give it the customer list from two systems.

> **In CRM and not in Accounting: 2 customers. In Accounting and not in CRM: 4. Likely copies: 2.**

## Columns it reads
| Column | Needed? | Also read under these names |
| --- | --- | --- |
| company or customer | **yes** | company, company name, customer, customer name, account name, client |
| email | optional | email, email address, e mail, primary email, contact email |
| last changed | optional | last modified, last updated, updated, modified date, last activity |

Records match when the email or the company name is the same. "Acme, Inc." and "ACME LLC" count as one name. Two shops with one email and different numbers in the name stay apart.

## Limits
- The two record counts may differ by 1 percent.
- A system with more than 1 percent likely copies counts as untrusted. Other modules then warn about numbers and AI tools that read from it. This is a starting value.
- "Likely" means that a person looks before anything is merged. Two companies can share a name.

## Your software list
The same module reads a list of the software you pay for. It shows the monthly total, tools with no owner and tools that do the same job.

## Rules in full
[phdblog.com: Integrated Tech Stack](https://phdblog.com/wcgos/integrated-tech-stack/)

---
**Found a mess?** The result names the first thing to fix, who owns it and by when. That part is free and yours to keep. If you want the full playbook put to work in your company, that is what [World Consulting Group](https://worldconsultinggroup.com) does.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
