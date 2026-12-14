import csv
from datetime import datetime, timedelta
from pathlib import Path
import random

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
TODAY = datetime(2026, 11, 27, 12, 0, 0)

RESERVED_PHONES = {"9876500011", "9876500022", "9876500033"}

SAMPLE_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", 798],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", 747],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", 540],
]

SAMPLE_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

FIRST_NAMES = [
    "Priya", "Arjun", "Kavya", "Vikram", "Sneha", "Karthik", "Ananya", "Rohan",
    "Divya", "Siddharth", "Neha", "Aditya", "Pooja", "Nikhil", "Riya", "Varun",
    "Shruti", "Manish", "Tanvi", "Saurabh", "Isha", "Deepak", "Nandini", "Gaurav",
    "Aditi", "Rahul", "Swati", "Kunal", "Megha", "Pranav",
]
LAST_INITIALS = list("ABCDEFGHJKLMNPRSTV")

PINCODES = [
    "560034", "400050", "110017", "500081", "600042",
    "411001", "700019", "380015", "302001", "682011",
]

COURIERS = [
    ("Delhivery", "DL"),
    ("BlueDart", "BD"),
    ("DTDC", "DT"),
    ("Ecom Express", "EE"),
]

PRODUCTS = [
    ("Cold Brew 6-pack", 540),
    ("Hazelnut Cold Brew 6-pack", 599),
    ("Beans 250g", 399),
    ("Instant Coffee", 249),
]

TICKET_MESSAGES_OPEN = [
    "Where is my order? It has been days.",
    "Tracking hasn't updated since last week, please check.",
    "Can you share the AWB number for my shipment?",
    "My package is delayed, need an urgent update.",
    "Haven't received my coffee yet, please help!",
    "Delivery partner didn't call and marked unreachable.",
    "Please expedite my order delivery.",
    "Still waiting for my cold brew pack.",
]

TICKET_MESSAGES_CLOSED = [
    "Thanks, got my order today!",
    "Received the package in good condition.",
    "Issue resolved, thank you for the quick support.",
    "Got my refund, appreciate the help.",
]


def main() -> None:
    rng = random.Random(42)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Generate ~250 synthetic customers
    customers = []
    used_phones = set(RESERVED_PHONES)
    while len(customers) < 250:
        phone = f"9{rng.randint(100000000, 999999999)}"
        if phone in used_phones:
            continue
        used_phones.add(phone)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        pincode = rng.choice(PINCODES)
        customers.append((phone, name, pincode))

    orders = list(SAMPLE_ORDERS)

    # First 50 generated orders: strictly delayed shipped (8 to 20 days before 2026-11-27)
    for idx in range(996):
        order_id = f"DB{10235 + idx}"
        phone, name, pincode = rng.choice(customers)
        if idx < 50:
            status = "shipped"
            days_ago = rng.randint(8, 20)
        else:
            status = rng.choices(
                ["delivered", "shipped", "packed", "returned"],
                weights=[0.50, 0.25, 0.18, 0.07],
                k=1,
            )[0]
            days_ago = rng.randint(0, 7) if status in ("shipped", "packed") else rng.randint(2, 22)

        dt = TODAY - timedelta(days=days_ago, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        created_at = dt.strftime("%Y-%m-%dT%H:%M:%S")

        if status == "packed":
            courier, awb = "", ""
        else:
            courier_name, prefix = rng.choice(COURIERS)
            courier = courier_name
            awb = f"{prefix}{100000 + idx * 7 + rng.randint(1, 6)}"

        prod_name, prod_price = rng.choice(PRODUCTS)
        qty = rng.randint(1, 3)
        items = f"{prod_name} x{qty}"
        total = prod_price * qty

        orders.append([order_id, phone, name, created_at, status, courier, awb, pincode, items, total])

    orders_path = DATA_DIR / "orders.csv"
    with orders_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb", "pincode", "items", "total"])
        writer.writerows(orders)

    # Generate 58 more tickets (total 60)
    # Ensure at least 8 customers have 2 or 3 open tickets
    tickets = list(SAMPLE_TICKETS)
    ticket_idx = 503
    multi_customers = rng.sample(customers, 10)
    for idx, (phone, _, _) in enumerate(multi_customers):
        count = 3 if idx < 3 else 2
        for j in range(count):
            dt = TODAY - timedelta(days=rng.randint(0, 3), hours=rng.randint(1, 18), minutes=rng.randint(0, 59))
            tickets.append([
                f"T{ticket_idx}",
                phone,
                dt.strftime("%Y-%m-%dT%H:%M:%S"),
                rng.choice(["whatsapp", "email", "chat"]),
                rng.choice(TICKET_MESSAGES_OPEN),
                "open",
            ])
            ticket_idx += 1

    # Fill remaining tickets up to 60 total (~38 open, ~22 closed overall)
    remaining_needed = 60 - len(tickets)
    open_so_far = sum(1 for t in tickets if t[5] == "open")
    target_open = 38
    for i in range(remaining_needed):
        phone, _, _ = rng.choice([c for c in customers if c not in multi_customers])
        is_open = open_so_far < target_open
        if is_open:
            open_so_far += 1
            status = "open"
            msg = rng.choice(TICKET_MESSAGES_OPEN)
        else:
            status = "closed"
            msg = rng.choice(TICKET_MESSAGES_CLOSED)

        dt = TODAY - timedelta(days=rng.randint(0, 5), hours=rng.randint(1, 20), minutes=rng.randint(0, 59))
        tickets.append([
            f"T{ticket_idx}",
            phone,
            dt.strftime("%Y-%m-%dT%H:%M:%S"),
            rng.choice(["whatsapp", "email", "chat"]),
            msg,
            status,
        ])
        ticket_idx += 1

    tickets_path = DATA_DIR / "tickets.csv"
    with tickets_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ticket_id", "customer_phone", "created_at", "channel", "message", "status"])
        writer.writerows(tickets)

    print(f"Generated {len(orders)} orders -> {orders_path}")
    print(f"Generated {len(tickets)} tickets -> {tickets_path}")


if __name__ == "__main__":
    main()
