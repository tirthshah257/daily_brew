from typing import Literal
from fastapi import APIRouter, HTTPException, Query

from app.config import TODAY_OVERRIDE
from app.db import get_connection
from app.schemas import TicketDraftUpdate, TicketsResponse
from app.support.flags import enrich_order_row
from app.support.replies import build_suggested_reply

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("", response_model=TicketsResponse)
def list_tickets(status: Literal["open", "closed", "all"] = Query(default="open")):
    conn = get_connection()
    try:
        if status == "all":
            rows = conn.execute(
                "SELECT * FROM tickets ORDER BY created_at DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()

        # Precompute open ticket counts per phone
        count_rows = conn.execute(
            "SELECT customer_phone, COUNT(*) AS cnt FROM tickets WHERE status = 'open' GROUP BY customer_phone"
        ).fetchall()
        open_counts = {r["customer_phone"]: int(r["cnt"]) for r in count_rows}

        tickets_out = []
        multi_phones = set()
        for row in rows:
            phone = row["customer_phone"]
            open_cnt = open_counts.get(phone, 0)
            is_multi = open_cnt > 1
            if is_multi:
                multi_phones.add(phone)

            latest_row = conn.execute(
                "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                (phone,),
            ).fetchone()

            latest_order = enrich_order_row(latest_row, TODAY_OVERRIDE) if latest_row else None
            customer_name = latest_order["customer_name"] if latest_order else None
            suggested = build_suggested_reply(customer_name, latest_order, TODAY_OVERRIDE)

            tickets_out.append(
                {
                    "ticket_id": row["ticket_id"],
                    "customer_phone": phone,
                    "customer_name": customer_name,
                    "created_at": row["created_at"],
                    "channel": row["channel"],
                    "message": row["message"],
                    "status": row["status"],
                    "reply_draft": row["reply_draft"] or "",
                    "suggested_reply": suggested,
                    "latest_order": latest_order,
                    "is_delayed": bool(latest_order and latest_order["is_delayed"]),
                    "open_ticket_count": open_cnt,
                    "is_multi_ticket": is_multi,
                }
            )

        return {
            "status": status,
            "count": len(tickets_out),
            "multi_ticket_customers_count": len(multi_phones),
            "tickets": tickets_out,
        }
    finally:
        conn.close()


@router.put("/{ticket_id}/draft")
def update_ticket_draft(ticket_id: str, payload: TicketDraftUpdate):
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT ticket_id FROM tickets WHERE ticket_id = ?",
            (ticket_id,),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")

        with conn:
            conn.execute(
                "UPDATE tickets SET reply_draft = ? WHERE ticket_id = ?",
                (payload.reply_draft, ticket_id),
            )
        return {"ticket_id": ticket_id, "reply_draft": payload.reply_draft, "saved": True}
    finally:
        conn.close()
