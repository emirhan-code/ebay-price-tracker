"""
eBay Price Tracker - runs one check of every target in targets.json.

Usage:
    python main.py            # run once (schedule it with cron / Task Scheduler)
    python main.py --loop     # keep running every RUN_INTERVAL_HOURS (for testing)
    python main.py --demo     # no API keys needed: replays sample data to show
                              # the database, alerts and dashboard in action
"""

import argparse
import json
import os
import time
import traceback
from datetime import datetime, timezone

import config
import ebay_api
from dashboard_generator import generate_dashboard
from database import init_db, upsert_product
from notifier import send_price_drop_alert, should_notify

DEMO_FILE = os.path.join(config.BASE_DIR, "sample_data", "demo_runs.json")


def log(msg):
    print(f"[{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}] {msg}")


def fetch_live(target):
    return ebay_api.search_ebay_api(
        target["query"],
        condition_new_only=target.get("new_only", True),
        min_price=target.get("min_price"),
        max_price=target.get("max_price"),
        max_results=config.MAX_RESULTS_PER_TARGET,
    )


def run_cycle(targets, fetch=fetch_live, notify=send_price_drop_alert):
    """Checks every target once. Returns a summary dict."""
    init_db()
    found = alerts = 0
    errors = []

    for target in targets:
        log(f"Checking: {target['name']}")
        try:
            results = fetch(target)
        except ebay_api.EbayApiError as e:
            log(f"  [ERROR] {e}")
            errors.append({"target": target["name"], "error": str(e)})
            continue
        except Exception as e:  # keep going with the other targets
            log(f"  [ERROR] Unexpected: {e}")
            traceback.print_exc()
            errors.append({"target": target["name"], "error": str(e)})
            continue

        log(f"  {len(results)} listings")
        found += len(results)
        for item in results:
            change = upsert_product("ebay", item["product_name"], item["url"], item["price"])
            if not change["is_new"] and should_notify(change["old_price"], change["new_price"]):
                log(f"  [ALERT] {item['product_name'][:50]}: {change['old_price']:.2f} -> {change['new_price']:.2f}")
                if notify(item["product_name"], "ebay", change["old_price"], change["new_price"], item["url"]):
                    alerts += 1

    path = generate_dashboard()
    log(f"Dashboard: {path}")
    log(f"Done: {found} listings checked, {alerts} alerts sent, {len(errors)} errors")
    return {"found": found, "alerts": alerts, "errors": errors}


def run_demo():
    """Replays two recorded runs from sample_data/ - the second has price drops."""
    with open(DEMO_FILE, encoding="utf-8") as f:
        runs = json.load(f)
    targets = [{"name": name, "query": name} for name in runs[0]]

    def printed_alert(name, site, old, new, url):
        print(f"      (demo) would send Discord alert: {name[:40]} {old:.2f} -> {new:.2f}")
        return True

    for i, run in enumerate(runs, 1):
        log(f"--- Demo run {i}/{len(runs)} ---")
        run_cycle(targets, fetch=lambda t, run=run: run[t["name"]], notify=printed_alert)


def main():
    p = argparse.ArgumentParser(description="Track eBay prices with the official Browse API")
    p.add_argument("--loop", action="store_true", help="run every RUN_INTERVAL_HOURS")
    p.add_argument("--demo", action="store_true", help="replay sample data, no API keys needed")
    args = p.parse_args()

    if args.demo:
        run_demo()
        return
    if not ebay_api.is_configured():
        raise SystemExit("EBAY_APP_ID / EBAY_CERT_ID are not set. Add them to .env "
                         "(see README), or try `python main.py --demo` first.")
    targets = config.load_targets()
    if not args.loop:
        run_cycle(targets)
        return
    log(f"Loop mode: every {config.RUN_INTERVAL_HOURS} hour(s). Ctrl+C to stop.")
    while True:
        run_cycle(targets)
        time.sleep(config.RUN_INTERVAL_HOURS * 3600)


if __name__ == "__main__":
    main()
