import csv
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db import get_connection, init_db

DATA_DIR = BACKEND_DIR / "data"


def main() -> None:
    init_db()
    conn = get_connection()
    try:
        orders_path = DATA_DIR / "orders.csv"
        tickets_path = DATA_DIR / "tickets.csv"

        with orders_path.open("r", encoding="utf-8") as f:
            order_rows = list(csv.DictReader(f))

        with tickets_path.open("r", encoding="utf-8") as f:
            ticket_rows = list(csv.DictReader(f))

        with conn:
            conn.execute("DELETE FROM orders")
            conn.execute("DELETE FROM tickets")
            conn.executemany(
                """
                INSERT INTO orders (order_id, customer_phone, customer_name, created_at, status, courier, awb, pincode, items, total)
                VALUES (:order_id, :customer_phone, :customer_name, :created_at, :status, :courier, :awb, :pincode, :items, :total)
                """,
                [
                    {
                        **row,
                        "total": float(row["total"]),
                    }
                    for row in order_rows
                ],
            )
            conn.executemany(
                """
                INSERT INTO tickets (ticket_id, customer_phone, created_at, channel, message, status, reply_draft)
                VALUES (:ticket_id, :customer_phone, :created_at, :channel, :message, :status, '')
                """,
                ticket_rows,
            )

        print(f"Seeded {len(order_rows)} orders and {len(ticket_rows)} tickets into dailybrew.db")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
