import importlib
import os
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))


@pytest.fixture()
def tracker(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACKER_DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("TRACKER_DASHBOARD_PATH", str(tmp_path / "index.html"))
    monkeypatch.setenv("PRICE_DROP_THRESHOLD_USD", "50")
    monkeypatch.setenv("PRICE_DROP_THRESHOLD_PERCENT", "5")
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "")
    mods = {}
    for name in ("config", "database", "notifier", "dashboard_generator", "ebay_api", "main"):
        if name in sys.modules:
            del sys.modules[name]
    for name in ("config", "database", "notifier", "dashboard_generator", "ebay_api", "main"):
        mods[name] = importlib.import_module(name)
    return mods, tmp_path


def test_thresholds(tracker):
    n = tracker[0]["notifier"]
    assert n.should_notify(1000, 940)        # -60 USD
    assert n.should_notify(100, 94)          # -6 %
    assert not n.should_notify(1000, 980)    # -20 USD, -2 %
    assert not n.should_notify(None, 90)     # first sighting
    assert not n.should_notify(90, 100)      # price rise


def test_database_keeps_history_and_extremes(tracker):
    db = tracker[0]["database"]
    db.init_db()
    assert db.upsert_product("ebay", "X", "https://e/1", 100)["is_new"]
    ch = db.upsert_product("ebay", "X", "https://e/1", 80)
    assert ch["old_price"] == 100 and ch["new_price"] == 80
    db.upsert_product("ebay", "X", "https://e/1", 120)
    p = db.get_all_products()[0]
    assert (p["lowest_price"], p["highest_price"], p["current_price"]) == (80, 120, 120)


def test_cycle_alerts_only_on_drops_and_escapes_html(tracker):
    mods, tmp = tracker
    main = mods["main"]
    data = {"t": [{"product_name": "<b>Card</b>", "price": 1000.0, "url": "https://e/1"},
                  {"product_name": "Other", "price": 50.0, "url": "https://e/2"}]}
    alerts = []
    notify = lambda *a: alerts.append(a) or True  # noqa: E731
    targets = [{"name": "t", "query": "t"}]
    main.run_cycle(targets, fetch=lambda t: data["t"], notify=notify)
    assert alerts == []                          # first sighting: no alert
    data["t"][0]["price"] = 900.0                # -100 USD
    data["t"][1]["price"] = 55.0                 # rise
    out = main.run_cycle(targets, fetch=lambda t: data["t"], notify=notify)
    assert out["alerts"] == 1 and alerts[0][2:4] == (1000.0, 900.0)
    html = (tmp / "index.html").read_text(encoding="utf-8")
    assert "&lt;b&gt;Card&lt;/b&gt;" in html and "<b>Card</b>" not in html


def test_api_error_does_not_stop_other_targets(tracker):
    mods, _ = tracker
    main, api = mods["main"], mods["ebay_api"]

    def fetch(t):
        if t["name"] == "bad":
            raise api.EbayApiError("401 invalid_client")
        return [{"product_name": "ok", "price": 10.0, "url": "https://e/3"}]

    out = main.run_cycle([{"name": "bad", "query": "x"}, {"name": "good", "query": "y"}],
                         fetch=fetch, notify=lambda *a: True)
    assert out["found"] == 1 and len(out["errors"]) == 1


def test_targets_file_is_valid(tracker):
    assert len(tracker[0]["config"].load_targets()) >= 1
