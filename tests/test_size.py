import pytest

from image2prompt.size import describe, matched_size, square_size


def test_matched_size_keeps_ratio_and_pixels():
    w, h = matched_size(736, 1104)  # 2:3 hochkant wie im Beispiel
    assert w % 16 == 0 and h % 16 == 0
    assert w < h and abs(w / h - 736 / 1104) < 0.02
    assert abs(w * h / (1024 * 1024) - 1) < 0.05


def test_megapixels_and_clamping():
    w, h = matched_size(1920, 1080, 2.0)
    assert abs(w * h / (1024 * 1024) - 2) < 0.05 and w > h
    assert matched_size(100, 100, 99) == matched_size(100, 100, 4.2)


def test_square_and_extremes():
    assert square_size() == (1024, 1024)
    w, h = matched_size(10000, 10)
    assert h >= 16
    with pytest.raises(ValueError):
        matched_size(0, 10)


def test_describe():
    assert describe(832, 1248).startswith("832 × 1248 (hochkant")
