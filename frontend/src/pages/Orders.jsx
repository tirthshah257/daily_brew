import { useEffect, useState } from "react";
import { getDelayedOrders, searchOrders } from "../api";
import OrderTable from "../components/OrderTable";

const DEMO_CHIPS = ["9876500011", "DB10231", "DL883201", "9876500033"];

export default function Orders() {
  const [query, setQuery] = useState("");
  const [searchResult, setSearchResult] = useState(null);
  const [delayed, setDelayed] = useState(null);
  const [delayedFilter, setDelayedFilter] = useState("");
  const [loadingSearch, setLoadingSearch] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getDelayedOrders()
      .then(setDelayed)
      .catch((e) => setError(e.message));
  }, []);

  async function runSearch(qText) {
    const trimmed = qText.trim();
    if (!trimmed) return;
    setQuery(trimmed);
    setLoadingSearch(true);
    setError("");
    try {
      const res = await searchOrders(trimmed);
      setSearchResult(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoadingSearch(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    runSearch(query);
  }

  const filteredDelayed = (delayed?.orders || []).filter((o) => {
    if (!delayedFilter.trim()) return true;
    const f = delayedFilter.toLowerCase();
    return (
      o.order_id.toLowerCase().includes(f) ||
      o.customer_name.toLowerCase().includes(f) ||
      o.customer_phone.includes(f) ||
      (o.courier || "").toLowerCase().includes(f)
    );
  });

  return (
    <div>
      <div className="page-header">
        <h1>Order Lookup &amp; Delayed Shipments</h1>
        <p className="subtitle">Search by phone number, Order ID, or AWB — automatically resolves all orders for that customer.</p>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit} className="row">
          <input
            className="input"
            style={{ flex: "1 1 220px" }}
            placeholder="Enter phone (9876500011), Order ID (DB10231), or AWB (DL883201)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button className="btn" type="submit" disabled={loadingSearch || !query.trim()}>
            {loadingSearch ? "Searching..." : "Search"}
          </button>
        </form>

        <div className="chip-list">
          {DEMO_CHIPS.map((c) => (
            <button key={c} type="button" className="chip" onClick={() => runSearch(c)}>
              {c}
            </button>
          ))}
        </div>

        {error && <div className="error-banner">{error}</div>}

        {searchResult && (
          <div>
            <div className="row" style={{ marginBottom: "0.65rem" }}>
              <span className="pill">Detected: {searchResult.detected_type}</span>
              {searchResult.customer_name && (
                <span className="pill">
                  Customer: {searchResult.customer_name} ({searchResult.customer_phone})
                </span>
              )}
              {searchResult.is_multi_ticket && (
                <span className="pill pill-multi">
                  Multi-Ticket ({searchResult.open_ticket_count} open)
                </span>
              )}
            </div>
            <OrderTable orders={searchResult.orders} />
          </div>
        )}
      </div>

      <div className="card">
        <div className="row space-between" style={{ marginBottom: "0.75rem" }}>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
              Delayed Shipments (&gt;7 days) {delayed ? `(${delayed.count})` : ""}
            </h2>
            {delayed && <span className="subtitle">Reference date: {delayed.today}</span>}
          </div>
          <input
            className="input"
            style={{ width: "240px", maxWidth: "100%" }}
            placeholder="Filter delayed orders..."
            value={delayedFilter}
            onChange={(e) => setDelayedFilter(e.target.value)}
          />
        </div>
        <OrderTable orders={filteredDelayed} />
      </div>
    </div>
  );
}
