import { useEffect, useState } from "react";
import { getTickets } from "../api";
import TicketCard from "../components/TicketCard";

export default function Tickets() {
  const [data, setData] = useState(null);
  const [multiOnly, setMultiOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    getTickets("open")
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const visibleTickets = (data?.tickets || []).filter((t) =>
    multiOnly ? t.is_multi_ticket : true
  );

  return (
    <div>
      <div className="page-header">
        <h1>Open Support Tickets</h1>
        <p className="subtitle">Customer-aware suggested replies, multi-ticket flags, and persistent reply drafts.</p>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {data && (
        <div className="card row space-between">
          <div className="row">
            <span className="pill">Open Tickets: <strong>{data.count}</strong></span>
            <span className="pill pill-multi">
              Multi-Ticket Customers: <strong>{data.multi_ticket_customers_count}</strong>
            </span>
          </div>
          <label className="row" style={{ cursor: "pointer", fontSize: "0.9rem" }}>
            <input
              type="checkbox"
              checked={multiOnly}
              onChange={(e) => setMultiOnly(e.target.checked)}
            />
            Show Multi-Ticket Only
          </label>
        </div>
      )}

      {loading && <p className="subtitle">Loading tickets...</p>}

      {!loading &&
        visibleTickets.map((ticket) => (
          <TicketCard key={ticket.ticket_id} ticket={ticket} />
        ))}
    </div>
  );
}
