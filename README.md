# Airtable ↔ Trello Sync

A two-way synchronisation service that keeps an Airtable table and a Trello board in step — Airtable records become Trello cards, and card movements flow back as Airtable status updates.

## How it works

| Direction | Function | Behaviour |
|---|---|---|
| Airtable → Trello | `run_forward_sync` | New/updated records are pushed as cards into the configured Trello list |
| Trello → Airtable | `run_reverse_sync` | Cards moved between lists update the matching record's status |

List-to-status mapping is driven by `TRELLO_TO_AIRTABLE_STATUS_MAP`, so the workflow can be reconfigured without code changes.

## Setup

```bash
pip install -r requirements.txt
```

Create a `.env` in the project root:

```
# Airtable Config
AIRTABLE_PAT=
AIRTABLE_BASE_ID=
AIRTABLE_TABLE_NAME=

# Trello Config
TRELLO_API_KEY=
TRELLO_API_TOKEN=
TRELLO_BOARD_ID=
TRELLO_TODO_LIST_ID=
TRELLO_DONE_LIST_ID=

# Mapping Trello List ID -> Airtable Status
TRELLO_TO_AIRTABLE_STATUS_MAP=
```

- **Airtable personal access token** — [airtable.com/create/tokens](https://airtable.com/create/tokens)
- **Trello API key and token** — [trello.com/power-ups/admin](https://trello.com/power-ups/admin)

## Running it

```bash
python main.py
```

Both sync directions run in sequence, with progress written to the console via the standard logging module.

## Project layout

| Path | Description |
|---|---|
| `main.py` | Entry point — loads config, initialises clients, runs both syncs |
| `airtable_client.py` | Airtable REST wrapper |
| `trello_client.py` | Trello REST wrapper |
| `sync_logic.py` | Forward and reverse sync logic |

## Note

Credentials are loaded from `.env`, which is gitignored.
