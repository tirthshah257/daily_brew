import StatBadge from "./StatBadge";

export default function ChatBubble({ msg }) {
  const isUser = msg.role === "user";
  if (isUser) {
    return (
      <div className="bubble bubble-user">
        <div>{msg.text}</div>
      </div>
    );
  }

  const routeClass = `pill-route-${msg.route_used || "small"}`;

  return (
    <div className="bubble bubble-assistant">
      <div style={{ whiteSpace: "pre-wrap" }}>{msg.text}</div>
      <div className="stat-row">
        <StatBadge label="route" value={msg.route_used} variant={routeClass} />
        <StatBadge label="tokens" value={`${msg.input_tokens} in / ${msg.output_tokens} out`} />
        <StatBadge label="latency" value={`${msg.latency_s}s`} />
        <StatBadge label="est. cost" value={`₹${Number(msg.cost_inr || 0).toFixed(4)}`} />
        {msg.retrieved_ids && msg.retrieved_ids.length > 0 && (
          <StatBadge label="KB" value={msg.retrieved_ids.join(", ")} />
        )}
      </div>
    </div>
  );
}
