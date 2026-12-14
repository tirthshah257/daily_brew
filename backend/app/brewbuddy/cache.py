from datetime import datetime, timezone
import re
import sqlite3


def normalize_question(question: str) -> str:
    lowered = question.lower().strip()
    no_punct = re.sub(r"[^\w\s]", " ", lowered)
    return re.sub(r"\s+", " ", no_punct).strip()


def make_cache_key(question: str, country: str = "IN") -> str:
    return f"{country.upper()}:{normalize_question(question)}"


def get_cached_answer(conn: sqlite3.Connection, question: str, country: str = "IN") -> str | None:
    key = make_cache_key(question, country)
    row = conn.execute(
        "SELECT answer FROM answer_cache WHERE normalized_question = ?",
        (key,),
    ).fetchone()
    if not row:
        return None
    with conn:
        conn.execute(
            "UPDATE answer_cache SET hits = hits + 1 WHERE normalized_question = ?",
            (key,),
        )
    return row["answer"]


def store_cached_answer(conn: sqlite3.Connection, question: str, answer: str, country: str = "IN") -> None:
    key = make_cache_key(question, country)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with conn:
        conn.execute(
            """
            INSERT INTO answer_cache (normalized_question, answer, created_at, hits)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(normalized_question) DO UPDATE SET
                answer = excluded.answer,
                created_at = excluded.created_at
            """,
            (key, answer, now),
        )


def clear_cache(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute("DELETE FROM answer_cache")
