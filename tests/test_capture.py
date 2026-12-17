from __future__ import annotations

import argparse
import io

import pytest

from getabflop.raster import capture_to_qimage
from getabflop.snap import parse_window_id, run_snap
from getabflop.x11.capture import Capture, CaptureError


def test_parse_window_id() -> None:
    assert parse_window_id("123") == 123
    assert parse_window_id("0x10") == 16
    with pytest.raises(argparse.ArgumentTypeError):
        parse_window_id("ventana")


def test_rgb32_pixel_layout() -> None:
    # 2 pixels: red (B=0,G=0,R=255,X=0) then blue (B=255,G=0,R=0,X=0).
    data = bytes([0, 0, 255, 0, 255, 0, 0, 0])
    capture = Capture(width=2, height=1, depth=24, bytes_per_line=8, data=data, x=10, y=20)
    assert capture.bytes_per_pixel == 4
    image = capture_to_qimage(capture)
    assert (image.width(), image.height()) == (2, 1)
    assert image.pixelColor(0, 0).getRgb()[:3] == (255, 0, 0)
    assert image.pixelColor(1, 0).getRgb()[:3] == (0, 0, 255)


def test_rgb565_pixel_layout() -> None:
    # 1 pixel of RGB565 pure red (0xF800), row padded to 4 bytes.
    data = bytes([0x00, 0xF8, 0x00, 0x00])
    capture = Capture(width=1, height=1, depth=16, bytes_per_line=4, data=data)
    assert capture.bytes_per_pixel == 2
    image = capture_to_qimage(capture)
    assert image.pixelColor(0, 0).getRgb()[:3] == (255, 0, 0)


def test_unsupported_packed_24_bit_format() -> None:
    capture = Capture(width=1, height=1, depth=24, bytes_per_line=3, data=b"\x00\x00\xff")
    with pytest.raises(CaptureError, match="no soportado"):
        _ = capture.bytes_per_pixel


def test_stride_mismatch_is_rejected() -> None:
    capture = Capture(width=2, height=1, depth=24, bytes_per_line=4, data=b"\x00" * 8)
    with pytest.raises(CaptureError, match="stride"):
        _ = capture.bytes_per_pixel


def test_empty_capture_is_rejected() -> None:
    capture = Capture(width=2, height=1, depth=24, bytes_per_line=8, data=b"")
    with pytest.raises(CaptureError, match="vacía"):
        capture_to_qimage(capture)


def test_snap_without_x11_fails_cleanly() -> None:
    out, err = io.StringIO(), io.StringIO()
    code = run_snap(out=out, err=err)
    assert code == 1
    assert "getabflop snap:" in err.getvalue()
