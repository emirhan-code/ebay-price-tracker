"""
eBay Price Tracker - configuration.

Everything secret (Discord webhook, eBay credentials) lives in a local .env
file, never in the code. Search targets are edited in targets.json.
"""

import json
import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# --- What to track (edit targets.json) ---
TARGETS_FILE = os.path.join(BASE_DIR, "targets.json")


def load_targets(path: str = TARGETS_FILE) -> list[dict]:
    """
    Each target: {"name": "...", "query": "...", "new_only": true,
                  "min_price": null, "max_price": null}
    """
    with open(path, encoding="utf-8") as f:
        targets = json.load(f)
    for t in targets:
        if not t.get("name") or not t.get("query"):
            raise ValueError(f"Every target needs a 'name' and a 'query': {t}")
    return targets


# --- Notifications ---
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")
# Alert when a price drops by at least this many USD *or* this percent.
# Set either one to 0 to disable it.
PRICE_DROP_THRESHOLD_USD = float(os.environ.get("PRICE_DROP_THRESHOLD_USD", "50"))
PRICE_DROP_THRESHOLD_PERCENT = float(os.environ.get("PRICE_DROP_THRESHOLD_PERCENT", "5"))

# --- Storage & output ---
DB_PATH = os.environ.get("TRACKER_DB_PATH", os.path.join(BASE_DIR, "data", "price_tracker.db"))
DASHBOARD_PATH = os.environ.get("TRACKER_DASHBOARD_PATH", os.path.join(BASE_DIR, "dashboard", "index.html"))

# --- Scheduling (only used by `python main.py --loop`) ---
RUN_INTERVAL_HOURS = float(os.environ.get("RUN_INTERVAL_HOURS", "6"))
MAX_RESULTS_PER_TARGET = int(os.environ.get("MAX_RESULTS_PER_TARGET", "10"))
