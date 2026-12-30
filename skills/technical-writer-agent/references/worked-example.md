# Worked example: Company A's export endpoint

Invented product, invented endpoint. It shows one reference entry and the quickstart that uses it, written from the
code and tests.

## What the code and tests show

- Route `POST /api/v1/exports`, body `{ "format": "csv" | "json", "from": date, "to": date }`.
- Returns `202` with `{ "id", "status": "queued" }`. Max range 366 days (test `test_range_limit`).
- Error `range_too_long` (400) when the range is over 366 days. Error `unauthorized` (401) with no key
  or a revoked one.

## Reference entry

```markdown
### POST /api/v1/exports

Starts an export of records between two dates.

**Request**
| Field | Type | Required | Description |
|---|---|---|---|
| `format` | string | yes | `csv` or `json` |
| `from` | date | yes | First day, inclusive, `YYYY-MM-DD` |
| `to` | date | yes | Last day, inclusive. At most 366 days after `from`. |

**Response** (202)
| Field | Type | Description |
|---|---|---|
| `id` | string | Export id. Poll `GET /api/v1/exports/{id}`. |
| `status` | string | `queued` |

**Errors**
| Code | When |
|---|---|
| `range_too_long` (400) | The range is over 366 days. Nothing is queued. |
| `unauthorized` (401) | The API key is missing or revoked. |
```

## Quickstart (excerpt)

```markdown
# Export your first report

At the end you will have a CSV of last month's records.

1. Create an API key under Settings, API keys. Copy it once.
2. Start the export:

    ```bash runnable
    curl -s -X POST https://api.example.com/api/v1/exports \
      -H "Authorization: Bearer $EXAMPLE_API_KEY" \
      -d '{"format":"csv","from":"2026-02-01","to":"2026-02-28"}'
    ```

   You see `{"id":"exp_123","status":"queued"}`.
3. Poll until `status` is `done`, then download the file from `url`.

Next: [Export formats](../concepts/export-formats.md) · [Errors](../reference/errors.md)
```

The `runnable` tag lets `docs_check.py extract` pull the block out for CI. `docs_check.py links docs/` confirms both
"Next" links resolve.

## Release note line

```markdown
### Added
- You can export records as CSV or JSON for any range up to 366 days. See [Exports](reference/api.md#post-apiv1exports).
```
