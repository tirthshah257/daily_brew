from datetime import date
from pathlib import Path
import sqlite3
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db import get_connection, init_db
from app.support.flags import get_multi_ticket_customers, is_order_delayed
from app.support.replies import build_suggested_reply

TODAY = date(2026, 11, 27)


def test_is_order_delayed_rules():
    # Shipped 9 days ago -> delayed
    assert is_order_delayed("shipped", "2026-11-18T10:00:00", TODAY) is True
    # Shipped 5 days ago -> not delayed
    assert is_order_delayed("shipped", "2026-11-22T10:00:00", TODAY) is False
    # Delivered 15 days ago -> not delayed
    assert is_order_delayed("delivered", "2026-11-12T10:00:00", TODAY) is False
    # Exactly 7 days ago -> not delayed (must be > 7)
    assert is_order_delayed("shipped", "2026-11-20T10:00:00", TODAY) is False


def test_multi_ticket_customers_only_counts_open(tmp_path: Path):
    db_file = tmp_path / "test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        with conn:
            conn.execute(
                "INSERT INTO orders VALUES ('DB1', '9000000001', 'Cust One', '2026-11-20T10:00:00', 'packed', '', '', '560034', 'Beans x1', 399)"
            )
            conn.execute(
                "INSERT INTO orders VALUES ('DB2', '9000000002', 'Cust Two', '2026-11-20T10:00:00', 'packed', '', '', '560034', 'Beans x1', 399)"
            )
            # Cust One: 2 open tickets -> should appear
            conn.execute("INSERT INTO tickets VALUES ('T1', '9000000001', '2026-11-25T10:00:00', 'whatsapp', 'hi', 'open', '')")
            conn.execute("INSERT INTO tickets VALUES ('T2', '9000000001', '2026-11-26T10:00:00', 'email', 'hi2', 'open', '')")
            # Cust Two: 1 open + 1 closed -> should NOT appear
            conn.execute("INSERT INTO tickets VALUES ('T3', '9000000002', '2026-11-25T10:00:00', 'whatsapp', 'hi', 'open', '')")
            conn.execute("INSERT INTO tickets VALUES ('T4', '9000000002', '2026-11-26T10:00:00', 'email', 'hi2', 'closed', '')")

        multi = get_multi_ticket_customers(conn)
        assert len(multi) == 1
        assert multi[0]["customer_phone"] == "9000000001"
        assert multi[0]["open_ticket_count"] == 2
        assert set(multi[0]["ticket_ids"]) == {"T1", "T2"}
    finally:
        conn.close()


def test_sample_ticket_suggested_replies():
    conn = get_connection()
    try:
        # T501 -> Asha R -> latest order DB10233 (packed)
        asha_latest = conn.execute(
            "SELECT * FROM orders WHERE customer_phone = '9876500011' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        assert asha_latest["order_id"] == "DB10233"
        assert asha_latest["status"] == "packed"
        reply_501 = build_suggested_reply("Asha R", dict(asha_latest), TODAY).lower()
        assert "db10233" in reply_501
        assert "packed" in reply_501 or "ship" in reply_501

        # T502 -> Meera S -> latest order DB10234 (returned)
        meera_latest = conn.execute(
            "SELECT * FROM orders WHERE customer_phone = '9876500033' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        assert meera_latest["order_id"] == "DB10234"
        assert meera_latest["status"] == "returned"
        reply_502 = build_suggested_reply("Meera S", dict(meera_latest), TODAY).lower()
        assert "db10234" in reply_502
        assert "returned" in reply_502
        assert "refund" in reply_502
        assert "reshipment" in reply_502
    finally:
        conn.close()
