# Changelog

All notable changes to Technical Writer are listed here. Versions follow semantic versioning.

## v0.5.5

- `docs_check.py links` reads headings with code or underscores the way GitHub does: "The `API_KEY` variable" is `#the-api_key-variable`. Before, the right link was called missing and a wrong one passed.
- It also knows headings underlined with === or --- and ids set as `{#my-id}`.
- `docs_check.py extract` leaves out a runnable block that is only an example inside another block. A block in a list loses the indent of the list, so Python code in it runs.
- `docs_drift.py` reads routes in tables with wide columns. Before, a route that is gone from the code was passed over there.
- A default such as `60 * 1000` is 60,000. Before, it was read as 60. A default it cannot read in full is left out. "default: 30" inside a help text no longer wins over the real one.
- `/users/123` in an example call is the route `/users/{id}`. Before, it gave two false differences.
- A docs page with a name such as `test_mode.md` is read. Before, it was skipped without a word.
- When no command name is known, it says that the flags in code blocks were not compared and asks for `--cli`.

## v0.5.4

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.3

- The page has a new title: "Technical Writer: docs that say what the code really does". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.2

Found by an independent review.

- Fixed: `docs_check.py extract` wrote over files in `--out` that it had not made, and blocks that are gone from the docs stayed there and were still run. **It stops now when the folder is not empty. In CI use a fresh folder.**
- Fixed: a very long line or a very long run of empty lines could keep `docs_check.py` or `docs_drift.py` busy for minutes.
- Fixed: a constant with thousands of digits ended `docs_drift.py` with an error and exit code 1, which means "differences".
- Fixed: names that start like a keyword, such as `interval_days`, were cut to `erval_days` and not compared. **Docs that were clean can show a difference now.**
- Fixed: control codes and invisible characters from docs or code went to your screen.

## v0.5.1

- Fixed: `docs_drift.py` said nothing when the code has `RATE_LIMIT_PER_MINUTE = 60` and the docs say "100 requests per minute". Names with "per minute", "per hour" and the like are compared now, also when the docs write "100 req/min" or "a minute" and when the number is the default of an environment variable. **Docs that were clean can show a difference now.**

## v0.5.0

- New: `docs_drift.py` compares the code with the docs, both ways: routes, command flags, environment variables and error codes.
  Defaults that differ are listed too. Each line has its file and line number. Tests included.
- New example: `examples/drift/`, an invented export API before and after.
- `SKILL.md` is shorter, starts with the drift list and is written for one founder.
- The monthly audit is down to what no script finds.

## v0.4.1

Fixes to `docs_check.py`. Some of these gave a false "all good", so run `links` again on docs you passed before.

- Fixed: `links` on a path that does not exist said "0 file(s), 0 problem(s)" and passed. A missing path or a folder without Markdown is now exit 2.
- Fixed: `extract` passed when no block was tagged runnable, so a build could test nothing. That is now exit 2. The tag is read in any case and after a comma.
- Fixed: broken reference links, `src` and `href` in HTML tags, links in angle brackets, links with a title in single quotes and links around an image were not seen.
- Fixed: a code block with a longer fence could hide every link after it.
- Fixed: `guard` recorded the fingerprint of an empty export. That is now refused.
- Fixed: `.markdown` files in a folder were skipped. Other doc formats such as `.mdx` are named as not checked.
- Fixed: a second heading with the same text and ids set in HTML were reported as missing anchors.

## v0.4.0

- The worked example is corrected: what it says now follows from its own numbers and sources.
- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `technical-writer-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
