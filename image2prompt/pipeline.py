"""Ablauf eines Node-Aufrufs, unabhängig von ComfyUI und torch testbar."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional

import numpy as np

from . import config, gemini_backend, local_backend, prompts
from .errors import MISSING_KEY, err
from .image_prep import array_to_upload, bytes_to_array
from .textclean import count_words
from .url_fetch import fetch_image

BACKEND_ONLINE = "online (Gemini)"
BACKEND_LOCAL = "lokal (CLIP-Eingang)"
BACKENDS = [BACKEND_ONLINE, BACKEND_LOCAL]

LENGTHS = {"ausführlich": "detailed", "kurz": "short"}


@dataclass
class Deps:
    get_api_key: Callable[[], Optional[str]] = config.get_api_key
    create_client: Callable[[str], Any] = gemini_backend.create_client
    fetch: Callable[[str], tuple] = fetch_image
    # Wandelt das Array in das Bildformat des lokalen Modells um (in ComfyUI: torch-Tensor).
    to_local: Callable[[np.ndarray], Any] = lambda arr: arr
    progress: Optional[Callable[[int, int], None]] = None


@dataclass
class Result:
    prompt: str
    words: int
    image: np.ndarray  # das verwendete Bild (H, W, 3), auch wenn es per URL kam
    over_krea_hint: bool


def resolve_image(image: Optional[np.ndarray], url: str, deps: Deps) -> np.ndarray:
    if image is not None:
        arr = np.asarray(image)
        return arr[0] if arr.ndim == 4 else arr
    if url and url.strip():
        data, _mime = deps.fetch(url.strip())
        return bytes_to_array(data)
    raise err("no_image", "Kein Bild: Schließe den Eingang „image“ an oder trage eine URL ein.")


def run(*, backend: str, image: Optional[np.ndarray], url: str, clip: Any, length: str, max_words: int,
        user_note: str, model: str, variation: int, deps: Optional[Deps] = None) -> Result:
    deps = deps or Deps()
    length_key = LENGTHS.get(length, length)
    if length_key not in ("short", "detailed"):
        raise err("invalid_argument", f"Unbekannte Länge „{length}“.")
    if not (prompts.MIN_MAX_WORDS <= int(max_words) <= prompts.MAX_MAX_WORDS):
        raise err("invalid_argument", f"max_words muss zwischen {prompts.MIN_MAX_WORDS} und {prompts.MAX_MAX_WORDS} liegen.")
    user_note = user_note or ""
    if len(user_note) > prompts.MAX_USER_NOTE_CHARS:
        raise err("invalid_argument", f"Die eigene Anweisung ist zu lang (höchstens {prompts.MAX_USER_NOTE_CHARS} Zeichen).")

    arr = resolve_image(image, url, deps)

    if backend == BACKEND_ONLINE:
        key = deps.get_api_key()
        if not key:
            raise err("missing_key", MISSING_KEY)
        model = (model or "").strip() or config.DEFAULT_MODEL
        data, mime, _size = array_to_upload(arr)
        prompt = gemini_backend.analyze_online(deps.create_client(key), model, data, mime, length_key, int(max_words), user_note)
    elif backend == BACKEND_LOCAL:
        prompt = local_backend.analyze_local(clip, deps.to_local(arr), length_key, int(max_words), user_note,
                                             seed=int(variation), progress=deps.progress)
    else:
        raise err("invalid_argument", f"Unbekanntes Backend „{backend}“.")

    words = count_words(prompt)
    return Result(prompt=prompt, words=words, image=arr, over_krea_hint=words >= prompts.KREA_TOKEN_HINT_WORDS)
