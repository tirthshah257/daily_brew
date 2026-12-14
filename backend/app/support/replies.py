from datetime import date

from app.support.flags import is_order_delayed


def build_suggested_reply(customer_name: str | None, order: dict | None, today: date) -> str:
    greeting = f"Hi {customer_name}," if customer_name else "Hi there,"

    if not order:
        return (
            f"{greeting} thanks for reaching out to Daily Brew! "
            "Could you please share your Order ID (e.g., DB10231) or registered 10-digit phone number "
            "so we can check your order status right away?"
        )

    order_id = order["order_id"]
    status = order["status"]
    courier = order.get("courier") or "our courier partner"
    awb = order.get("awb") or "pending"
    pincode = order.get("pincode", "")

    if status == "packed":
        return (
            f"{greeting} your order {order_id} is packed and ready to ship within 1-2 business days. "
            f"Delivery to pincode {pincode} typically takes 3-7 business days once dispatched. "
            "We will share your tracking AWB as soon as it is picked up!"
        )

    if status == "shipped":
        delayed = order.get("is_delayed")
        if delayed is None:
            delayed = is_order_delayed(status, order["created_at"], today)

        if delayed:
            return (
                f"{greeting} we sincerely apologize for the delay on your order {order_id} "
                f"(shipped via {courier}, AWB {awb}), which has been in transit for over 7 days. "
                f"We have raised a priority escalation with {courier} and will update you shortly."
            )
        return (
            f"{greeting} your order {order_id} has been shipped via {courier} (AWB: {awb}). "
            "Standard delivery takes 3-7 business days. Thank you for your patience!"
        )

    if status == "delivered":
        return (
            f"{greeting} your order {order_id} (shipped via {courier}, AWB: {awb}) is marked as delivered. "
            "Could you please check with your building security or neighbours? "
            "If it is still missing, reply here and we will raise a proof-of-delivery check right away."
        )

    if status == "returned":
        return (
            f"{greeting} your order {order_id} (via {courier}, AWB: {awb}) was returned to our warehouse. "
            "We sincerely apologize for the inconvenience! Would you prefer an instant refund "
            "(processed in 5-7 business days) or a free reshipment once you confirm your delivery address?"
        )

    return (
        f"{greeting} we are checking your order {order_id} (current status: {status}) "
        "and our support team will follow up shortly."
    )
