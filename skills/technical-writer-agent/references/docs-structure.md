# Docs information architecture

Build the skeleton before the pages. A reader should find any page from the sidebar in two clicks.

## Sidebar order

1. **Get started:** overview (a one-line summary and the intended user), quickstart, install.
2. **Concepts:** one page per idea the reader must understand (for example projects, roles, limits).
3. **Guides:** one task per page, named as the task ("Export a report", not "Exports").
4. **Reference:** API, CLI, config and errors. Complete and generated from code where possible.
5. **Troubleshooting:** one symptom per heading, in the reader's words.
6. **Release notes:** newest first.

## Rules

- One page, one job. If a page answers two questions, split it.
- Page titles are what the reader searches for. Verbs for guides, nouns for concepts and reference.
- No page deeper than three levels in the sidebar.
- Every page ends with "Next" links to the one or two pages a reader needs after it.
- Concepts never hold steps. Guides link to concepts instead of explaining them again.
- A new feature adds a guide and reference entries, and a concept page only if it brings a new idea.

## Skeleton for a new docs site

```text
docs/
  index.md                 overview
  quickstart.md
  install.md
  concepts/<idea>.md
  guides/<task>.md
  reference/api.md
  reference/cli.md
  reference/errors.md
  troubleshooting.md
  release-notes.md
```
