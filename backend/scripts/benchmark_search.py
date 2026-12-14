from pathlib import Path
import random
import sqlite3
import tempfile
import time


def _measure_queries(conn: sqlite3.Connection, sql: str, params_list: list[tuple]) -> tuple[float, float]:
    times_ms = []
    for params in params_list:
        t0 = time.perf_counter()
        conn.execute(sql, params).fetchall()
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    times_ms.sort()
    avg_ms = sum(times_ms) / len(times_ms)
    p95_ms = times_ms[int(0.95 * len(times_ms)) - 1]
    return avg_ms, p95_ms


def main() -> None:
    rng = random.Random(42)
    num_orders = 100_000
    num_customers = 25_000

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "bench_100k.db"
        conn = sqlite3.connect(str(db_path))

        # Create table WITHOUT secondary indexes first (and without PK index on order_id for raw scan comparison)
        conn.execute(
            """
            CREATE TABLE orders (
                order_id TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                courier TEXT,
                awb TEXT,
                pincode TEXT NOT NULL,
                items TEXT NOT NULL,
                total REAL NOT NULL
            )
            """
        )

        phones = [f"9{100000000 + i}" for i in range(num_customers)]
        rows = []
        for i in range(num_orders):
            order_id = f"DB{100000 + i}"
            phone = phones[i % num_customers]
            day = (i % 28) + 1
            created_at = f"2026-11-{day:02d}T10:00:00"
            awb = f"DL{1000000 + i}"
            rows.append((order_id, phone, "Customer", created_at, "shipped", "Delhivery", awb, "560034", "Cold Brew 6-pack x1", 540.0))

        with conn:
            conn.executemany(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )

        sample_indices = rng.sample(range(num_orders), 100)
        q_phone = [(phones[i % num_customers],) for i in sample_indices]
        q_order = [(f"DB{100000 + i}",) for i in sample_indices]
        q_awb = [(f"DL{1000000 + i}",) for i in sample_indices]

        sql_phone = "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC"
        sql_order = "SELECT * FROM orders WHERE order_id = ? LIMIT 1"
        sql_awb = "SELECT * FROM orders WHERE awb = ? LIMIT 1"

        print("=== BEFORE INDEXES (100,000 rows, 100 lookups each) ===")
        for label, sql, params in [
            ("customer_phone", sql_phone, q_phone),
            ("order_id", sql_order, q_order),
            ("awb", sql_awb, q_awb),
        ]:
            avg_ms, p95_ms = _measure_queries(conn, sql, params)
            print(f"{label:16s} -> avg: {avg_ms:.3f} ms | p95: {p95_ms:.3f} ms")

        # Create B-Tree indexes
        t_idx = time.perf_counter()
        with conn:
            conn.execute("CREATE UNIQUE INDEX idx_orders_order_id ON orders(order_id)")
            conn.execute("CREATE INDEX idx_orders_customer_phone ON orders(customer_phone, created_at DESC)")
            conn.execute("CREATE INDEX idx_orders_awb ON orders(awb)")
        idx_ms = (time.perf_counter() - t_idx) * 1000.0
        print(f"\nIndexes created in {idx_ms:.1f} ms")

        print("\n=== AFTER B-TREE INDEXES (100,000 rows, 100 lookups each) ===")
        for label, sql, params in [
            ("customer_phone", sql_phone, q_phone),
            ("order_id", sql_order, q_order),
            ("awb", sql_awb, q_awb),
        ]:
            avg_ms, p95_ms = _measure_queries(conn, sql, params)
            print(f"{label:16s} -> avg: {avg_ms:.3f} ms | p95: {p95_ms:.3f} ms")

        print("\n=== EXPLAIN QUERY PLAN (AFTER INDEXES) ===")
        for label, sql, params in [
            ("customer_phone", sql_phone, q_phone[0]),
            ("order_id", sql_order, q_order[0]),
            ("awb", sql_awb, q_awb[0]),
        ]:
            plan = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
            plan_str = " | ".join(str(tuple(r)) for r in plan)
            print(f"{label:16s}: {plan_str}")

        conn.close()


if __name__ == "__main__":
    main()
