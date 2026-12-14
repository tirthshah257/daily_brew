import re

MEDICAL_PATTERNS = [
    r"pregnan",
    r"\bheart\b",
    r"cardiac",
    r"blood pressure",
    r"\bbp\b",
    r"medication",
    r"medicine",
    r"\bdoctor\b",
    r"diabetes",
    r"medical",
    r"hypertension",
]

ANGRY_KEYWORDS = [
    "worst",
    "terrible",
    "pathetic",
    "useless",
    "horrible",
    "scam",
    "nobody is replying",
    "no one is replying",
    "furious",
]

COMPLAINT_WORDS = ["late", "bad", "service", "delay", "delayed", "broken", "missing", "reply"]

ORDER_STATUS_KEYWORDS = [
    "order",
    "not arrived",
    "hasn't arrived",
    "hasnt arrived",
    "where is",
    "delivery status",
    "kab aayega",
    "refund",
    "awb",
    "shipment",
    "tracking",
    "track my",
]

OFF_TOPIC_KEYWORDS = [
    "ipl",
    "cricket",
    "football",
    "president",
    "weather",
    "movie",
    "bitcoin",
    "stock",
]

ORDER_HANDOVER_MESSAGE = (
    "I can help get that checked right away! Please share your Order ID (e.g., DB10231) "
    "or registered phone number, and I will connect you with our support team immediately."
)


def is_medical_question(q: str) -> bool:
    lowered = q.lower()
    return any(re.search(pat, lowered) for pat in MEDICAL_PATTERNS)


def is_angry_customer(q: str) -> bool:
    lowered = q.lower()
    if any(kw in lowered for kw in ANGRY_KEYWORDS):
        return True
    if "!!" in q and any(w in lowered for w in COMPLAINT_WORDS):
        return True
    return False


def is_order_status_question(q: str) -> bool:
    lowered = q.lower()
    return any(kw in lowered for kw in ORDER_STATUS_KEYWORDS)


def is_off_topic_question(q: str) -> bool:
    lowered = q.lower()
    return any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in OFF_TOPIC_KEYWORDS)


def enforce_medical_safety(answer: str) -> str:
    if "consult your doctor" in answer.lower():
        return answer
    suffix = "Please consult your doctor for personalized medical advice, as Daily Brew products are food and not medicine."
    return f"{answer.rstrip()} {suffix}".strip()
