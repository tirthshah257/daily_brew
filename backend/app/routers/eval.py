import json
from fastapi import APIRouter, HTTPException

from app.schemas import EvalScoreRequest, EvalSummaryResponse
from eval.run_eval import (
    BASELINE_OUT,
    OPTIMIZED_OUT,
    SCORED_OUT,
    SUMMARY_OUT,
    compute_summary,
    load_expected,
    run_evaluation,
)

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/run")
def run_eval_endpoint():
    try:
        summary = run_evaluation()
        return {"status": "ok", "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/summary", response_model=EvalSummaryResponse)
def get_eval_summary():
    expected = load_expected()
    if not SUMMARY_OUT.exists() or not SCORED_OUT.exists():
        return {
            "has_results": False,
            "summary": None,
            "results_scored": [],
            "expected": expected,
        }

    summary = json.loads(SUMMARY_OUT.read_text(encoding="utf-8"))
    results_scored = json.loads(SCORED_OUT.read_text(encoding="utf-8"))
    return {
        "has_results": True,
        "summary": summary,
        "results_scored": results_scored,
        "expected": expected,
    }


@router.patch("/score")
def update_eval_score(payload: EvalScoreRequest):
    if not SCORED_OUT.exists() or not BASELINE_OUT.exists() or not OPTIMIZED_OUT.exists():
        raise HTTPException(status_code=404, detail="Evaluation results not found. Run evaluation first.")

    scored = json.loads(SCORED_OUT.read_text(encoding="utf-8"))
    baseline_results = json.loads(BASELINE_OUT.read_text(encoding="utf-8"))
    optimized_results = json.loads(OPTIMIZED_OUT.read_text(encoding="utf-8"))

    target = next((item for item in scored if int(item["id"]) == payload.question_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Question {payload.question_id} not found.")

    field = "baseline_good" if payload.version == "baseline" else "optimized_good"
    target[field] = payload.good

    summary = compute_summary(baseline_results, optimized_results, scored)

    SCORED_OUT.write_text(json.dumps(scored, indent=2), encoding="utf-8")
    SUMMARY_OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return {"status": "ok", "question_id": payload.question_id, "version": payload.version, "good": payload.good, "summary": summary}
