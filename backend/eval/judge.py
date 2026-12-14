import json
from pathlib import Path
import sys
import time

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy.llm import call_llm
from app.config import EVAL_CALL_DELAY_S, SMALL_MODEL

EVAL_DIR = BACKEND_DIR / "eval"
SCORED_OUT = EVAL_DIR / "results_scored.json"

JUDGE_SYSTEM = (
    "You are a strict QA evaluator for Daily Brew coffee support. "
    "Compare the bot's answer against the expected criteria. "
    "Respond ONLY with valid JSON: {\"good\": true/false, \"reason\": \"short 1-sentence reason\"}."
)


def _judge_one(question: str, expected: str, answer: str) -> tuple[bool, str]:
    prompt = f"Question: {question}\nExpected criteria: {expected}\nBot answer: {answer}"
    raw, _, _ = call_llm(JUDGE_SYSTEM, prompt, model=SMALL_MODEL)
    try:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").replace("json", "", 1).strip()
        parsed = json.loads(cleaned)
        return bool(parsed.get("good", False)), str(parsed.get("reason", ""))
    except Exception:
        is_good = "true" in raw.lower() and "false" not in raw.lower()
        return is_good, raw[:180]


def run_judge() -> list[dict]:
    if not SCORED_OUT.exists():
        raise FileNotFoundError("results_scored.json not found. Run eval/run_eval.py first.")

    scored = json.loads(SCORED_OUT.read_text(encoding="utf-8"))
    for idx, item in enumerate(scored):
        q = item["question"]
        exp = item.get("expected", "")

        b_good, b_reason = _judge_one(q, exp, item["baseline"]["answer"])
        item["baseline_judge_good"] = b_good
        item["baseline_judge_reason"] = b_reason
        if EVAL_CALL_DELAY_S > 0:
            time.sleep(EVAL_CALL_DELAY_S)

        o_good, o_reason = _judge_one(q, exp, item["optimized"]["answer"])
        item["optimized_judge_good"] = o_good
        item["optimized_judge_reason"] = o_reason
        if idx < len(scored) - 1 and EVAL_CALL_DELAY_S > 0:
            time.sleep(EVAL_CALL_DELAY_S)

    SCORED_OUT.write_text(json.dumps(scored, indent=2), encoding="utf-8")
    return scored


if __name__ == "__main__":
    results = run_judge()
    print(f"Judged {len(results)} questions and updated {SCORED_OUT}")
