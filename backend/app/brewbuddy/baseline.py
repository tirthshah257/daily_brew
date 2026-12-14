import time

from app.brewbuddy.cost import calculate_cost
from app.brewbuddy.kb_loader import load_kb_text
from app.brewbuddy.llm import call_llm
from app.config import BIG_MODEL

SYSTEM_PROMPT = (
    "You are Brew Buddy, the friendly assistant for Daily Brew coffee. "
    "Answer ONLY using the knowledge base below. If the answer is not in it, "
    "say you are not sure and offer to connect the customer to the support team. "
    "Never give medical advice. KNOWLEDGE BASE: {kb}"
)


def load_kb() -> str:
    return load_kb_text("IN")


def answer(question: str) -> dict:
    start = time.perf_counter()
    kb = load_kb()
    system = SYSTEM_PROMPT.format(kb=kb)
    reply, input_tokens, output_tokens = call_llm(system, question, model=BIG_MODEL)
    latency_s = round(time.perf_counter() - start, 3)
    cost = calculate_cost(BIG_MODEL, input_tokens, output_tokens)

    return {
        "question": question,
        "answer": reply,
        "route_used": "baseline",
        "retrieved_ids": [],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_s": latency_s,
        "cost_inr": cost["cost_inr"],
    }
