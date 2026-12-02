"""
Discord notification module - sends a message when a tracked product's
price drops by at least PRICE_DROP_THRESHOLD_USD or PRICE_DROP_THRESHOLD_PERCENT.
"""

import requests
from config import DISCORD_WEBHOOK_URL, PRICE_DROP_THRESHOLD_PERCENT, PRICE_DROP_THRESHOLD_USD


def send_price_drop_alert(product_name, site, old_price, new_price, url):
    if not DISCORD_WEBHOOK_URL:
        print(f"[WARN] No Discord webhook configured - skipping alert for {product_name}")
        return False

    drop = old_price - new_price
    percent = (drop / old_price) * 100 if old_price else 0

    embed = {
        "title": "📉 Price Drop Alert",
        "description": f"**{product_name}**",
        "color": 3066993,  # green
        "fields": [
            {"name": "Site", "value": site.capitalize(), "inline": True},
            {"name": "Old Price", "value": f"{old_price:.2f}", "inline": True},
            {"name": "New Price", "value": f"{new_price:.2f}", "inline": True},
            {"name": "Drop", "value": f"{drop:.2f} ({percent:.1f}%)", "inline": True},
            {"name": "Link", "value": url, "inline": False},
        ],
    }

    payload = {"embeds": [embed]}

    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=20)
        if response.status_code not in (200, 204):
            print(f"[WARN] Discord webhook returned status {response.status_code}: {response.text[:200]}")
            return False
        return True
    except requests.exceptions.Timeout:
        print("[WARN] Discord webhook request timed out (20s) - this is usually a local "
              "network/firewall/VPN/antivirus issue blocking or slowing the connection to "
              "discord.com, not a problem with the webhook URL itself. Try: disabling VPN "
              "temporarily, checking firewall/antivirus outbound rules, or testing on a "
              "different network.")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"[WARN] Could not connect to Discord at all: {e}")
        return False
    except requests.exceptions.RequestException as e:
        print(f"[WARN] Failed to send Discord notification: {e}")
        return False


def should_notify(old_price, new_price):
    """
    Returns True if the price drop meets either configured threshold
    (absolute USD amount or percentage). A threshold set to 0 is disabled.
    old_price is None for newly discovered products - no alert on first sighting.
    """
    if old_price is None or new_price is None or old_price <= 0:
        return False
    drop = old_price - new_price
    if drop <= 0:
        return False
    by_amount = PRICE_DROP_THRESHOLD_USD > 0 and drop >= PRICE_DROP_THRESHOLD_USD
    by_percent = PRICE_DROP_THRESHOLD_PERCENT > 0 and drop / old_price * 100 >= PRICE_DROP_THRESHOLD_PERCENT
    return by_amount or by_percent
