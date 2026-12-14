from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy.retriever import retrieve


def _top_ids(q: str, country: str = "IN") -> tuple[list[str], bool]:
    entries, low_conf = retrieve(q, country=country, top_k=3)
    return [e["id"] for e in entries], low_conf


def test_retriever_key_questions():
    ids1, _ = _top_ids("How do I make cold brew at home?")
    assert "kb-002" in ids1

    ids2, _ = _top_ids("How long does the cold brew last after opening?")
    assert "kb-001" in ids2

    # Hinglish Q8 & Q9
    ids8, _ = _top_ids("cold brew kitne din chalega?")
    assert "kb-001" in ids8

    ids9, _ = _top_ids("ek bottle mein kitna caffeine hota hai?")
    assert "kb-005" in ids9

    ids10, _ = _top_ids("How should I store coffee beans?")
    assert "kb-001" in ids10

    ids11, _ = _top_ids("How much caffeine is in your instant coffee?")
    assert "kb-005" in ids11

    ids13, _ = _top_ids("Do you have any discount code right now?")
    assert "kb-013" in ids13

    ids15, _ = _top_ids("How do I prepare your instant coffee?")
    assert "kb-008" in ids15


def test_retriever_decaf_flags_low_confidence():
    _, low_conf = _top_ids("Do you sell decaf cold brew?")
    assert low_conf is True


def test_retriever_uae_overlay():
    entries, _ = retrieve("How long does delivery take in Dubai?", country="AE", top_k=3)
    combined = " ".join(e["text"] for e in entries)
    assert "AED" in combined or "Dubai" in combined or "1-3 business days" in combined
