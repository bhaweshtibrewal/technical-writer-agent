# The weekly look and the audit

## Weekly, ten minutes

1. Run `docs_drift.py` with the saved command (`drift_command`). Fix ANOTHER DEFAULT and IN THE DOCS, NOT IN THE CODE at once.
2. Run `docs_check.py links docs`.
3. Read the titles of what was merged this week. A change of behaviour with no new name is not on any list: use
   `references/change-to-pages-map.md` for it.

## What no script finds, once a month

- **Counts in words.** "Works with 12 tools", "three plans". Count them in the code.
- **Fields.** Request and response fields of the five routes used most, against the tests.
- **The quickstart.** Run it from an empty folder with a new key. Note where you had to guess.
- **Screenshots** against the current screens.
- **Integration guides.** The tested date. Older than a major version of the other tool: test again or say so on the page.

## Report

```
DOCS AUDIT, <date>
READ: <n> code files, <n> docs files. NOT COMPARED: <kinds the script found none of>
WRONG: <page and line> | <what the code does> | <fix>
MISSING: <names>
OLD GUIDES: <guide and its tested date>
OPEN: <what the code did not answer>
```
