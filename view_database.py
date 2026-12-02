"""
Read-only utility - prints what's actually stored in the local SQLite
database (data/price_tracker.db), so you can confirm price history is
being saved correctly without needing a separate DB browser tool.

Usage:
    python view_database.py
"""

from database import get_connection, init_db

def main():
    init_db()  # safe no-op if tables already exist
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as c FROM products")
    product_count = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM price_history")
    history_count = cur.fetchone()["c"]

    from config import DB_PATH
    print(f"Database file: {DB_PATH}")
    print(f"Products tracked: {product_count}")
    print(f"Total price history entries: {history_count}")
    print()

    if product_count == 0:
        print("No products yet - run 'python main.py' at least once first.")
        conn.close()
        return

    print("--- Current products ---")
    cur.execute("""
        SELECT site, product_name, current_price, previous_price,
               lowest_price, highest_price, last_checked
        FROM products
        ORDER BY site, product_name
    """)
    for row in cur.fetchall():
        name = row["product_name"][:55]
        print(f"[{row['site']:8}] {name}")
        print(f"           current: {row['current_price']}  "
              f"previous: {row['previous_price']}  "
              f"low: {row['lowest_price']}  high: {row['highest_price']}")
        print(f"           last checked: {row['last_checked']}")
        print()

    print("--- Price history sample (last 10 entries overall) ---")
    cur.execute("""
        SELECT p.product_name, h.price, h.checked_at
        FROM price_history h
        JOIN products p ON p.id = h.product_id
        ORDER BY h.checked_at DESC
        LIMIT 10
    """)
    for row in cur.fetchall():
        print(f"{row['checked_at']}  {row['price']:>12}  {row['product_name'][:50]}")

    conn.close()

if __name__ == "__main__":
    main()
