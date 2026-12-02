"""
Generates a simple static HTML dashboard from the current product table.
Plain HTML table (no JavaScript); product titles are HTML-escaped.
"""

import html
import os
from datetime import datetime, timezone
from config import DASHBOARD_PATH
from database import get_all_products

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Price Tracker Dashboard</title>
<style>
    body {{ font-family: Arial, sans-serif; margin: 40px; background: #f7f7f7; }}
    h1 {{ color: #222; }}
    table {{ border-collapse: collapse; width: 100%; background: #fff; }}
    th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
    th {{ background: #333; color: #fff; }}
    tr:nth-child(even) {{ background: #f2f2f2; }}
    .drop {{ color: #1a7f37; font-weight: bold; }}
    .rise {{ color: #cf222e; font-weight: bold; }}
    .flat {{ color: #666; }}
    .meta {{ color: #666; margin-bottom: 20px; }}
</style>
</head>
<body>
<h1>Price Tracker Dashboard</h1>
<p class="meta">Last updated: {last_updated}</p>
<table>
<tr>
    <th>Site</th>
    <th>Product</th>
    <th>Current Price</th>
    <th>Previous Price</th>
    <th>Change %</th>
    <th>Lowest Seen</th>
    <th>Highest Seen</th>
</tr>
{rows}
</table>
</body>
</html>
"""

ROW_TEMPLATE = """<tr>
    <td>{site}</td>
    <td><a href="{url}" target="_blank">{product_name}</a></td>
    <td>{current_price}</td>
    <td>{previous_price}</td>
    <td class="{change_class}">{change_percent}</td>
    <td>{lowest_price}</td>
    <td>{highest_price}</td>
</tr>"""


def _fmt(value):
    return f"{value:.2f}" if value is not None else "-"


def generate_dashboard():
    products = get_all_products()
    rows_html = []

    for p in products:
        current = p["current_price"]
        previous = p["previous_price"]

        if previous and current is not None:
            change_pct = ((current - previous) / previous) * 100
            if change_pct < 0:
                change_class, change_str = "drop", f"{change_pct:.1f}%"
            elif change_pct > 0:
                change_class, change_str = "rise", f"+{change_pct:.1f}%"
            else:
                change_class, change_str = "flat", "0.0%"
        else:
            change_class, change_str = "flat", "-"

        rows_html.append(ROW_TEMPLATE.format(
            site=p["site"].capitalize(),
            url=html.escape(p["url"], quote=True),
            product_name=html.escape(p["product_name"][:80]),
            current_price=_fmt(current),
            previous_price=_fmt(previous),
            change_class=change_class,
            change_percent=change_str,
            lowest_price=_fmt(p["lowest_price"]),
            highest_price=_fmt(p["highest_price"]),
        ))

    page = TEMPLATE.format(
        last_updated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        rows="\n".join(rows_html) if rows_html else "<tr><td colspan='7'>No data yet</td></tr>",
    )

    os.makedirs(os.path.dirname(DASHBOARD_PATH), exist_ok=True)
    with open(DASHBOARD_PATH, "w", encoding="utf-8") as f:
        f.write(page)

    return DASHBOARD_PATH
