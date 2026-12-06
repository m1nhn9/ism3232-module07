# Author: Minh Nguyen
"""SQLite storage for Campus Print Desk orders and pickup-change requests."""

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def reset_database(db_file):
    """Rebuild the evaluation database from the sample data in schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS services")
    conn.execute("DROP TABLE IF EXISTS print_orders")
    conn.commit()
    conn.close()
    create_tables(db_file)


def find_order(db_file, order_id):
    """Return the print order with this exact ID, or None."""
    return query_one(
        db_file, "SELECT * FROM print_orders WHERE order_id = ?", (order_id,)
    )


def find_service(db_file, name):
    """Return one service by its exact name, or None."""
    return query_one(db_file, "SELECT * FROM services WHERE name = ?", (name,))


def service_names(db_file):
    """List known service names for matching a customer's sentence."""
    return [
        row["name"]
        for row in query_all(db_file, "SELECT name FROM services ORDER BY name")
    ]


def all_orders(db_file):
    """List print orders for staff review."""
    return query_all(db_file, "SELECT * FROM print_orders ORDER BY order_id")


def status_report(db_file):
    """Count print orders by status for the Staff tab."""
    return query_all(
        db_file,
        "SELECT status, COUNT(*) AS orders FROM print_orders GROUP BY status ORDER BY status",
    )


def all_services(db_file):
    """List service prices and billing units for the staff price editor."""
    return query_all(db_file, "SELECT * FROM services ORDER BY name")


def set_service_price(db_file, name, price):
    """Change the price of the selected service without changing other rows."""
    change(db_file, "UPDATE services SET price = ? WHERE name = ?", (price, name))


def add_change_request(db_file, order_id, new_value):
    """File a waiting pickup request; do not change the order."""
    return change(
        db_file,
        "INSERT INTO change_requests (order_id, new_value) VALUES (?, ?)",
        (order_id, new_value),
    )


def find_request(db_file, number):
    """Return one request, or None for an unknown number."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    """List undecided requests in the order they were filed."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = ? ORDER BY number",
        ("waiting",),
    )


def approve_request(db_file, number):
    """Apply one waiting request and record approval in the same transaction."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    try:
        # Lock the decision until both updates commit, so two reviewers cannot apply it twice.
        conn.execute("BEGIN IMMEDIATE")
        request = conn.execute(
            "SELECT * FROM change_requests WHERE number = ?", (number,)
        ).fetchone()
        if request is None:
            return f"There is no request {number}."
        if request["status"] != "waiting":
            return f"Request {number} is already {request['status']}."
        order = conn.execute(
            "SELECT * FROM print_orders WHERE order_id = ?", (request["order_id"],)
        ).fetchone()
        if order is None or order["status"] == "cancelled":
            return f"Request {number} cannot be approved: the order is missing or cancelled."
        conn.execute(
            "UPDATE print_orders SET pickup_date = ? WHERE order_id = ?",
            (request["new_value"], request["order_id"]),
        )
        conn.execute(
            "UPDATE change_requests SET status = ? WHERE number = ?",
            ("approved", number),
        )
        conn.commit()
        return f"Request {number} approved."
    finally:
        conn.close()


def reject_request(db_file, number):
    """Reject a waiting request without changing its order."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("BEGIN IMMEDIATE")
        request = conn.execute(
            "SELECT * FROM change_requests WHERE number = ?", (number,)
        ).fetchone()
        if request is None:
            return f"There is no request {number}."
        if request["status"] != "waiting":
            return f"Request {number} is already {request['status']}."
        conn.execute(
            "UPDATE change_requests SET status = ? WHERE number = ?",
            ("rejected", number),
        )
        conn.commit()
        return f"Request {number} rejected."
    finally:
        conn.close()
