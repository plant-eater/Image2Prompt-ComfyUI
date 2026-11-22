"""Online-Backend: Google Gemini über das offizielle SDK google-genai."""

from __future__ import annotations

from . import prompts
from .errors import err, map_gemini_error
from .textclean import parse_prompt_response, parse_sectioned_response

API_TIMEOUT_MS = 90_000

BLOCK_FINISH_REASONS = {
    "SAFETY", "RECITATION", "LANGUAGE", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII",
    "IMAGE_SAFETY", "IMAGE_PROHIBITED_CONTENT", "IMAGE_RECITATION",
}


def create_client(api_key: str):
    from google import genai  # erst hier importieren, damit Tests ohne SDK-Aufruf auskommen

    return genai.Client(api_key=api_key)


def _name(value) -> str:
    if value is None:
        return ""
    return str(getattr(value, "name", value))


def extract_text(response) -> str:
    feedback = getattr(response, "prompt_feedback", None)
    block = _name(getattr(feedback, "block_reason", None))
    if block and block != "BLOCKED_REASON_UNSPECIFIED":
        raise err("blocked", f"Die Anfrage wurde von Geminis Sicherheitsfilter blockiert ({block}).")
    candidates = getattr(response, "candidates", None) or []
    finish = _name(getattr(candidates[0], "finish_reason", None)) if candidates else ""
    if finish in BLOCK_FINISH_REASONS:
        raise err("blocked", f"Die Antwort wurde von Geminis Sicherheitsfilter blockiert ({finish}).")
    if finish == "MAX_TOKENS":
        raise err("truncated", "Die Antwort des Modells wurde abgeschnitten. Versuche es erneut oder senke max_words.")
    try:
        text = response.text
    except Exception:  # noqa: BLE001 - das SDK wirft hier verschiedene Fehler
        text = None
    if not isinstance(text, str) or not text.strip():
        raise err("invalid_response", "Die Antwort des Modells war leer oder ungültig.")
    return text


def analyze_online(client, model: str, image_bytes: bytes, mime_type: str, length: str, max_words: int,
                   user_note: str = "", timeout_ms: int = API_TIMEOUT_MS) -> str:
    """Ein Aufruf an Gemini. Gibt den bereinigten Prompt zurück. Wechselt nie das Modell."""
    contents = [{
        "role": "user",
        "parts": [
            {"inline_data": {"mime_type": mime_type, "data": image_bytes}},
            {"text": prompts.build_user_instruction(length, max_words, user_note)},
        ],
    }]
    config = {
        "system_instruction": prompts.ONLINE_SYSTEM_INSTRUCTION,
        "response_mime_type": "application/json",
        "response_json_schema": prompts.response_schema(length, max_words),
        "http_options": {"timeout": timeout_ms},
    }
    try:
        response = client.models.generate_content(model=model, contents=contents, config=config)
    except Exception as exc:  # noqa: BLE001
        raise map_gemini_error(exc, model) from None

    text = extract_text(response)
    if prompts.use_sections(length, max_words):
        return parse_sectioned_response(text, prompts.SECTION_KEYS)
    return parse_prompt_response(text)
