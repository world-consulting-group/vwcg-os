# Privacy questions

**Where does my file go?** The scripts send nothing anywhere. They use no network. The AI assistant you use does process what it reads, under its own terms. Check those terms and your plan before you load client data.

**What is saved?** Results go into a folder named `vwcg-os-data`, in the folder where the command runs. It holds client and staff names, amounts, notes about disputes, and every earlier run. Treat it like the files themselves. The company page is stored there too and shows names and amounts, so look at it before you share it. Delete the folder and it is gone, together with everything that later months are compared with. In an online assistant, the chat and its files follow the rules of that service.

**Can I use it with no AI at all?** Yes. With Python on your computer, the scripts run alone and your file never leaves the computer. See [Install and First Run](Install-and-First-Run.md).

**What should I leave out?** Health records, card numbers, passwords, government ID numbers and bank details. No module needs them. If a file has such a column anyway, the tool tries to recognise it by its heading and by the look of its values, and then keeps those values out of errors and column lists. It can miss one, so remove such columns before you load the file.

**Can I hide client names?** Yes. Replace them with codes. Use the same code in every file and every month, or the comparison and the links between files stop working.

**Does it judge my employees?** No. It does not score, rank or predict anything about a named person. Survey groups under five answers are hidden in every table. An owner beside a deal shows who can answer, not whose fault it is.

**What if somebody hides an instruction in a file?** Text in a file is treated as information. When a cell looks like an order to an AI, or like a formula that opens a link, the result names the row, takes the text out and does not repeat it. That check looks for known patterns and can miss one. If the result still holds text that reads like an order, do not follow it.

**Can my IT person check this?** Yes. It is a handful of plain Python files with no other packages: [the code](https://github.com/world-consulting-group/vwcg-os/tree/main/vwcg-os).

**Is it legal or security advice?** No. Read the [disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md). For your duties under privacy law, ask counsel.

---
[All guides](README.md) · General business information, provided as is. Not professional advice. AI makes mistakes, so check before you act. [Full disclaimer](https://github.com/world-consulting-group/vwcg-os/blob/main/DISCLAIMER.md) · [World Consulting Group](https://worldconsultinggroup.com)
