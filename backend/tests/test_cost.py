from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy.cost import calculate_cost


def test_calculate_cost_exact_math():
    # llama-3.1-8b-instant: input 0.05/1M, output 0.08/1M
    res = calculate_cost("llama-3.1-8b-instant", input_tokens=1_000_000, output_tokens=500_000)
    # 1M * 0.05 + 0.5M * 0.08 = 0.05 + 0.04 = 0.09 USD
    assert res["cost_usd"] == 0.09
    assert res["cost_inr"] == round(0.09 * res["usd_inr_rate"], 6)


def test_calculate_cost_zero_tokens():
    res = calculate_cost("llama-3.3-70b-versatile", input_tokens=0, output_tokens=0)
    assert res["cost_usd"] == 0.0
    assert res["cost_inr"] == 0.0


def test_calculate_cost_unknown_model_fallback():
    res = calculate_cost("nonexistent-model-xyz", input_tokens=1000, output_tokens=500)
    assert res["cost_usd"] == 0.0
    assert res["cost_inr"] == 0.0
    assert res["input_price_per_1m"] == 0.0
    assert res["output_price_per_1m"] == 0.0
