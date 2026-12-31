# Security

Fixes go into the newest version, so check that you run that one first. `python3 vwcg-os/vwcg.py --version` prints yours, and the [list of changes](CHANGELOG.md) names the newest.

## Report a problem in private
Use [Report a vulnerability](https://github.com/world-consulting-group/vwcg-os/security/advisories/new). Only the maintainers can read it. No GitHub account? [Write to World Consulting Group](https://www.worldconsultinggroup.com/contact-us/).

Please report in private when:
- a result, an error or a list shows a private value that should have been held back,
- text inside a file makes the AI assistant do something that nobody asked for,
- a script reads a file that you did not name, or writes where you did not ask it to,
- a script opens a network connection. None of them should.

Say which version you use, which command or question you gave, and which columns the file has. Use invented rows. Never send real client names, amounts or a real export.

## What it does by design
The scripts send nothing. They save results, with names and amounts from your files, in `vwcg-os-data`. The AI service that you run them with does process what it reads, under its own terms. See the [privacy questions](docs/Privacy-Questions.md).

This page is no promise of a repair or a date. The [disclaimer](DISCLAIMER.md) applies.
