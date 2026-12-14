import time
import httpx

from app.config import BIG_MODEL, LLM_API_KEY, LLM_PROVIDER

BACKOFF_DELAYS = [2, 4, 8, 16]


def _post_with_retry(client: httpx.Client, url: str, headers: dict, json_body: dict) -> dict:
    last_exc: Exception | None = None
    for attempt in range(len(BACKOFF_DELAYS) + 1):
        try:
            resp = client.post(url, headers=headers, json=json_body)
        except httpx.TimeoutException as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(2)
                continue
            raise RuntimeError("LLM API request timed out. Please try again.") from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"Network error contacting LLM API: {exc.__class__.__name__}") from exc

        if resp.status_code in (429, 503):
            if attempt < len(BACKOFF_DELAYS):
                retry_after = resp.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else BACKOFF_DELAYS[attempt]
                time.sleep(delay)
                continue
            raise RuntimeError(
                f"LLM rate limit or temporary error ({resp.status_code}). "
                "Please wait a moment and try again, or increase EVAL_CALL_DELAY_S in backend/.env."
            )
        if resp.status_code >= 400:
            raise RuntimeError(f"LLM API error ({resp.status_code}): {resp.text}")
        return resp.json()
    raise last_exc or RuntimeError("LLM request failed after retries")


def call_llm(system: str, user: str, model: str | None = None) -> tuple[str, int, int]:
    if not LLM_API_KEY or LLM_API_KEY.startswith("your_free_"):
        raise RuntimeError(
            "LLM_API_KEY is not configured in backend/.env. "
            "Add a free-tier Groq or Gemini API key to make live LLM calls."
        )

    target_model = model or BIG_MODEL
    provider = LLM_PROVIDER

    with httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0)) as client:
        if provider in ("groq", "openai"):
            url = (
                "https://api.groq.com/openai/v1/chat/completions"
                if provider == "groq"
                else "https://api.openai.com/v1/chat/completions"
            )
            data = _post_with_retry(
                client,
                url,
                headers={
                    "Authorization": f"Bearer {LLM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json_body={
                    "model": target_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.2,
                },
            )
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return text.strip(), int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))

        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent?key={LLM_API_KEY}"
            data = _post_with_retry(
                client,
                url,
                headers={"Content-Type": "application/json"},
                json_body={
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 512},
                },
            )
            candidates = data.get("candidates", [])
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            text = "".join(p.get("text", "") for p in parts)
            usage = data.get("usageMetadata", {})
            return (
                text.strip(),
                int(usage.get("promptTokenCount", 0)),
                int(usage.get("candidatesTokenCount", 0)),
            )

        if provider == "claude":
            url = "https://api.anthropic.com/v1/messages"
            data = _post_with_retry(
                client,
                url,
                headers={
                    "x-api-key": LLM_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json_body={
                    "model": target_model,
                    "max_tokens": 512,
                    "system": system,
                    "messages": [{"role": "user", "content": user}],
                    "temperature": 0.2,
                },
            )
            text = "".join(block.get("text", "") for block in data.get("content", []))
            usage = data.get("usage", {})
            return text.strip(), int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
