# Scaling Analysis — 1 Lakh (100,000) Orders

## Question
**If we had 1 lakh (100,000) orders, would search still be fast? Which index/data structure and why?**

**Yes — search remains sub-millisecond (< 1 ms average) at 100,000 orders**, provided the lookup columns are backed by **B-Tree indexes**.

---

## Why B-Tree Indexes Keep Search Fast

Without indexes, SQLite performs a **full table scan (`SCAN orders`)** in **$O(N)$** time, inspecting every row on disk/memory for each search. At 100,000 rows, a single query takes ~26–32 ms (and up to ~60 ms at p95), which degrades further under concurrent support agents.

With **B-Tree indexes**, SQLite traverses a balanced multi-way search tree in **$O(\log N)$** time:
- For $N = 100,000$, $\log_2(100,000) \approx 17$ comparisons (and even fewer tree levels in a high-fanout SQLite B-Tree, typically 3–4 page hops).
- Even at 10,000,000 rows (1 crore), a B-Tree only adds ~1 extra level, keeping point lookups in the single-digit millisecond range.

### Indexes Used in Daily Brew

1. **`orders(order_id)` (Primary Key B-Tree)**
   - Direct $O(\log N)$ lookup when an agent searches by `DB...` Order ID.
2. **`idx_orders_customer_phone` on `orders(customer_phone)` (and composite `(customer_phone, created_at DESC)`)**
   - Resolves all orders belonging to a customer in $O(\log N + k)$ where $k$ is that customer's order count.
   - Using a **composite index `(customer_phone, created_at DESC)`** stores each customer's orders pre-sorted newest-first, eliminating `USE TEMP B-TREE FOR ORDER BY` during `ORDER BY created_at DESC`.
3. **`idx_orders_awb` on `orders(awb)`**
   - Direct $O(\log N)$ lookup when searching by courier tracking number (AWB).
4. **`idx_tickets_phone_status` on `tickets(customer_phone, status)`**
   - Fast open-ticket counting (`WHERE customer_phone = ? AND status = 'open'`) and multi-ticket customer detection without scanning all tickets.

---

## Measured Benchmark Output (`backend/scripts/benchmark_search.py`)

Command run:
```bash
python backend/scripts/benchmark_search.py
```

Verbatim output on 100,000 seeded orders (~25,000 customers), 100 lookups per column:

```text
=== BEFORE INDEXES (100,000 rows, 100 lookups each) ===
customer_phone   -> avg: 31.970 ms | p95: 55.761 ms
order_id         -> avg: 25.954 ms | p95: 51.462 ms
awb              -> avg: 28.238 ms | p95: 60.589 ms

Indexes created in 743.8 ms

=== AFTER B-TREE INDEXES (100,000 rows, 100 lookups each) ===
customer_phone   -> avg: 0.946 ms | p95: 1.271 ms
order_id         -> avg: 0.866 ms | p95: 1.078 ms
awb              -> avg: 0.718 ms | p95: 1.031 ms

=== EXPLAIN QUERY PLAN (AFTER INDEXES) ===
customer_phone  : (4, 0, 0, 'SEARCH orders USING INDEX idx_orders_customer_phone (customer_phone=?)')
order_id        : (4, 0, 0, 'SEARCH orders USING INDEX idx_orders_order_id (order_id=?)')
awb             : (4, 0, 0, 'SEARCH orders USING INDEX idx_orders_awb (awb=?)')
```

### Summary
- **Speedup:** ~30x–39x faster on average (~32 ms → **0.95 ms** for `customer_phone`, ~28 ms → **0.72 ms** for `awb`).
- **Query Plan:** All 3 queries use `SEARCH orders USING INDEX ...` with zero full table scans and zero temporary sort B-Trees.
