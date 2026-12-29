# Docs house style

## Principles

- **Start with the reader's goal.** Explain the mechanism next. Finish with limits and edge cases.
- **Name things exactly.** Write the route as `PATCH /api/items/{id}`, the field as `status`, the flag as `--dry-run`.
  Use code formatting for anything the reader types or reads in output.
- **State behaviour, including edges.** "Uploads over 50 MB fail with the error `file_too_large` and nothing is
  stored." Not "large uploads may fail".
- **One task per how-to page.** Link out for related tasks.
- **Present tense, second person, active voice.** "You send a request. The server returns..."

- **House writing defaults.** One idea per sentence. Define every term the first time a page uses it. Write so a
  capable developer from outside the team can follow each step. No long dashes, no comma before the final "and" or
  "or" and no hype words. These are configurable defaults; a project with its own docs guide uses that instead.
  Copy Editor Agent keeps the canonical list.

## Formatting

- Tables for comparisons and reference fields.
- Diagrams for flows with more than three steps.
- A "Good to know" or "Limits" heading for constraints, not buried in prose.
- Numbered lists for steps. Bullets for unordered items.
- Admonitions (notes, warnings) used sparingly and only for things that cause data loss, cost or security risk.

## Code samples

- Runnable as written, or marked as a fragment.
- Placeholders in angle brackets: `<your-api-key>`. Explain each placeholder once.
- Show the expected output when it helps the reader confirm success.
- Never include real keys, tokens or personal data.

## Reference entry template

```
### <METHOD> <path>

<One sentence: what it does.>

**Request**
| Field | Type | Required | Description |
|---|---|---|---|

**Response**
| Field | Type | Description |
|---|---|---|

**Errors**
| Code | When |
|---|---|

**Example**
<request and response>
```

## Integration guide template

```
# Connect <tool>

What works: <list>
Tested: <date>, <tool version>, <what was done>

## Before you start
## Steps
## Check it works
## Limits
## Troubleshooting
```

## Examples and names

- Use neutral example names: "Example Co", "Team A", "the support agent".
- Never use a real customer's name without permission.
