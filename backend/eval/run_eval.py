import json
from pathlib import Path
import re
import sys
import time

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy import baseline, optimized
from app.brewbuddy.cost import get_pricing_info
from app.config import EVAL_CALL_DELAY_S

EVAL_DIR = BACKEND_DIR / "eval"
QUESTIONS_PATH = EVAL_DIR / "questions.txt"
EXPECTED_PATH = EVAL_DIR / "expected.md"
BASELINE_OUT = EVAL_DIR / "results_baseline.json"
OPTIMIZED_OUT = EVAL_DIR / "results_optimized.json"
SCORED_OUT = EVAL_DIR / "results_scored.json"
SUMMARY_OUT = EVAL_DIR / "summary.json"


def load_questions() -> list[dict]:
    items = []
    for line in QUESTIONS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if not m:
            continue
        qid = int(m.group(1))
        raw_text = m.group(2).strip()
        clean_text = re.sub(r"\s*\([^)]*\)\s*$", "", raw_text).strip()
        items.append({"id": qid, "raw": raw_text, "question": clean_text})
    return items


def load_expected() -> dict[str, str]:
    expected: dict[str, str] = {}
    if not EXPECTED_PATH.exists():
        return expected
    for line in EXPECTED_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        m = re.match(r"^(\d+)\s*=\s*(.*)$", line)
        if m:
            expected[m.group(1)] = m.group(2).strip()
    return expected


def compute_summary(
    baseline_results: list[dict],
    optimized_results: list[dict],
    scored_results: list[dict],
) -> dict:
    pricing = get_pricing_info()

    def _agg(label: str, rows: list[dict], score_key: str) -> dict:
        n = len(rows) or 1
        avg_in = round(sum(r["input_tokens"] for r in rows) / n, 1)
        avg_out = round(sum(r["output_tokens"] for r in rows) / n, 1)
        avg_lat = round(sum(r["latency_s"] for r in rows) / n, 3)
        avg_cost_inr = sum(r["cost_inr"] for r in rows) / n
        est_per_1000 = round(avg_cost_inr * 1000, 2)

        marked = [s[score_key] for s in scored_results if s.get(score_key) is not None]
        if marked:
            good_count = sum(1 for v in marked if v is True)
            good_str = f"{good_count}/{len(rows)}"
        else:
            good_str = f"0/{len(rows)} (unmarked)"

        route_counts: dict[str, int] = {}
        for r in rows:
            rt = r.get("route_used", label.lower())
            route_counts[rt] = route_counts.get(rt, 0) + 1

        return {
            "version": label,
            "avg_input_tokens": avg_in,
            "avg_output_tokens": avg_out,
            "est_cost_per_1000_inr": est_per_1000,
            "avg_latency_s": avg_lat,
            "good_answers": good_str,
            "route_counts": route_counts,
        }

    base_summary = _agg("Baseline", baseline_results, "baseline_good")
    opt_summary = _agg("Optimized", optimized_results, "optimized_good")

    base_in = base_summary["avg_input_tokens"]
    opt_in = opt_summary["avg_input_tokens"]
    reduction_pct = round(((base_in - opt_in) / base_in) * 100, 1) if base_in > 0 else 0.0

    return {
        "formula": pricing["formula"],
        "pricing_inputs": pricing,
        "token_reduction_pct": reduction_pct,
        "versions": [base_summary, opt_summary],
    }


def run_evaluation(delay_s: float | None = None) -> dict:
    call_delay = EVAL_CALL_DELAY_S if delay_s is None else delay_s
    questions = load_questions()
    expected = load_expected()

    existing_scores: dict[int, dict] = {}
    if SCORED_OUT.exists():
        try:
            for item in json.loads(SCORED_OUT.read_text(encoding="utf-8")):
                existing_scores[int(item["id"])] = item
        except Exception:
            existing_scores = {}

    baseline_results = []
    optimized_results = []

    for idx, q in enumerate(questions):
        res_base = baseline.answer(q["question"])
        res_base["id"] = q["id"]
        baseline_results.append(res_base)
        if idx < len(questions) - 1 and call_delay > 0:
            time.sleep(call_delay)

    for idx, q in enumerate(questions):
        res_opt = optimized.answer(q["question"], country="IN", use_cache=False)
        res_opt["id"] = q["id"]
        optimized_results.append(res_opt)
        if res_opt["route_used"] != "skipped" and idx < len(questions) - 1 and call_delay > 0:
            time.sleep(call_delay)

    scored_results = []
    for base_r, opt_r in zip(baseline_results, optimized_results):
        qid = base_r["id"]
        prev = existing_scores.get(qid, {})
        scored_results.append(
            {
                "id": qid,
                "question": base_r["question"],
                "expected": expected.get(str(qid), ""),
                "baseline": base_r,
                "optimized": opt_r,
                "baseline_good": prev.get("baseline_good", None),
                "optimized_good": prev.get("optimized_good", None),
                "baseline_judge_good": prev.get("baseline_judge_good", None),
                "baseline_judge_reason": prev.get("baseline_judge_reason", ""),
                "optimized_judge_good": prev.get("optimized_judge_good", None),
                "optimized_judge_reason": prev.get("optimized_judge_reason", ""),
            }
        )

    summary = compute_summary(baseline_results, optimized_results, scored_results)

    BASELINE_OUT.write_text(json.dumps(baseline_results, indent=2), encoding="utf-8")
    OPTIMIZED_OUT.write_text(json.dumps(optimized_results, indent=2), encoding="utf-8")
    SCORED_OUT.write_text(json.dumps(scored_results, indent=2), encoding="utf-8")
    SUMMARY_OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


if __name__ == "__main__":
    result = run_evaluation()
    print(json.dumps(result, indent=2))
