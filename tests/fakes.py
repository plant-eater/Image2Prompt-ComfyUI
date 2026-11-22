from __future__ import annotations

import io
import json

import numpy as np
from PIL import Image

from image2prompt import prompts

FAKE_KEY = "AIzaFAKE-test-key-never-leak-0123456789"


def png_bytes(w=64, h=48, mode="RGB", color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new(mode, (w, h), color).save(buf, format="PNG")
    return buf.getvalue()


def image_array(w=64, h=48):
    return np.full((h, w, 3), 0.5, dtype=np.float32)


def sectioned_json(sentences=2):
    return json.dumps({k: [f"{k} sentence {i}." for i in range(sentences)] for k in reversed(prompts.SECTION_KEYS)})


class Resp:
    def __init__(self, text=None, finish=None, block=None):
        self.text = text
        self.candidates = [type("C", (), {"finish_reason": finish})()] if finish else []
        self.prompt_feedback = type("F", (), {"block_reason": block})() if block else None


class FakeModels:
    def __init__(self, response=None, exc=None):
        self.calls = []
        self.response = response
        self.exc = exc

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return self.response


class FakeClient:
    def __init__(self, response=None, exc=None):
        self.models = FakeModels(response, exc)


class FakeApiError(Exception):
    def __init__(self, code, message="", details=None, status=""):
        super().__init__(f"{code} {message}")
        self.code, self.message, self.details, self.status = code, message, details, status


class FakeClip:
    """Ahmt clip.tokenize/generate/decode aus ComfyUI nach."""

    def __init__(self, reply=lambda text, n: f"Sentence one for call {n}. Sentence two."):
        self.reply = reply
        self.tokenize_calls = []
        self.generate_calls = []

    def tokenize(self, text, **kwargs):
        self.tokenize_calls.append((text, kwargs))
        return {"text": text, "n": len(self.tokenize_calls)}

    def generate(self, tokens, **kwargs):
        self.generate_calls.append(kwargs)
        return tokens

    def decode(self, ids):
        return self.reply(ids["text"], ids["n"])
