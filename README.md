# eBay Price Tracker

Tracks eBay listings for the searches you choose, stores the price history in SQLite,
sends a Discord alert when a price drops, and writes a simple HTML dashboard.

It uses eBay's **official Browse API** — no scraping, no bot detection, no CAPTCHAs.

## Features
- Any number of searches in `targets.json` (query, new-only, min/max price)
- Price history per listing: current, previous, lowest and highest price
- Discord alert when a price drops by **X USD or Y %** (both configurable)
- Static HTML dashboard (`dashboard/index.html`) with price changes
- One bad search or API error does not stop the others
- Secrets live in `.env`, never in the code

## Try it without any API keys

```bash
pip install -r requirements.txt
python main.py --demo
```

The demo replays two recorded runs from `sample_data/` (fake listings). On the second
run two prices drop, so you can see the alert logic, the database and the dashboard
working:

```
[ALERT] Example RTX 4090 Gaming OC 24GB ...: 1899.99 -> 1749.99
[ALERT] Example 75% Hot-Swap Mechanical Keyboard ...: 89.99 -> 79.99
Done: 5 listings checked, 2 alerts sent, 0 errors
```

Then open `dashboard/index.html` in a browser, or run `python view_database.py`.

## Real use

1. Create a free account at [developer.ebay.com](https://developer.ebay.com), create an
   application and copy the **Production** App ID (Client ID) and Cert ID (Client Secret).
2. Copy `.env.example` to `.env` and fill in `EBAY_APP_ID`, `EBAY_CERT_ID` and, for alerts,
   `DISCORD_WEBHOOK_URL`. Check the webhook with `python test_discord.py`.
3. Edit `targets.json`:
   ```json
   [{"name": "RTX 4090 (new)", "query": "RTX 4090", "new_only": true, "min_price": null, "max_price": null}]
   ```
4. Run `python main.py`.

### Running on a schedule
Run it every few hours with **cron** (Linux/macOS):
```
0 */6 * * * cd /path/to/ebay-price-tracker && /usr/bin/python3 main.py >> tracker.log 2>&1
```
or with **Task Scheduler** on Windows. `python main.py --loop` also works for testing.

## Settings (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `EBAY_APP_ID`, `EBAY_CERT_ID` | — | eBay API credentials (the Dev ID is not needed) |
| `DISCORD_WEBHOOK_URL` | empty | Alerts are skipped if empty |
| `PRICE_DROP_THRESHOLD_USD` | 50 | Alert when the price drops by at least this amount (0 = off) |
| `PRICE_DROP_THRESHOLD_PERCENT` | 5 | …or by at least this percent (0 = off) |
| `RUN_INTERVAL_HOURS` | 6 | Only for `--loop` |

## Project structure

```
main.py                 runs a check (or --demo / --loop)
ebay_api.py             eBay Browse API client (OAuth client credentials)
database.py             SQLite storage and price history
notifier.py             Discord alerts and drop thresholds
dashboard_generator.py  HTML dashboard
targets.json            what to track
tests/                  pytest tests (python -m pytest -q)
```

## Built with
Python · requests · SQLite · eBay Browse API · Discord webhooks
