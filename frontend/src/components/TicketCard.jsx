import { useState } from "react";
import { saveTicketDraft } from "../api";

export default function TicketCard({ ticket, onDraftSaved }) {
  const [draft, setDraft] = useState(ticket.reply_draft || ticket.suggested_reply || "");
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [copied, setCopied] = useState(false);
  const [err, setErr] = useState("");

  async function handleSave() {
    setSaving(true);
    setErr("");
    setSavedMsg("");
    try {
      await saveTicketDraft(ticket.ticket_id, draft);
      setSavedMsg("Saved!");
      if (onDraftSaved) onDraftSaved(ticket.ticket_id, draft);
      setTimeout(() => setSavedMsg(""), 2000);
    } catch (e) {
      setErr(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(draft);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setErr("Clipboard copy failed.");
    }
  }

  const latest = ticket.latest_order;

  return (
    <div className="card">
      <div className="row space-between" style={{ marginBottom: "0.5rem" }}>
        <div className="row">
          <strong>{ticket.ticket_id}</strong>
          <span className="pill">{ticket.channel}</span>
          <span className="pill">{ticket.status}</span>
          {ticket.is_multi_ticket && (
            <span className="pill pill-multi">Multi-Ticket ({ticket.open_ticket_count} open)</span>
          )}
          {ticket.is_delayed && (
            <span className="pill pill-delayed">Delayed &gt;7d</span>
          )}
        </div>
        <span className="subtitle">{ticket.created_at.slice(0, 16).replace("T", " ")}</span>
      </div>

      <div style={{ marginBottom: "0.5rem" }}>
        <strong>{ticket.customer_name || "Unknown Customer"}</strong> ({ticket.customer_phone})
      </div>
      <div style={{ background: "#faf6f1", padding: "0.55rem 0.75rem", borderRadius: "7px", marginBottom: "0.65rem" }}>
        "{ticket.message}"
      </div>

      {latest ? (
        <div style={{ fontSize: "0.88rem", color: "#4a2c2a", marginBottom: "0.65rem" }}>
          Latest Order: <strong>{latest.order_id}</strong> ({latest.status}) · {latest.items} · ₹{latest.total}
          {latest.courier ? ` · ${latest.courier} (${latest.awb})` : ""}
        </div>
      ) : (
        <div className="subtitle" style={{ marginBottom: "0.65rem" }}>No orders found for this phone.</div>
      )}

      <label style={{ display: "block", fontSize: "0.84rem", fontWeight: 600, marginBottom: "0.3rem" }}>
        Suggested / Draft Reply
      </label>
      <textarea
        className="textarea"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
      />

      {err && <div className="error-banner" style={{ marginTop: "0.5rem" }}>{err}</div>}

      <div className="row" style={{ marginTop: "0.6rem" }}>
        <button className="btn" onClick={handleSave} disabled={saving}>
          {saving ? "Saving..." : "Save draft"}
        </button>
        <button className="btn btn-secondary" onClick={handleCopy}>
          {copied ? "Copied!" : "Copy"}
        </button>
        {savedMsg && <span style={{ color: "#15803d", fontWeight: 600, fontSize: "0.88rem" }}>{savedMsg}</span>}
      </div>
    </div>
  );
}
