import { useState } from "react";
import { chatBaseline, chatOptimized } from "../api";
import ChatBubble from "../components/ChatBubble";

const QUICK_QUESTIONS = [
  "How do I make cold brew at home?",
  "Is it okay to drink coffee during pregnancy?",
  "My order hasn't arrived.",
  "cold brew kitne din chalega?",
  "Do you sell decaf cold brew?",
];

export default function Chat() {
  const [mode, setMode] = useState("optimized");
  const [country, setCountry] = useState("IN");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function sendQuestion(qText) {
    const trimmed = qText.trim();
    if (!trimmed || loading) return;

    setError("");
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setQuestion("");
    setLoading(true);

    try {
      const res =
        mode === "baseline"
          ? await chatBaseline(trimmed)
          : await chatOptimized(trimmed, country);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          route_used: res.route_used,
          retrieved_ids: res.retrieved_ids,
          input_tokens: res.input_tokens,
          output_tokens: res.output_tokens,
          latency_s: res.latency_s,
          cost_inr: res.cost_inr,
        },
      ]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    sendQuestion(question);
  }

  return (
    <div>
      <div className="page-header">
        <h1>Brew Buddy Chat</h1>
        <p className="subtitle">Compare Baseline (full KB + big model) vs Optimized (BM25 + routing + skip + cache).</p>
      </div>

      <div className="card">
        <div className="row space-between" style={{ marginBottom: "0.75rem" }}>
          <div className="row">
            <button
              type="button"
              className={`btn ${mode === "optimized" ? "" : "btn-secondary"}`}
              onClick={() => setMode("optimized")}
            >
              Optimized
            </button>
            <button
              type="button"
              className={`btn ${mode === "baseline" ? "" : "btn-secondary"}`}
              onClick={() => setMode("baseline")}
            >
              Baseline
            </button>
          </div>

          {mode === "optimized" && (
            <div className="row">
              <label htmlFor="country-select" style={{ fontSize: "0.88rem", fontWeight: 600 }}>
                Country:
              </label>
              <select
                id="country-select"
                className="select"
                style={{ width: "auto" }}
                value={country}
                onChange={(e) => setCountry(e.target.value)}
              >
                <option value="IN">India (IN)</option>
                <option value="AE">Dubai / UAE (AE)</option>
              </select>
            </div>
          )}
        </div>

        <div className="chip-list">
          {QUICK_QUESTIONS.map((q) => (
            <button key={q} type="button" className="chip" onClick={() => sendQuestion(q)}>
              {q}
            </button>
          ))}
        </div>

        {error && <div className="error-banner">{error}</div>}

        <div className="chat-box">
          {messages.length === 0 && (
            <p className="subtitle">Pick a quick question above or type your own below.</p>
          )}
          {messages.map((m, idx) => (
            <ChatBubble key={idx} msg={m} />
          ))}
          {loading && <div className="subtitle">Brew Buddy is thinking...</div>}
        </div>

        <form onSubmit={handleSubmit} className="row">
          <input
            className="input"
            style={{ flex: "1 1 220px" }}
            placeholder="Ask Brew Buddy a coffee question..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button className="btn" type="submit" disabled={loading || !question.trim()}>
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
