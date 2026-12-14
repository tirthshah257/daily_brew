from datetime import date, datetime
import sqlite3


def days_since_order(created_at: str, today: date) -> int:
    order_date = datetime.fromisoformat(created_at).date()
    return (today - order_date).days


def is_order_delayed(status: str, created_at: str, today: date) -> bool:
    return status == "shipped" and days_since_order(created_at, today) > 7


def enrich_order_row(row: sqlite3.Row, today: date) -> dict:
    order = dict(row)
    order["days_since_order"] = days_since_order(order["created_at"], today)
    order["is_delayed"] = is_order_delayed(order["status"], order["created_at"], today)
    return order


def get_delayed_orders(conn: sqlite3.Connection, today: date) -> list[dict]:
    rows = conn.execute(
        """
        SELECT * FROM orders
        WHERE status = 'shipped'
        ORDER BY created_at ASC
        """
    ).fetchall()
    return [
        enriched
        for row in rows
        if (enriched := enrich_order_row(row, today))["is_delayed"]
    ]


def get_multi_ticket_customers(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT t.customer_phone,
               COUNT(*) AS open_ticket_count,
               GROUP_CONCAT(t.ticket_id) AS ticket_ids,
               (
                   SELECT o.customer_name
                   FROM orders o
                   WHERE o.customer_phone = t.customer_phone
                   ORDER BY o.created_at DESC
                   LIMIT 1
               ) AS customer_name
        FROM tickets t
        WHERE t.status = 'open'
        GROUP BY t.customer_phone
        HAVING COUNT(*) > 1
        ORDER BY open_ticket_count DESC, t.customer_phone ASC
        """
    ).fetchall()

    results = []
    for row in rows:
        ids = row["ticket_ids"].split(",") if row["ticket_ids"] else []
        results.append(
            {
                "customer_phone": row["customer_phone"],
                "customer_name": row["customer_name"],
                "open_ticket_count": row["open_ticket_count"],
                "ticket_ids": ids,
            }
        )
    return results
