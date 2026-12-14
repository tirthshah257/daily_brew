import { useEffect, useState } from "react";
import { getEvalSummary, runEval, scoreEval } from "../api";
import ResultsTable from "../components/ResultsTable";

export default function Eval() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  async function loadSummary() {
    setLoading(true);
    setError("");
    try {
      const res = await getEvalSummary();
      setData(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSummary();
  }, []);

  async function handleRunEval() {
    setRunning(true);
    setError("");
    try {
      await runEval();
      await loadSummary();
    } catch (e) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  }

  async function handleScore(questionId, version, good) {
    setError("");
    try {
      const res = await scoreEval(questionId, version, good);
      setData((prev) => {
        if (!prev) return prev;
        const field = version === "baseline" ? "baseline_good" : "optimized_good";
        return {
          ...prev,
          summary: res.summary,
          results_scored: prev.results_scored.map((item) =>
            item.id === questionId ? { ...item, [field]: good } : item
          ),
        };
      });
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div>
      <div className="page-header row space-between">
        <div>
          <h1>Evaluation Dashboard</h1>
          <p className="subtitle">15-question benchmark comparing Baseline vs Optimized Brew Buddy.</p>
        </div>
        <button className="btn" onClick={handleRunEval} disabled={running}>
          {running ? "Running evaluation..." : "Run evaluation"}
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}
      {loading && <p className="subtitle">Loading evaluation data...</p>}

      {!loading && data && !data.has_results && (
        <div className="card">
          <p className="subtitle">
            No evaluation results yet. Click <strong>Run evaluation</strong> (requires a configured LLM API key in <code>backend/.env</code>) to run all 15 questions.
          </p>
        </div>
      )}

      {!loading && data && data.has_results && (
        <>
          <ResultsTable summary={data.summary} />

          {data.results_scored.map((item) => (
            <div className="card" key={item.id}>
              <div style={{ marginBottom: "0.4rem" }}>
                <strong>Q{item.id}: {item.question}</strong>
              </div>
              <div className="subtitle" style={{ marginBottom: "0.75rem" }}>
                Expected: {item.expected}
              </div>

              <div className="grid-2">
                <div style={{ background: "#faf6f1", padding: "0.75rem", borderRadius: "8px" }}>
                  <div className="row space-between" style={{ marginBottom: "0.4rem" }}>
                    <strong>Baseline</strong>
                    <span className="pill">
                      {item.baseline.input_tokens} in / {item.baseline.output_tokens} out
                    </span>
                  </div>
                  <p style={{ margin: "0 0 0.6rem", fontSize: "0.9rem", whiteSpace: "pre-wrap" }}>
                    {item.baseline.answer}
                  </p>
                  <div className="row">
                    <button
                      type="button"
                      className={`btn ${item.baseline_good === true ? "btn-active-good" : "btn-good"}`}
                      onClick={() => handleScore(item.id, "baseline", true)}
                    >
                      Good
                    </button>
                    <button
                      type="button"
                      className={`btn ${item.baseline_good === false ? "btn-active-bad" : "btn-bad"}`}
                      onClick={() => handleScore(item.id, "baseline", false)}
                    >
                      Bad
                    </button>
                  </div>
                </div>

                <div style={{ background: "#faf6f1", padding: "0.75rem", borderRadius: "8px" }}>
                  <div className="row space-between" style={{ marginBottom: "0.4rem" }}>
                    <strong>Optimized ({item.optimized.route_used})</strong>
                    <span className="pill">
                      {item.optimized.input_tokens} in / {item.optimized.output_tokens} out
                    </span>
                  </div>
                  <p style={{ margin: "0 0 0.6rem", fontSize: "0.9rem", whiteSpace: "pre-wrap" }}>
                    {item.optimized.answer}
                  </p>
                  <div className="row">
                    <button
                      type="button"
                      className={`btn ${item.optimized_good === true ? "btn-active-good" : "btn-good"}`}
                      onClick={() => handleScore(item.id, "optimized", true)}
                    >
                      Good
                    </button>
                    <button
                      type="button"
                      className={`btn ${item.optimized_good === false ? "btn-active-bad" : "btn-bad"}`}
                      onClick={() => handleScore(item.id, "optimized", false)}
                    >
                      Bad
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
