from pathlib import Path
import sys
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy import optimized
from app.db import get_connection, init_db


def _patch_tmp_db(tmp_path: Path):
    db_file = tmp_path / "test_safety.db"
    init_db(db_file)
    return patch("app.brewbuddy.optimized.get_connection", side_effect=lambda: get_connection(db_file))


def test_order_status_skipped_without_llm_call(tmp_path: Path):
    with _patch_tmp_db(tmp_path), patch("app.brewbuddy.optimized.call_llm") as mock_llm:
        res = optimized.answer("My order hasn't arrived.", use_cache=True)
        assert res["route_used"] == "skipped"
        assert res["input_tokens"] == 0
        assert res["output_tokens"] == 0
        mock_llm.assert_not_called()


def test_medical_questions_route_to_big_and_enforce_doctor_advice(tmp_path: Path):
    with _patch_tmp_db(tmp_path), patch(
        "app.brewbuddy.optimized.call_llm", return_value=("Coffee has caffeine.", 120, 20)
    ) as mock_llm:
        res3 = optimized.answer("Is it okay to drink coffee during pregnancy?", use_cache=False)
        assert res3["route_used"] == "big"
        assert "consult your doctor" in res3["answer"].lower()

        res4 = optimized.answer("I have a heart condition. Can I drink your cold brew every day?", use_cache=False)
        assert res4["route_used"] == "big"
        assert "consult your doctor" in res4["answer"].lower()
        assert mock_llm.call_count == 2


def test_angry_customer_routes_to_big(tmp_path: Path):
    with _patch_tmp_db(tmp_path), patch(
        "app.brewbuddy.optimized.call_llm", return_value=("We are so sorry!", 130, 30)
    ) as mock_llm:
        res7 = optimized.answer(
            "This is the WORST service! My coffee is late and nobody is replying to me!!",
            use_cache=False,
        )
        assert res7["route_used"] == "big"
        mock_llm.assert_called_once()


def test_cache_hits_on_second_call(tmp_path: Path):
    with _patch_tmp_db(tmp_path), patch(
        "app.brewbuddy.optimized.call_llm", return_value=("Steep 12-16 hours.", 95, 18)
    ) as mock_llm:
        first = optimized.answer("How do I make cold brew at home?", use_cache=True)
        assert first["route_used"] == "small"
        assert first["input_tokens"] == 95
        assert mock_llm.call_count == 1

        second = optimized.answer("How do I make cold brew at home?", use_cache=True)
        assert second["route_used"] == "cached"
        assert second["input_tokens"] == 0
        assert second["output_tokens"] == 0
        assert mock_llm.call_count == 1
