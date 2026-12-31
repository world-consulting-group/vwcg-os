# Help to make it better

The most useful thing you can send is a result that is wrong, or a file that should have been read and was not. You need no code for that.

## Never send real data
Issues are public. Send column headings and a few invented rows, never client names, staff names, amounts or a whole export. An error message can hold values from your file, so do not paste it in full.

## Report something
- [A result is wrong](https://github.com/world-consulting-group/vwcg-os/issues/new?template=wrong-result.yml)
- [A file is not read](https://github.com/world-consulting-group/vwcg-os/issues/new?template=file-not-read.yml)
- [An idea, or a limit that does not fit your industry](https://github.com/world-consulting-group/vwcg-os/issues/new?template=idea.yml)
- A security or privacy problem goes to the [private form](SECURITY.md), not to an issue.

## Change the code
1. Open an issue first, so that nobody works on something that will not be taken.
2. Keep to Python 3.8 and the standard library. The tool installs nothing.
3. Add a test that fails before your change and passes after it.
4. Run all three test files. The last one needs `openpyxl` to make test files.

```
python3 tests/test_vwcg.py
python3 tests/test_points.py
python3 tests/test_tools.py
```

A limit that comes from a module page is marked "Published". It changes on [phdblog.com/wcgos](https://phdblog.com/wcgos/) first and here afterwards. A limit that is ours is marked "Starting value". To change one, bring a source that others can open.

What you send is licensed under the [Apache License 2.0](LICENSE), like the rest. World Consulting Group decides what goes in.
