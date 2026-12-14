export default function ResultsTable({ summary }) {
  if (!summary || !summary.versions) {
    return null;
  }

  const pricing = summary.pricing_inputs || {};

  return (
    <div>
      <div className="card">
        <div className="row space-between" style={{ marginBottom: "0.65rem" }}>
          <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Evaluation Summary (15 Questions)</h2>
          {typeof summary.token_reduction_pct === "number" && (
            <span className="pill pill-route-small">
              Input Token Reduction: {summary.token_reduction_pct}%
            </span>
          )}
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Avg input tokens</th>
                <th>Avg output tokens</th>
                <th>Est. cost per 1,000 questions (Rs)</th>
                <th>Avg latency (s)</th>
                <th>Good answers (out of 15)</th>
              </tr>
            </thead>
            <tbody>
              {summary.versions.map((v) => (
                <tr key={v.version}>
                  <td><strong>{v.version}</strong></td>
                  <td>{v.avg_input_tokens}</td>
                  <td>{v.avg_output_tokens}</td>
                  <td>₹{v.est_cost_per_1000_inr}</td>
                  <td>{v.avg_latency_s}s</td>
                  <td>{v.good_answers}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem", fontSize: "0.98rem" }}>Cost Formula &amp; Pricing Inputs</h3>
        <div style={{ fontSize: "0.85rem", color: "#4a2c2a", marginBottom: "0.35rem" }}>
          <code>{summary.formula}</code>
        </div>
        <div style={{ fontSize: "0.84rem", color: "#6f5e53" }}>
          Provider: <strong>{pricing.provider}</strong> · Small: <strong>{pricing.small_model}</strong> · Big: <strong>{pricing.big_model}</strong> · USD/INR: <strong>{pricing.usd_inr_rate}</strong>
        </div>
        {pricing.free_tier_note && (
          <div style={{ fontSize: "0.83rem", color: "#15803d", marginTop: "0.35rem" }}>
            {pricing.free_tier_note}
          </div>
        )}
      </div>
    </div>
  );
}
