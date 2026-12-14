from datetime import date
import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env", override=True)

LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq").strip().lower()
LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
SMALL_MODEL: str = os.getenv("SMALL_MODEL", "llama-3.1-8b-instant").strip()
BIG_MODEL: str = os.getenv("BIG_MODEL", "llama-3.3-70b-versatile").strip()

USD_INR_RATE: float = float(os.getenv("USD_INR_RATE", "84.0"))
TODAY_OVERRIDE: date = date.fromisoformat(os.getenv("TODAY_OVERRIDE", "2026-11-27"))

_raw_db_path = Path(os.getenv("DB_PATH", "data/dailybrew.db"))
DB_PATH: Path = _raw_db_path if _raw_db_path.is_absolute() else (BACKEND_DIR / _raw_db_path)

EVAL_CALL_DELAY_S: float = float(os.getenv("EVAL_CALL_DELAY_S", "2.5"))
