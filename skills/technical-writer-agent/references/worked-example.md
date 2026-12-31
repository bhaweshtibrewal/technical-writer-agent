# Worked example: Company A's export API

Invented product. The files are in `examples/drift/` of the repo: two code files, one docs page and the same page after the
fix.

## 1. The run

```text
$ python3 -I ../../skills/technical-writer-agent/scripts/docs_drift.py --code src --docs docs
ANOTHER DEFAULT
  --timeout is 30 in the code (src/cli.py:7), the docs say 60 (docs/reference.md:24)
MAYBE ANOTHER LIMIT, READ THE LINE
  MAX_RANGE_DAYS is 366 days in the code (src/api.py:6), the docs say 90 days (docs/reference.md:7)
IN THE DOCS, NOT IN THE CODE
  route       POST /api/v1/exports/{id}/retry  (docs/reference.md:15)
  flag        --quiet  (docs/reference.md:25)
IN THE CODE, NOT IN THE DOCS
  route       DELETE /api/v1/exports/{id}  (src/api.py:25)
  flag        --dry-run  (src/cli.py:8)
  variable    ACME_WEBHOOK_URL  (src/api.py:8)
  error code  export_running  (src/api.py:16)
Read 2 code file(s) and 1 docs file(s): 3 route(s), 3 flag(s), 2 variable(s), 2 error code(s), 2 number(s)
8 difference(s)
```

## 2. What the writer did with it

| Line | Looked at | Decision |
|---|---|---|
| `--timeout` 60 or 30 | `src/cli.py` line 7 | The code is what ships: docs say 30 |
| 90 or 366 days | `MAX_RANGE_DAYS` and where it is compared | Docs say 366. "Is at most", because the code refuses only what is over it |
| `POST .../retry` | No route, no test, no old commit of it | It was a plan. Out of the docs |
| `--quiet` | Not in the parser | Out |
| `DELETE .../{id}` | The code answers with `cancelled` | New entry |
| `--dry-run`, `ACME_WEBHOOK_URL`, `export_running` | Read each in the code | One row each |

What an export does while it is cancelled is not in the code shown. It went on the list of open points, not on the page.

## 3. The run after the fix

```text
$ python3 -I ../../skills/technical-writer-agent/scripts/docs_drift.py --code src --docs docs-fixed
Read 2 code file(s) and 1 docs file(s): 3 route(s), 3 flag(s), 2 variable(s), 2 error code(s), 2 number(s)
0 difference(s)
```

## A reference entry in the house shape

```markdown
### POST /api/v1/exports

Starts an export of records between two dates.

**Request**
| Field | Type | Required | Description |
|---|---|---|---|
| `format` | string | yes | `csv` or `json` |
| `from` | date | yes | First day, inclusive, `YYYY-MM-DD` |
| `to` | date | yes | Last day, inclusive. At most 366 days after `from` |

**Response** (202)
| Field | Type | Description |
|---|---|---|
| `id` | string | Export id. Poll `GET /api/v1/exports/{id}` |
| `status` | string | `queued` |

**Errors**
| Code | When |
|---|---|
| `range_too_long` (400) | The range is over 366 days. Nothing is queued |
```

## A quickstart step with a runnable sample

```markdown
2. Start the export:

    ```bash runnable
    curl -s -X POST https://api.example.com/api/v1/exports \
      -H "Authorization: Bearer $EXAMPLE_API_KEY" \
      -d '{"format":"csv","from":"2026-02-01","to":"2026-02-28"}'
    ```

   You see `{"id":"exp_123","status":"queued"}`.
```

The `runnable` tag lets `docs_check.py extract` pull the block out for CI.

## Release note line

```markdown
### Fixed
- The docs named a retry route and a `--quiet` flag that never shipped. Both are gone. The default of `--timeout` is 30 seconds, not 60.
```
