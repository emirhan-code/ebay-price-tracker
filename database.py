"""
Database layer - SQLite storage for scraped products and price history.
"""

import sqlite3
import os
from datetime import datetime, timezone
from config import DB_PATH


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist. Safe to call on every run."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site TEXT NOT NULL,
            product_name TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            current_price REAL,
            previous_price REAL,
            lowest_price REAL,
            highest_price REAL,
            last_checked TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            price REAL NOT NULL,
            checked_at TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    """)

    conn.commit()
    conn.close()


def upsert_product(site, product_name, url, price):
    """
    Insert a new product or update an existing one's price.
    Returns a dict describing the change: {product_id, old_price, new_price, is_new}
    """
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()

    cur.execute("SELECT * FROM products WHERE url = ?", (url,))
    existing = cur.fetchone()

    if existing is None:
        cur.execute("""
            INSERT INTO products (site, product_name, url, current_price, previous_price,
                                   lowest_price, highest_price, last_checked)
            VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
        """, (site, product_name, url, price, price, price, now))
        product_id = cur.lastrowid
        result = {"product_id": product_id, "old_price": None, "new_price": price, "is_new": True}
    else:
        product_id = existing["id"]
        old_price = existing["current_price"]
        lowest = min(existing["lowest_price"], price) if existing["lowest_price"] is not None else price
        highest = max(existing["highest_price"], price) if existing["highest_price"] is not None else price

        cur.execute("""
            UPDATE products
            SET previous_price = ?, current_price = ?, lowest_price = ?,
                highest_price = ?, last_checked = ?, product_name = ?
            WHERE id = ?
        """, (old_price, price, lowest, highest, now, product_name, product_id))
        result = {"product_id": product_id, "old_price": old_price, "new_price": price, "is_new": False}

    cur.execute("""
        INSERT INTO price_history (product_id, price, checked_at)
        VALUES (?, ?, ?)
    """, (product_id, price, now))

    conn.commit()
    conn.close()
    return result


def get_all_products():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products ORDER BY site, product_name")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]
