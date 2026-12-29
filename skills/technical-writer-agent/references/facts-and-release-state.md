# Facts, release state and wording

## Release state from the registry, the same day

- Before writing "live", "not yet released", a version number or an install command, query the package registry
  itself. Notes and memories go stale within days.
- State "no dependencies" per language and per version, never as a blanket line.

## Changing a fact everywhere

- When a fact changes (a price, a limit, a count, a name), search source, content and data for every form of it
  (`git grep` for the number, the word and its variants) and fix every hit in one pass.
- Re-dating a figure re-asserts every claim around it. Refresh a dated asset as one complete pass, tables included,
  never a token swap.

## One library per document type

- Every document type sits in exactly one library. A build check stops when a document's type is in no library or
  in two.
- Tags come from one file. A tag not in that file fails the check.

## Tool-neutral wording

- Lead with the general fit ("JavaScript servers", "any MCP client"), then name tools only as "setup shown for X and
  Y". A list of two frameworks reads as "only these".
- Never claim support for an untested runtime. Keep the list of tested runtimes (key `tested_runtimes`) and write
  to it.
