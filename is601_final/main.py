"""FastAPI REST API backend for the dosa restaurant."""

import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

conn = sqlite3.connect("db.sqlite", check_same_thread=False)
conn.execute("PRAGMA foreign_keys = ON;")
cursor = conn.cursor()

app = FastAPI(title="Dosa Restaurant API")


# ---------- Models ----------

class Customer(BaseModel):
    cust_id: Optional[int] = None
    name: str
    phone: str


class Item(BaseModel):
    item_id: Optional[int] = None
    name: str
    price: float


class Order(BaseModel):
    order_id: Optional[int] = None
    timestamp: int
    cust_id: int
    notes: Optional[str] = ""
    items: list[int]


# ---------- Customers ----------

@app.get("/customers/{cust_id}")
async def get_customer(cust_id: int):
    """Lookup a customer by their ID and return that customer."""
    cursor.execute("SELECT id, name, phone FROM customers WHERE id=?;", (cust_id,))
    customer = cursor.fetchone()
    if customer is not None:
        return Customer(cust_id=customer[0], name=customer[1], phone=customer[2])
    raise HTTPException(status_code=404, detail="Customer ID not found")


@app.post("/customers")
async def post_customer(customer: Customer):
    """Create a new customer."""
    try:
        cursor.execute(
            "INSERT INTO customers (name, phone) VALUES (?, ?);",
            (customer.name, customer.phone),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Customer phone already exists") from exc
    customer.cust_id = cursor.lastrowid
    return customer


@app.delete("/customers/{cust_id}")
async def delete_customer(cust_id: int):
    """Delete a customer by ID."""
    cursor.execute("DELETE FROM customers WHERE id=?;", (cust_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Customer {cust_id} not found")
    return {"message": f"Customer {cust_id} was deleted"}


@app.put("/customers/{cust_id}")
async def update_customer(cust_id: int, customer: Customer):
    """Update an existing customer."""
    if cust_id != customer.cust_id:
        raise HTTPException(status_code=400, detail="Customer IDs do not match")
    try:
        cursor.execute(
            "UPDATE customers SET id=?, name=?, phone=? WHERE id=?;",
            (customer.cust_id, customer.name, customer.phone, cust_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Customer phone already exists") from exc
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Customer {cust_id} not found")
    return customer


# ---------- Items ----------

@app.get("/items/{item_id}")
async def get_item(item_id: int):
    """Lookup an item by its ID and return that item."""
    cursor.execute("SELECT id, name, price FROM items WHERE id=?;", (item_id,))
    item = cursor.fetchone()
    if item is not None:
        return Item(item_id=item[0], name=item[1], price=item[2])
    raise HTTPException(status_code=404, detail="Item ID not found")


@app.post("/items")
async def post_item(item: Item):
    """Create a new menu item."""
    try:
        cursor.execute(
            "INSERT INTO items (name, price) VALUES (?, ?);",
            (item.name, item.price),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Item name already exists") from exc
    item.item_id = cursor.lastrowid
    return item


@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    """Delete a menu item by ID."""
    cursor.execute("DELETE FROM items WHERE id=?;", (item_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return {"message": f"Item {item_id} was deleted"}


@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    """Update an existing menu item."""
    if item_id != item.item_id:
        raise HTTPException(status_code=400, detail="Item IDs do not match")
    try:
        cursor.execute(
            "UPDATE items SET id=?, name=?, price=? WHERE id=?;",
            (item.item_id, item.name, item.price, item_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Item name already exists") from exc
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item


# ---------- Orders ----------

@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    """Lookup an order and its associated item IDs."""
    cursor.execute(
        "SELECT id, timestamp, cust_id, notes FROM orders WHERE id=?;",
        (order_id,),
    )
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Order ID not found")

    cursor.execute("SELECT item_id FROM item_list WHERE order_id=?;", (order_id,))
    items = [r[0] for r in cursor.fetchall()]

    return Order(
        order_id=row[0],
        timestamp=row[1],
        cust_id=row[2],
        notes=row[3],
        items=items,
    )


@app.post("/orders")
async def post_order(order: Order):
    """Create a new order after validating customer and items."""
    if not order.items:
        raise HTTPException(status_code=400, detail="Order needs at least one item")

    cursor.execute("SELECT id FROM customers WHERE id=?;", (order.cust_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Customer ID not found")

    for item_id in order.items:
        cursor.execute("SELECT id FROM items WHERE id=?;", (item_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Item ID not found")

    cursor.execute(
        "INSERT INTO orders (timestamp, cust_id, notes) VALUES (?, ?, ?);",
        (order.timestamp, order.cust_id, order.notes),
    )
    order.order_id = cursor.lastrowid

    for item_id in order.items:
        cursor.execute(
            "INSERT INTO item_list (order_id, item_id) VALUES (?, ?);",
            (order.order_id, item_id),
        )
    conn.commit()
    return order


@app.delete("/orders/{order_id}")
async def delete_order(order_id: int):
    """Delete an order by ID."""
    cursor.execute("DELETE FROM orders WHERE id=?;", (order_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    return {"message": f"Order {order_id} was deleted"}


@app.put("/orders/{order_id}")
async def update_order(order_id: int, order: Order):
    """Update an existing order and replace its items."""
    if order_id != order.order_id:
        raise HTTPException(status_code=400, detail="Order IDs do not match")

    if not order.items:
        raise HTTPException(status_code=400, detail="Order needs at least one item")

    cursor.execute("SELECT id FROM customers WHERE id=?;", (order.cust_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Customer ID not found")

    for item_id in order.items:
        cursor.execute("SELECT id FROM items WHERE id=?;", (item_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Item ID not found")

    cursor.execute(
        "UPDATE orders SET timestamp=?, cust_id=?, notes=? WHERE id=?;",
        (order.timestamp, order.cust_id, order.notes, order_id),
    )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

    cursor.execute("DELETE FROM item_list WHERE order_id=?;", (order_id,))
    for item_id in order.items:
        cursor.execute(
            "INSERT INTO item_list (order_id, item_id) VALUES (?, ?);",
            (order_id, item_id),
        )
    conn.commit()
    return order