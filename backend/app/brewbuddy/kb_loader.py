import json
from pathlib import Path

from app.config import BACKEND_DIR

KB_DIR = BACKEND_DIR / "kb"
COUNTRIES_PATH = BACKEND_DIR / "config" / "countries.json"


def load_countries() -> dict[str, dict]:
    return json.loads(COUNTRIES_PATH.read_text(encoding="utf-8"))


def get_country_config(country: str = "IN") -> dict:
    countries = load_countries()
    code = country.upper()
    if code not in countries:
        raise ValueError(f"Unsupported country code: {country}")
    return countries[code]


def load_kb_entries(country: str = "IN") -> list[dict]:
    entries_by_id: dict[str, dict] = {}
    for path in sorted(KB_DIR.glob("kb-*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        entries_by_id[entry["id"]] = entry

    cfg = get_country_config(country)
    overlay_dir_name = cfg.get("kb_overlay")
    if overlay_dir_name:
        overlay_dir: Path = BACKEND_DIR / overlay_dir_name
        if overlay_dir.exists():
            for path in sorted(overlay_dir.glob("kb-*.json")):
                entry = json.loads(path.read_text(encoding="utf-8"))
                entries_by_id[entry["id"]] = entry

    return [entries_by_id[k] for k in sorted(entries_by_id.keys())]


def load_kb_text(country: str = "IN") -> str:
    entries = load_kb_entries(country)
    return "\n".join(f"[{e['id']} | {e['topic']}] {e['text']}" for e in entries)
