from functools import lru_cache
import re
from rank_bm25 import BM25Okapi

from app.brewbuddy.kb_loader import load_kb_entries

HINGLISH_EXPANSIONS = {
    "kitne din": "days shelf life storage opened refrigerated",
    "chalega": "days shelf life storage opened refrigerated",
    "chalta": "days shelf life storage opened refrigerated",
    "rakhe": "days shelf life storage opened refrigerated",
    "kitna": "how much amount",
    "kitni": "how much amount",
    "kaise": "how to make prepare brew",
    "banaye": "how to make prepare brew",
    "banana": "how to make prepare brew",
    "hota hai": "contains in",
    "mein": "contains in",
    "paisa": "price rs cost",
    "daam": "price rs cost",
    "rate": "price rs cost",
    "chhoot": "offer promo code",
    "discount": "offer promo code",
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been", "being",
    "do", "does", "did", "can", "could", "should", "would", "will", "have", "has",
    "had", "i", "you", "your", "we", "our", "my", "me", "it", "its", "this", "that",
    "in", "on", "at", "to", "for", "of", "with", "from", "by", "about", "after",
    "how", "what", "when", "where", "who", "which", "why", "any", "right", "now",
    "long", "much", "many", "there", "sell", "make", "take", "last", "keep", "store",
    "prepare", "drink", "daily", "brew", "coffee",
}

QUALIFIER_TOKENS = {
    "decaf", "decaffeinated", "vegan", "organic", "keto", "sugarfree", "gluten",
    "espresso", "latte", "cappuccino", "matcha", "tea", "capsule", "pods",
}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def expand_query(question: str) -> str:
    lowered = question.lower()
    extras = []
    for phrase, expansion in HINGLISH_EXPANSIONS.items():
        if phrase in lowered:
            extras.append(expansion)
    if extras:
        return f"{question} {' '.join(extras)}"
    return question


@lru_cache(maxsize=4)
def _get_index(country: str) -> tuple[list[dict], BM25Okapi]:
    entries = load_kb_entries(country)
    corpus_tokens = [_tokenize(f"{e['topic']} {e['text']}") for e in entries]
    return entries, BM25Okapi(corpus_tokens)


def retrieve(question: str, country: str = "IN", top_k: int = 3) -> tuple[list[dict], bool]:
    entries, bm25 = _get_index(country.upper())

    expanded = expand_query(question)
    query_tokens = _tokenize(expanded)
    scores = bm25.get_scores(query_tokens)

    ranked_indices = sorted(range(len(entries)), key=lambda i: scores[i], reverse=True)
    top_indices = ranked_indices[:top_k]
    top_entries = [entries[i] for i in top_indices]
    top_score = float(scores[top_indices[0]]) if top_indices else 0.0

    combined_retrieved_text = " ".join(f"{e['topic']} {e['text']}".lower() for e in top_entries)
    raw_tokens = [t for t in _tokenize(question) if t not in STOPWORDS]

    missing_qualifier = any(
        tok in QUALIFIER_TOKENS and tok not in combined_retrieved_text
        for tok in raw_tokens
    )

    low_confidence = top_score < 1.0 or missing_qualifier
    return top_entries, low_confidence
