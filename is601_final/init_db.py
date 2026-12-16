"""Initialize db.sqlite from example_orders.json using relational constraints."""

import json
import sqlite3
from pathlib import Path

DB_PATH = Path("db.sqlite")
JSON_PATH = Path("example_orders.json")


def create_tables(conn: sqlite3.Connection) -> None:
    """Create normalized SQLite tables with primary and foreign keys."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            price REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER NOT NULL,
            cust_id INTEGER NOT NULL,
            notes TEXT,
            FOREIGN KEY (cust_id) REFERENCES customers(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS item_list (
            order_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
        );
        """
    )


def seed_database(conn: sqlite3.Connection, json_path: Path) -> None:
    """Populate customers, items, orders, and item_list from JSON."""
    with json_path.open("r", encoding="utf-8") as file:
        orders = json.load(file)

    cursor = conn.cursor()
    for order in orders:
        phone = order["phone"]
        name = order["name"]

        cursor.execute(
            "INSERT OR IGNORE INTO customers (name, phone) VALUES (?, ?);",
            (name, phone),
        )
        cursor.execute("SELECT id FROM customers WHERE phone = ?;", (phone,))
        cust_id = cursor.fetchone()[0]

        cursor.execute(
            "INSERT INTO orders (timestamp, cust_id, notes) VALUES (?, ?, ?);",
            (order.get("timestamp", 0), cust_id, order.get("notes", "")),
        )
        order_id = cursor.lastrowid

        for item in order.get("items", []):
            cursor.execute(
                "INSERT OR IGNORE INTO items (name, price) VALUES (?, ?);",
                (item["name"], item["price"]),
            )
            cursor.execute("SELECT id FROM items WHERE name = ?;", (item["name"],))
            item_id = cursor.fetchone()[0]

            cursor.execute(
                "INSERT INTO item_list (order_id, item_id) VALUES (?, ?);",
                (order_id, item_id),
            )


def main() -> None:
    """Reset db.sqlite and initialize tables with sample data."""
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        create_tables(conn)
        if JSON_PATH.exists():
            seed_database(conn, JSON_PATH)
        conn.commit()
    print(f"Successfully initialized {DB_PATH}.")


if __name__ == "__main__":
    main()