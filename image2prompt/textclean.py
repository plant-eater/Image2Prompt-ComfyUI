"""Bereinigung der Modellantwort, übertragen aus BildPrompter (response-parser.ts)."""

from __future__ import annotations

import json
import re

from .errors import err

QUOTE_PAIRS = [('"', '"'), ("'", "'"), ("“", "”"), ("„", "“"), ("«", "»"), ("»", "«"), ("‘", "’"), ("`", "`")]
_PREFIX = re.compile(r"^(?:(?:krea\s*2?|final|image|positive)\s+)?prompt\s*[:：–—-]\s*", re.I)
_BOLD_PREFIX = re.compile(r"^\*\*\s*(?:(?:krea\s*2?|final|image|positive)\s+)?prompt\s*[:：]?\s*\*\*\s*[:：–—-]?\s*", re.I)
_THINK = re.compile(r"<think>.*?</think>", re.S)


def invalid():
    return err("invalid_response", "Die Antwort des Modells war leer oder ungültig.")


def count_words(text: str) -> int:
    return len(text.split())


def clean_prompt(text: str) -> str:
    """Entfernt Markdown, umschließende Anführungszeichen und Präfixe wie „Prompt:“."""
    s = _THINK.sub("", text or "").strip()
    s = re.sub(r"^```[a-z]*\s*\n?", "", s, flags=re.I)
    s = re.sub(r"\n?```\s*$", "", s)

    prev = None
    while prev != s:
        prev = s
        s = s.strip()
        if re.match(r"^#{1,6}\s[^\n]*\n\s*\S", s):
            s = re.sub(r"^#{1,6}\s[^\n]*\n", "", s, count=1)
        else:
            s = re.sub(r"^#{1,6}\s+", "", s)
        s = re.sub(r"^[-*•]\s+", "", s)
        s = _BOLD_PREFIX.sub("", s)
        s = _PREFIX.sub("", s)
        for open_q, close_q in QUOTE_PAIRS:
            if len(s) >= 2 and s.startswith(open_q) and s.endswith(close_q):
                s = s[len(open_q): len(s) - len(close_q)]
                break

    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s, flags=re.S)
    s = re.sub(r"__(.+?)__", r"\1", s, flags=re.S)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\s*\n+\s*", " ", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def _parse_json_object(text) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise invalid()
    raw = text.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        parsed = json.loads(raw)
    except ValueError:
        raise invalid() from None
    if not isinstance(parsed, dict):
        raise invalid()
    return parsed


def parse_prompt_response(text) -> str:
    prompt = _parse_json_object(text).get("prompt")
    if not isinstance(prompt, str):
        raise invalid()
    cleaned = clean_prompt(prompt)
    if not cleaned:
        raise invalid()
    return cleaned


def join_paragraphs(paragraphs) -> str:
    out = [p for p in paragraphs if p]
    if not out:
        raise invalid()
    return "\n\n".join(out)


def parse_sectioned_response(text, keys) -> str:
    """Jeder Schlüssel ist eine Satzliste. Die Reihenfolge legt `keys` fest, nicht die Antwort."""
    parsed = _parse_json_object(text)
    paragraphs = []
    for key in keys:
        value = parsed.get(key)
        if value is None:
            continue
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise invalid()
        paragraphs.append(" ".join(c for c in (clean_prompt(v) for v in value) if c))
    return join_paragraphs(paragraphs)
