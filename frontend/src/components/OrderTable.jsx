export default function OrderTable({ orders }) {
  if (!orders || orders.length === 0) {
    return <p className="subtitle">No orders found.</p>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Order ID</th>
            <th>Customer</th>
            <th>Date</th>
            <th>Status</th>
            <th>Courier / AWB</th>
            <th>Items</th>
            <th>Total</th>
            <th>Flags</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.order_id}>
              <td><strong>{o.order_id}</strong></td>
              <td>
                {o.customer_name}
                <div style={{ fontSize: "0.78rem", color: "#6f5e53" }}>{o.customer_phone}</div>
              </td>
              <td>{o.created_at.slice(0, 10)}</td>
              <td><span className="pill">{o.status}</span></td>
              <td>{o.courier ? `${o.courier} / ${o.awb}` : "—"}</td>
              <td>{o.items}</td>
              <td>₹{o.total}</td>
              <td>
                {o.is_delayed ? (
                  <span className="pill pill-delayed">Delayed &gt;7d ({o.days_since_order}d)</span>
                ) : (
                  <span style={{ color: "#6f5e53", fontSize: "0.8rem" }}>—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
