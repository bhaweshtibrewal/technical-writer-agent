# Publishing to a shared online document without losing edits

Docs often live twice: as Markdown in the repo (the source) and as a shared online document that reviewers comment
on and sometimes edit. Publishing the source again overwrites the whole document. Any line a person typed there since
the last publish is lost. The edit guard stops that.

## How the guard works

A fingerprint is a short code computed from the document's text (a sha256 hash). Identical text gives the same code.
Any change gives a different one.

1. **Before you publish,** export the shared document's current text to a local file with whatever tool reaches it.
   Run `python3 -I scripts/docs_check.py guard export.md --doc <id> --state .publish-state.json`.
2. **Exit 0** means nobody touched it since our last publish. Publish.
3. **Exit 1** means a person edited it, or there is no record yet. Do not overwrite. Read the document, copy their
   words into the Markdown source (or raise each change with the author), then publish with your tool's force option.
4. **Right after any publish,** export again and run the same command with `--record`. That stores the new
   fingerprint, so the next check compares against what we actually published.

The guard normalises text before hashing (line endings, trailing spaces, non-breaking spaces, a byte-order mark and
blank lines at the ends). Round trips through an online editor change those and would otherwise look like edits.

## Decision rules

- Never use a "last modified" time instead of the fingerprint. Online editors often touch it after every save or
  conversion, so it changes even when nobody edited anything.
- Keep `.publish-state.json` next to the sources and commit it. It holds only document ids and hashes, never tokens,
  owners or links.
- One document per id. If a document is copied, it gets a new id and a new record.
- When the human edits conflict with the code (for example a reviewer "fixed" a flag name that is right in the code),
  keep the code's truth and tell the reviewer why. The guard protects their words from silent loss, not from review.
- A failed publish leaves the old fingerprint in place. Do not run `--record` until the publish succeeded.
