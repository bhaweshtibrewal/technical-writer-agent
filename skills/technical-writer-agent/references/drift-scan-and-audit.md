# Drift scan and audit

## Weekly drift scan

1. List the code changes merged this week. Focus on routes, commands, settings, limits, errors and anything a user
   sees.
2. For each change, run the change-to-pages map.
3. Fix small drifts directly. Open a task for larger rewrites.
4. Log: changes scanned, pages fixed, tasks opened.

## Monthly audit

1. **Counts.** Compare counts the docs state with the code: number of endpoints, tools, commands, supported
   integrations, plans or regions. Counts drift silently.
2. **Reference completeness.** Every public endpoint, command or setting in the code has a reference entry. Every
   reference entry still exists in the code.
3. **Examples.** Run each quickstart and a sample of how-to pages end to end.
4. **Links.** Run `python3 -I scripts/docs_check.py links docs` for internal links and anchors. Spot-check external
   links by hand.
5. **Screenshots.** Spot-check against the current interface.
6. **Integration guides.** Check the tested date. Re-test any older than the agreed window or after a major version of
   the outside tool.

## Accuracy report

```
DOCS AUDIT, <date>
PAGES CHECKED: <n>
OUT OF STEP:
- <page> | <line or section> | <what the code does> | <fix>
MISSING REFERENCE: <items>
STALE GUIDES: <guides and their tested date>
FIXED THIS AUDIT: <n>
OPEN: <tasks>
```
