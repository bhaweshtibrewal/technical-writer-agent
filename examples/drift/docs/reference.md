# Exports

Set `ACME_API_KEY` first.

### POST /api/v1/exports

Starts an export. The range is at most 90 days.

| Code | When |
|---|---|
| `range_too_long` (400) | The range is over the limit |

### GET /api/v1/exports/{id}

### POST /api/v1/exports/{id}/retry

Starts a failed export again.

## Command line

| Flag | Default | What it does |
|---|---|---|
| `--format` | `csv` | `csv` or `json` |
| `--timeout` | 60 | Seconds to wait |
| `--quiet` | off | No output |
