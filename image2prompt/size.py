"""Bildgröße für Krea 2 passend zum Seitenverhältnis des Originals."""

from __future__ import annotations

import math

MEGAPIXEL = 1024 * 1024
MULTIPLE = 16
DEFAULT_MEGAPIXELS = 1.0
MIN_MEGAPIXELS = 0.25
MAX_MEGAPIXELS = 4.2


def _snap(value: float, multiple: int) -> int:
    return max(multiple, int(math.floor(value / multiple + 0.5)) * multiple)  # wie Math.round in der App


def matched_size(width: int, height: int, megapixels: float = DEFAULT_MEGAPIXELS, multiple: int = MULTIPLE) -> tuple[int, int]:
    """Breite und Höhe mit dem Seitenverhältnis von width×height und etwa `megapixels` MP, gerundet auf `multiple`."""
    if width <= 0 or height <= 0:
        raise ValueError("Bildgröße muss positiv sein")
    target = max(MIN_MEGAPIXELS, min(MAX_MEGAPIXELS, megapixels)) * MEGAPIXEL
    ratio = width / height
    h = math.sqrt(target / ratio)
    return _snap(h * ratio, multiple), _snap(h, multiple)


def square_size(megapixels: float = DEFAULT_MEGAPIXELS, multiple: int = MULTIPLE) -> tuple[int, int]:
    return matched_size(1, 1, megapixels, multiple)


def describe(width: int, height: int) -> str:
    ratio = width / height
    orient = "hochkant" if ratio < 0.97 else "quer" if ratio > 1.03 else "quadratisch"
    return f"{width} × {height} ({orient}, {ratio:.2f}:1)"
