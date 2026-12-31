# Exports

Set `ACME_API_KEY` first. Set `ACME_WEBHOOK_URL` to be called when an export is ready.

### POST /api/v1/exports

Starts an export. The range is at most 366 days.

| Code | When |
|---|---|
| `range_too_long` (400) | The range is over 366 days |
| `export_running` (409) | Another export has not ended yet |

### GET /api/v1/exports/{id}

### DELETE /api/v1/exports/{id}

Cancels an export.

## Command line

| Flag | Default | What it does |
|---|---|---|
| `--format` | `csv` | `csv` or `json` |
| `--timeout` | 30 | Seconds to wait |
| `--dry-run` | off | Shows what would be exported |
