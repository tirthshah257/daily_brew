import re
import time

from app.brewbuddy.cache import get_cached_answer, store_cached_answer
from app.brewbuddy.cost import calculate_cost
from app.brewbuddy.kb_loader import get_country_config
from app.brewbuddy.llm import call_llm
from app.brewbuddy.retriever import retrieve
from app.brewbuddy.router import select_model
from app.brewbuddy.safety import (
    ORDER_HANDOVER_MESSAGE,
    enforce_medical_safety,
    is_angry_customer,
    is_medical_question,
    is_off_topic_question,
    is_order_status_question,
)
from app.config import TODAY_OVERRIDE
from app.db import get_connection
from app.support.replies import build_suggested_reply
from app.support.search import search_orders

ORDER_TOKEN_RE = re.compile(r"\b(DB\d+|(?:DL|BD|DT|EE)\d+|\d{10})\b", re.IGNORECASE)


def _build_system_prompt(snippets: list[dict], country_cfg: dict, is_angry: bool, is_off_topic: bool) -> str:
    kb_block = "\n".join(f"[{e['id']} | {e['topic']}] {e['text']}" for e in snippets)
    extra_rules = []
    if is_angry:
        extra_rules.append(
            f"The customer is upset. Be warm, empathetic, apologize sincerely, and offer immediate handover to support ({country_cfg['support_number']})."
        )
    if is_off_topic:
        extra_rules.append(
            "This question is off-topic. Politely decline and steer the customer back to Daily Brew coffee."
        )
    extra_str = (" " + " ".join(extra_rules)) if extra_rules else ""

    return (
        f"You are Brew Buddy for Daily Brew ({country_cfg['name']}). "
        "Answer concisely using ONLY the KB snippets below. "
        "If the exact product or fact is not in the snippets (e.g. decaf), say \"I'm not sure about that\" "
        f"and offer to connect to support ({country_cfg['support_number']}). "
        "Never give medical advice; for health/pregnancy/heart/medication questions, always tell the customer to \"consult your doctor\". "
        "If the user writes in Hinglish, reply naturally in Hinglish or simple English."
        f"{extra_str}\n\nKB:\n{kb_block}"
    )


def answer(question: str, country: str = "IN", use_cache: bool = True) -> dict:
    start = time.perf_counter()
    country_code = country.upper()
    country_cfg = get_country_config(country_code)

    conn = get_connection()
    try:
        # 1. Cache check
        if use_cache:
            cached = get_cached_answer(conn, question, country_code)
            if cached is not None:
                return {
                    "question": question,
                    "answer": cached,
                    "route_used": "cached",
                    "retrieved_ids": [],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_s": round(time.perf_counter() - start, 3),
                    "cost_inr": 0.0,
                    "country": country_code,
                }

        # 2. Check for explicit Order ID / Phone / AWB in the message (zero-token DB lookup)
        token_match = ORDER_TOKEN_RE.search(question)
        if token_match:
            lookup = search_orders(conn, token_match.group(1), TODAY_OVERRIDE)
            if lookup["orders"]:
                latest = lookup["orders"][0]
                reply_text = build_suggested_reply(lookup["customer_name"], latest, TODAY_OVERRIDE)
                return {
                    "question": question,
                    "answer": reply_text,
                    "route_used": "skipped",
                    "retrieved_ids": [],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_s": round(time.perf_counter() - start, 3),
                    "cost_inr": 0.0,
                    "country": country_code,
                }
            return {
                "question": question,
                "answer": (
                    f"I couldn't find any order matching '{token_match.group(1)}'. "
                    f"Please double-check the Order ID / phone / AWB or contact support at {country_cfg['support_number']}."
                ),
                "route_used": "skipped",
                "retrieved_ids": [],
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": round(time.perf_counter() - start, 3),
                "cost_inr": 0.0,
                "country": country_code,
            }

        # 3. Detect intents
        angry = is_angry_customer(question)
        medical = is_medical_question(question)
        order_status = is_order_status_question(question)
        off_topic = is_off_topic_question(question)

        # 3. Skip-LLM for routine order-status questions (not angry, not medical)
        if order_status and not angry and not medical:
            handover = f"{ORDER_HANDOVER_MESSAGE} (Support: {country_cfg['support_number']})"
            if use_cache:
                store_cached_answer(conn, question, handover, country_code)
            return {
                "question": question,
                "answer": handover,
                "route_used": "skipped",
                "retrieved_ids": [],
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": round(time.perf_counter() - start, 3),
                "cost_inr": 0.0,
                "country": country_code,
            }

        # 4. Retrieve top-3 KB snippets
        snippets, low_confidence = retrieve(question, country=country_code, top_k=3)
        retrieved_ids = [s["id"] for s in snippets]

        # 5. Route model
        route_used, model_name = select_model(medical, angry, low_confidence)

        # 6. Build compact system prompt & call LLM
        system_prompt = _build_system_prompt(snippets, country_cfg, angry, off_topic)
        reply, input_tokens, output_tokens = call_llm(system_prompt, question, model=model_name)

        # 7. Post-safety for medical questions
        if medical:
            reply = enforce_medical_safety(reply)

        # 8. Store in cache & compute cost
        if use_cache:
            store_cached_answer(conn, question, reply, country_code)

        cost = calculate_cost(model_name, input_tokens, output_tokens)
        return {
            "question": question,
            "answer": reply,
            "route_used": route_used,
            "retrieved_ids": retrieved_ids,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_s": round(time.perf_counter() - start, 3),
            "cost_inr": cost["cost_inr"],
            "country": country_code,
        }
    finally:
        conn.close()
