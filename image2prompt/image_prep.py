"""Bildumwandlung zwischen ComfyUI (Gleitkomma-Arrays H×W×C, 0…1) und Dateibytes."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps

from .errors import err

MAX_UPLOAD_EDGE = 1536
JPEG_QUALITY = 90


def detect_mime(data: bytes) -> str | None:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def bytes_to_array(data: bytes) -> np.ndarray:
    """Dekodiert PNG/JPEG/WebP, beachtet die EXIF-Drehung und gibt RGB float32 (H, W, 3) zurück."""
    if detect_mime(data) is None:
        raise err("invalid_image", "Nur PNG, JPEG und WebP werden unterstützt.")
    try:
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                background = Image.new("RGBA", img.size, (255, 255, 255, 255))
                img = Image.alpha_composite(background, img)
            rgb = img.convert("RGB")
            return np.asarray(rgb, dtype=np.float32) / 255.0
    except Image.DecompressionBombError:
        raise err("too_large", "Das Bild ist zu groß.") from None
    except OSError:
        raise err("invalid_image", "Das Bild konnte nicht gelesen werden.") from None


def array_to_upload(array: np.ndarray, max_edge: int = MAX_UPLOAD_EDGE) -> tuple[bytes, str, tuple[int, int]]:
    """Verkleinert auf höchstens `max_edge` px und kodiert als JPEG. Metadaten fallen dabei weg."""
    arr = np.asarray(array)
    if arr.ndim == 4:
        arr = arr[0]
    if arr.ndim != 3 or arr.shape[2] not in (1, 3, 4):
        raise err("invalid_image", "Unerwartetes Bildformat.")
    if arr.shape[2] == 1:
        arr = np.repeat(arr, 3, axis=2)
    arr = arr[:, :, :3]
    img = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")
    img.thumbnail((max_edge, max_edge), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return buf.getvalue(), "image/jpeg", img.size
