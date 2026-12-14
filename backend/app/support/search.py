from datetime import date
import re
import sqlite3
from typing import Literal

from app.support.flags import enrich_order_row


def _normalize_phone(raw: str) -> str:
    cleaned = re.sub(r"[\s\-]+", "", raw.strip())
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    return cleaned


def detect_query_type(q: str) -> Literal["order_id", "phone", "awb"]:
    raw = q.strip()
    if raw.upper().startswith("DB"):
        return "order_id"
    phone_candidate = _normalize_phone(raw)
    if re.fullmatch(r"\d{10}", phone_candidate):
        return "phone"
    return "awb"


def _resolve_customer_phone(conn: sqlite3.Connection, q: str, detected_type: str) -> str | None:
    raw = q.strip()
    phone_candidate = _normalize_phone(raw)

    def _by_order_id() -> str | None:
        row = conn.execute(
            "SELECT customer_phone FROM orders WHERE UPPER(order_id) = UPPER(?) LIMIT 1",
            (raw,),
        ).fetchone()
        return row["customer_phone"] if row else None

    def _by_phone() -> str | None:
        row = conn.execute(
            "SELECT customer_phone FROM orders WHERE customer_phone = ? LIMIT 1",
            (phone_candidate,),
        ).fetchone()
        return row["customer_phone"] if row else None

    def _by_awb() -> str | None:
        row = conn.execute(
            "SELECT customer_phone FROM orders WHERE UPPER(awb) = UPPER(?) LIMIT 1",
            (raw,),
        ).fetchone()
        return row["customer_phone"] if row else None

    lookup_order = {
        "order_id": [_by_order_id, _by_awb, _by_phone],
        "phone": [_by_phone, _by_order_id, _by_awb],
        "awb": [_by_awb, _by_order_id, _by_phone],
    }[detected_type]

    for fn in lookup_order:
        phone = fn()
        if phone:
            return phone
    return None


def search_orders(conn: sqlite3.Connection, q: str, today: date) -> dict:
    detected_type = detect_query_type(q)
    customer_phone = _resolve_customer_phone(conn, q, detected_type)

    if not customer_phone:
        return {
            "query": q.strip(),
            "detected_type": detected_type,
            "customer_phone": None,
            "customer_name": None,
            "open_ticket_count": 0,
            "is_multi_ticket": False,
            "orders": [],
        }

    order_rows = conn.execute(
        """
        SELECT * FROM orders
        WHERE customer_phone = ?
        ORDER BY created_at DESC
        """,
        (customer_phone,),
    ).fetchall()

    orders = [enrich_order_row(row, today) for row in order_rows]
    customer_name = orders[0]["customer_name"] if orders else None

    ticket_row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM tickets WHERE customer_phone = ? AND status = 'open'",
        (customer_phone,),
    ).fetchone()
    open_ticket_count = int(ticket_row["cnt"]) if ticket_row else 0

    return {
        "query": q.strip(),
        "detected_type": detected_type,
        "customer_phone": customer_phone,
        "customer_name": customer_name,
        "open_ticket_count": open_ticket_count,
        "is_multi_ticket": open_ticket_count > 1,
        "orders": orders,
    }
