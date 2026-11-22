import io

import numpy as np
import pytest
from fakes import png_bytes
from PIL import Image

from image2prompt.errors import Image2PromptError
from image2prompt.image_prep import array_to_upload, bytes_to_array, detect_mime


def test_detect_mime():
    assert detect_mime(png_bytes()) == "image/png"
    assert detect_mime(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert detect_mime(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert detect_mime(b"GIF89a") is None


def test_bytes_to_array_rgb_and_transparency_on_white():
    arr = bytes_to_array(png_bytes(10, 8))
    assert arr.shape == (8, 10, 3) and arr.dtype == np.float32
    transparent = bytes_to_array(png_bytes(4, 4, "RGBA", (0, 0, 0, 0)))
    assert np.allclose(transparent, 1.0)


def test_exif_orientation_is_applied():
    img = Image.new("RGB", (40, 20), (10, 20, 30))
    exif = img.getexif()
    exif[0x0112] = 6  # um 90° drehen
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    assert bytes_to_array(buf.getvalue()).shape[:2] == (40, 20)


def test_upload_is_jpeg_limited_to_1536_without_metadata():
    data, mime, size = array_to_upload(np.zeros((3000, 2000, 3), dtype=np.float32))
    assert mime == "image/jpeg" and max(size) == 1536 and size == (1024, 1536)
    with Image.open(io.BytesIO(data)) as img:
        assert not img.getexif()
    _d, _m, small = array_to_upload(np.zeros((1, 50, 60, 3), dtype=np.float32))
    assert small == (60, 50)


def test_invalid_input():
    with pytest.raises(Image2PromptError):
        bytes_to_array(b"GIF89a....")
    with pytest.raises(Image2PromptError):
        array_to_upload(np.zeros((10, 10), dtype=np.float32))
