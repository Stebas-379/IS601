# Dosa Restaurant REST API

A FastAPI and SQLite REST API backend for managing customers, menu items, and orders for a dosa restaurant.

## Design Overview

The project uses a normalized SQLite database (`db.sqlite`) with foreign key constraints enabled (`PRAGMA foreign_keys = ON`):

- **customers**: `id` (PK), `name`, `phone` (UNIQUE)
- **items**: `id` (PK), `name` (UNIQUE), `price`
- **orders**: `id` (PK), `timestamp`, `cust_id` (FK -> `customers.id`), `notes`
- **item_list**: join table linking `order_id` (FK -> `orders.id`) and `item_id` (FK -> `items.id`)

`init_db.py` initializes `db.sqlite` from `example_orders.json`. `main.py` exposes CRUD endpoints using FastAPI and Pydantic models for request/response validation.

## Setup & Usage

1. Install dependencies:
   ```bash
   pip install "fastapi[standard]"