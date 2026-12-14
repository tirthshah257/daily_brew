from app.config import BIG_MODEL, SMALL_MODEL


def select_model(is_medical: bool, is_angry: bool, low_confidence: bool) -> tuple[str, str]:
    if is_medical or is_angry or low_confidence:
        return "big", BIG_MODEL
    return "small", SMALL_MODEL
