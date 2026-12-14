const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data?.detail || `Request failed (${res.status})`);
  }
  return data;
}

export function chatBaseline(question) {
  return request("/api/chat/baseline", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export function chatOptimized(question, country = "IN") {
  return request("/api/chat/optimized", {
    method: "POST",
    body: JSON.stringify({ question, country }),
  });
}

export function getEvalSummary() {
  return request("/api/eval/summary");
}

export function runEval() {
  return request("/api/eval/run", { method: "POST" });
}

export function scoreEval(question_id, version, good) {
  return request("/api/eval/score", {
    method: "PATCH",
    body: JSON.stringify({ question_id, version, good }),
  });
}

export function searchOrders(q) {
  return request(`/api/orders/search?q=${encodeURIComponent(q)}`);
}

export function getDelayedOrders() {
  return request("/api/flags/delayed");
}

export function getTickets(status = "open") {
  return request(`/api/tickets?status=${encodeURIComponent(status)}`);
}

export function saveTicketDraft(ticketId, reply_draft) {
  return request(`/api/tickets/${encodeURIComponent(ticketId)}/draft`, {
    method: "PUT",
    body: JSON.stringify({ reply_draft }),
  });
}
