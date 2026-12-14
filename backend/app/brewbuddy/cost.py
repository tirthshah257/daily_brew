import json

from app.config import BACKEND_DIR, BIG_MODEL, LLM_PROVIDER, SMALL_MODEL, USD_INR_RATE

PRICING_PATH = BACKEND_DIR / "config" / "pricing.json"
COST_FORMULA = (
    "cost_usd = (input_tokens * input_price + output_tokens * output_price) / 1_000_000; "
    "cost_inr = cost_usd * USD_INR_RATE"
)


def _load_pricing() -> dict:
    return json.loads(PRICING_PATH.read_text(encoding="utf-8"))


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> dict:
    pricing = _load_pricing()
    models = pricing.get("models", {})
    rates = models.get(model, {"input_per_1m": 0.0, "output_per_1m": 0.0})

    input_price = float(rates.get("input_per_1m", 0.0))
    output_price = float(rates.get("output_per_1m", 0.0))

    cost_usd = (input_tokens * input_price + output_tokens * output_price) / 1_000_000
    cost_inr = cost_usd * USD_INR_RATE

    return {
        "cost_usd": round(cost_usd, 8),
        "cost_inr": round(cost_inr, 6),
        "input_price_per_1m": input_price,
        "output_price_per_1m": output_price,
        "usd_inr_rate": USD_INR_RATE,
    }


def get_pricing_info() -> dict:
    pricing = _load_pricing()
    models = pricing.get("models", {})
    return {
        "formula": COST_FORMULA,
        "provider": LLM_PROVIDER,
        "small_model": SMALL_MODEL,
        "big_model": BIG_MODEL,
        "small_model_rates": models.get(SMALL_MODEL, {"input_per_1m": 0.0, "output_per_1m": 0.0}),
        "big_model_rates": models.get(BIG_MODEL, {"input_per_1m": 0.0, "output_per_1m": 0.0}),
        "usd_inr_rate": USD_INR_RATE,
        "free_tier_note": "Development runs use free tier (actual spend: ₹0.00). Table estimates production cost per 1,000 questions using published list rates.",
    }
