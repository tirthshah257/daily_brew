from datetime import date
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db import get_connection
from app.support.search import detect_query_type, search_orders

TODAY = date(2026, 11, 27)


def test_detect_query_type():
    assert detect_query_type("DB10231") == "order_id"
    assert detect_query_type("db10231") == "order_id"
    assert detect_query_type("9876500011") == "phone"
    assert detect_query_type("+91 98765-00011") == "phone"
    assert detect_query_type("DL883201") == "awb"


def test_search_by_phone_returns_newest_first():
    conn = get_connection()
    try:
        res = search_orders(conn, "9876500011", TODAY)
        assert res["customer_phone"] == "9876500011"
        assert res["customer_name"] == "Asha R"
        ids = [o["order_id"] for o in res["orders"]]
        assert ids == ["DB10233", "DB10231"]
    finally:
        conn.close()


def test_search_by_order_id_and_awb_resolve_all_customer_orders():
    conn = get_connection()
    try:
        res_id = search_orders(conn, "DB10231", TODAY)
        res_awb = search_orders(conn, "DL883201", TODAY)
        assert [o["order_id"] for o in res_id["orders"]] == ["DB10233", "DB10231"]
        assert [o["order_id"] for o in res_awb["orders"]] == ["DB10233", "DB10231"]
    finally:
        conn.close()


def test_search_unknown_returns_empty():
    conn = get_connection()
    try:
        res = search_orders(conn, "DB9999999", TODAY)
        assert res["orders"] == []
        assert res["customer_phone"] is None
    finally:
        conn.close()
