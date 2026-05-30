# mileiq-client

An unofficial, typed Python client for the [MileIQ](https://mileiq.com) web API
(GraphQL gateway + REST satellites): login, drive listing/summaries, drive
reclassification, vehicles, rates, contacts, and more.

```python
from datetime import datetime, timezone
from mileiq import MileIQClient, DriveCategory

with MileIQClient.from_env() as miq:           # reads MILEIQ_USERNAME / MILEIQ_PASSWORD
    me = miq.get_me()
    print(me.email, me.is_premium)

    start = datetime(2026, 5, 1, tzinfo=timezone.utc)
    end = datetime.now(timezone.utc)
    for drive in miq.iter_drives(start, end):  # auto-paginates
        print(drive.start_date, round(drive.google_distance or 0, 1), drive.purpose.category)

    # Reclassify a drive as business
    miq.classify_drive("6a198bc8b557c37747708f02", DriveCategory.BUSINESS, purpose="Client visit")
```

---

## ⚠️ Disclaimer — please read

> **This is an unofficial, reverse-engineered, AI-generated project. Use it at your own risk.**

- **Not affiliated with, authorized, or endorsed by MileIQ or Microsoft.** "MileIQ" and
  "Microsoft" are trademarks of their respective owners. This project is independent.
- **Reverse-engineered from a packet capture** of the official MileIQ web dashboard. There is
  **no official, documented, or supported public API.** Nothing here is guaranteed correct or complete.
- **Written almost entirely by an AI** ([Claude](https://www.anthropic.com/claude), via Anthropic's
  Claude Code) from that capture. A human reviewed and published it — but treat it accordingly and
  read the code before you rely on it.
- **No warranty of any kind.** Provided "AS IS" (see [LICENSE](LICENSE)). It may be wrong, may stop
  working without notice if MileIQ changes their API, and **can mutate your data** — `classify_drive`
  / `edit_drives` write to your real account.
- **YMMV.** It was validated against exactly one real account. Behavior on yours may differ.
- **You are responsible for your own use**, including compliance with MileIQ's Terms of Service and
  any applicable law. Don't hammer the API.
- **Your credentials are yours to protect.** This logs in with your real MileIQ
  username/password — never commit them; use a local `.env` (already git-ignored here).

If any of that is not acceptable to you, don't use this.

---

## Install

```bash
pip install -e ".[dev]"
```

Requires Python ≥ 3.10. Runtime deps: `httpx`, `pydantic`, `pydantic-settings`.

## Credentials

Copy `.env.example` to `.env` and fill it in (`.env` is git-ignored):

```
MILEIQ_USERNAME=you@example.com
MILEIQ_PASSWORD=your-password
```

`MileIQClient.from_env()` reads these (and a `.env` file) automatically. You can also pass
`username=`/`password=` explicitly, or an existing `token=`. The client logs in lazily and
re-authenticates when the bearer token expires.

## What's covered

- **Auth:** `validate_email`, lazy `login`, JWT-expiry-driven re-login.
- **Account:** `get_me`, `get_user_data` (vehicles, purposes, named locations),
  `get_subscription_data`, analytics opt-out status/toggle.
- **Drives:** `get_drives` (rich filters), `iter_drives` (auto-pagination), `get_drives_summary`,
  `get_drives_totals`, `edit_drives` / `classify_drive`.
- **Reference data:** `get_default_rate`, `search_suggestions`, `get_contacts`,
  `get_contact_types`, `get_notifications`.
- **REST satellites:** `get_team`, `get_team_membership`, `list_contact_reports`
  (return `None`/`[]` for accounts without teams/reports).

Responses are [pydantic](https://docs.pydantic.dev) models where it adds value (`Drive`, `Me`,
`SubscriptionData`, `DriveSummary`, `DriveTotals`, …), with `extra="allow"` so fields MileIQ adds
later are never silently dropped.

### Drive categories

```python
class DriveCategory(IntEnum):
    UNCLASSIFIED = 0
    PERSONAL = 1
    BUSINESS = 2
```

This mapping was **verified against the live API** (per-category counts matched the account's
`drivesSummary.totals` exactly). Note `1`/`2` are the reverse of the "obvious" guess — confirm on
your own account before any bulk `edit_drives`.

## How it was built

Produced by Anthropic's **Claude Code** from a HAR-style packet capture of the MileIQ web
dashboard: the GraphQL operations and REST endpoints were extracted verbatim, modeled, and
implemented test-first. The full implementation plan Claude followed is included under
[`docs/`](docs/), and `scripts/verify_live.py` shows how the live verification was done.

## Development

```bash
pip install -e ".[dev]"
pytest          # 43 tests
ruff check src tests
mypy
```

## Status

Alpha / provisional. It works (sync, `httpx`-based), but the API is undocumented and may change.
PRs welcome — just understand the project's nature (see the disclaimer).

## License

[MIT](LICENSE) © 2026 Jonathan Addington.
