"""Echter Aufruf gegen die Gemini-API. Läuft nur mit gesetztem GEMINI_API_KEY und gibt den Schlüssel nie aus.

Start: GEMINI_API_KEY=... .venv/bin/python -m pytest tests/live -s
"""

from __future__ import annotations

import io
import os

import pytest
from PIL import Image

from image2prompt import config, gemini_backend
from image2prompt.textclean import count_words

KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
MODEL = (os.environ.get("GEMINI_MODEL") or "").strip() or config.DEFAULT_MODEL


def _test_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (96, 64), (200, 30, 30)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.skipif(not KEY, reason="GEMINI_API_KEY ist nicht gesetzt – Live-Test nicht ausgeführt")
@pytest.mark.parametrize("length,max_words", [("short", 1000), ("detailed", 400)])
def test_live_prompt_for_a_small_test_image(length, max_words):
    prompt = gemini_backend.analyze_online(gemini_backend.create_client(KEY), MODEL, _test_png(), "image/png", length, max_words)
    assert prompt.strip()
    assert count_words(prompt) > 5
    print(f"\nLive-Ergebnis ({MODEL}, {length}, {count_words(prompt)} Wörter): {prompt}")
