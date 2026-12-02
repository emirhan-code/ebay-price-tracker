"""
Sends one test price-drop alert to your Discord channel, so you can check the
webhook works without waiting for a real price drop.

Usage:
    1. Put DISCORD_WEBHOOK_URL=... in your .env file
    2. python test_discord.py
"""

from config import DISCORD_WEBHOOK_URL
from notifier import send_price_drop_alert


def main():
    if not DISCORD_WEBHOOK_URL:
        print("DISCORD_WEBHOOK_URL is empty. Add it to your .env file and run this again.")
        return

    print("Sending a test price-drop alert to Discord...")
    sent = send_price_drop_alert(
        product_name="TEST - Example product (this is a test alert)",
        site="ebay",
        old_price=2499.99,
        new_price=1899.99,
        url="https://www.ebay.com/",
    )
    if sent:
        print("SUCCESS - check your Discord channel for the test message.")
    else:
        print("FAILED - see the [WARN] message above for the reason "
              "(wrong URL, deleted webhook, network issue, etc.)")


if __name__ == "__main__":
    main()
