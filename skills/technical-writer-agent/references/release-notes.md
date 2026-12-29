# Release notes and changelog

Every release gets user-facing notes. Write them from the merged changes and their tests, never from the plan.

## Groups (in this order)

- **Added:** new things a user can do.
- **Changed:** existing behaviour that works differently now.
- **Fixed:** bugs a user could have hit, in their words.
- **Removed:** things that no longer work, with what to use instead.
- **Deprecated:** still works, removal date given.
- **Security:** fixes users should know about (with the security owner's wording).

Leave out internal refactors, test changes and dependency bumps that change nothing a user sees.

## Entry template

```markdown
## <version> (<yyyy-mm-dd>)

### Added
- <What the user can now do>. See [<page>](<link>).

### Changed
- <Old behaviour> now <new behaviour>. <Why it matters to the user, one line.>

### Fixed
- <Symptom in the user's words> no longer happens.

### Removed
- <Item> is removed. Use <replacement> instead. See the migration steps below.

### Migration steps (breaking changes only)
1. <Exact step, with the old and new name>
2. <How to check it worked>
```

## Rules

- One line per change. Start with what the user notices.
- Name things exactly as the code does (routes, flags, fields).
- Every breaking change has migration steps and appears under Changed or Removed, never hidden in Fixed.
- Link each entry to the docs page that now describes it. Update that page in the same release.
- Keep `CHANGELOG.md` newest first. The release page and the changelog say the same thing.
