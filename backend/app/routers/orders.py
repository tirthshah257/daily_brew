from fastapi import APIRouter, HTTPException, Query

from app.config import TODAY_OVERRIDE
from app.db import get_connection
from app.schemas import DelayedOrdersResponse, MultiTicketResponse, OrderSearchResponse
from app.support.flags import get_delayed_orders, get_multi_ticket_customers
from app.support.search import search_orders

router = APIRouter(prefix="/api", tags=["orders"])


@router.get("/orders/search", response_model=OrderSearchResponse)
def search_orders_endpoint(q: str = Query(default="", description="Order ID, Phone, or AWB")):
    if not q.strip():
        raise HTTPException(status_code=400, detail="Query parameter 'q' cannot be empty.")

    conn = get_connection()
    try:
        return search_orders(conn, q, TODAY_OVERRIDE)
    finally:
        conn.close()


@router.get("/flags/delayed", response_model=DelayedOrdersResponse)
def delayed_orders_endpoint():
    conn = get_connection()
    try:
        orders = get_delayed_orders(conn, TODAY_OVERRIDE)
        return {
            "today": str(TODAY_OVERRIDE),
            "count": len(orders),
            "orders": orders,
        }
    finally:
        conn.close()


@router.get("/flags/multi-ticket", response_model=MultiTicketResponse)
def multi_ticket_endpoint():
    conn = get_connection()
    try:
        customers = get_multi_ticket_customers(conn)
        return {
            "count": len(customers),
            "customers": customers,
        }
    finally:
        conn.close()
