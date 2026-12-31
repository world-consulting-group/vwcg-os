# Export guides

Do not tidy the file first. Only take out columns with private data that no module needs, as the [Privacy Questions](Privacy-Questions.md) say. Title lines, total rows, notes at the bottom and odd headings are expected. Menus change, so each guide links to the maker's own help page.

## HubSpot: deals
1. Go to **CRM > Deals** and open the **All deals** view.
2. Open the view settings (icon in the upper right). Under **Sharing**, select **Export**.
3. Choose CSV or XLSX and export. HubSpot sends you a link by email.

By default, HubSpot exports the columns that are in the view. Add these to the view first: amount, deal stage, create date, close date, next step, deal owner and **Date entered current stage**. Pick that date and not "Time in current stage", because a date stays right however old the export is. HubSpot offers the stage dates on its Professional and Enterprise plans.
[HubSpot: export records](https://knowledge.hubspot.com/import-and-export/export-records) · [HubSpot: stage properties](https://knowledge.hubspot.com/properties/stage-calculated-properties)

## Salesforce: opportunities
1. Open an opportunities report. Add the columns Stage, Amount, Created Date, Close Date, Next Step, Opportunity Owner and **Stage Duration**.
2. Click the arrow next to **Edit**, then **Export**.
3. Choose **Details Only** and **Comma Delimited .csv**.

Run the file on the day of the export, because Stage Duration is a number of days that stands still in the file. If you have a field with the date on which the stage began, export that one.

Include closed deals as well. Without them there is no win rate.
[Salesforce: export a report](https://trailhead.salesforce.com/content/learn/projects/create-reports-and-dashboards-for-sales-and-marketing-managers/manage-reported-data)

## Pipedrive: deals
1. Open the list view of your deals. Use a filter that also shows won and lost deals.
2. Click the gear icon and choose the columns: title, value, stage, status, deal created, expected close date, next activity date, last stage change, won time, owner and lost reason.
3. Click **...** and then **Export filter results**.

You can leave the headings as they are. "Deal - Title" is read as the title.
[Pipedrive: exporting data](https://support.pipedrive.com/en/article/exporting-data-from-pipedrive)

## QuickBooks Online: who owes you
1. Go to **Reports > Standard reports**.
2. Under **Who owes you**, open **Accounts receivable aging detail**. The summary and the open invoices report work too.
3. Select the export icon, then **Export to Excel**.

[QuickBooks: aging reports](https://quickbooks.intuit.com/learn-support/en-us/help-article/accounts-receivable-reports/run-accounts-receivable-aging-report/L4N7PC2hg_US_en_US) · [QuickBooks: export](https://quickbooks.intuit.com/learn-support/en-us/help-article/list-management/export-reports-lists-data-quickbooks-online/L1xleDrLp_US_en_US)

## Xero: who owes you
1. In the reports, open **Aged Receivables Summary**.
2. Choose the date, and age by due date when the report offers the choice.
3. Select **Export**, then **Excel**.

## Anything else
Any list with one row per record works, also a home-made sheet. Save it as CSV or .xlsx. Old .xls files and files with a password have to be saved again first.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
