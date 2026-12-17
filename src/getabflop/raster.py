"""Conversion from raw X11 captures to Qt images."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from .x11.capture import Capture, CaptureError

if TYPE_CHECKING:
    from PySide6.QtGui import QImage


def capture_to_qimage(capture: Capture) -> QImage:
    """Convert *capture* to a detached ``QImage`` (Format_RGB32 on little-endian).

    Raises :class:`CaptureError` for unsupported pixel layouts or empty data.
    """
    from PySide6.QtGui import QImage

    bpp = capture.bytes_per_pixel
    if capture.width <= 0 or capture.height <= 0 or len(capture.data) < capture.bytes_per_line:
        raise CaptureError("captura vacía")

    if bpp == 4:
        # X11 ZPixmap for 24/32-bit visuals is B,G,R,X in server byte order.
        # QImage.Format_RGB32 expects 0xFFRRGGBB in native order, which is the
        # same byte sequence on little-endian machines (every real desktop).
        fmt = (
            QImage.Format.Format_RGB32
            if sys.byteorder == "little"
            else QImage.Format.Format_RGBX8888
        )
    elif capture.depth == 16:
        fmt = QImage.Format.Format_RGB16
    else:
        fmt = QImage.Format.Format_RGB555

    image = QImage(
        capture.data,
        capture.width,
        capture.height,
        capture.bytes_per_line,
        fmt,
    )
    if image.isNull():
        raise CaptureError("Qt no pudo construir la imagen a partir de la captura")
    # QImage above borrows capture.data; copy() detaches it from the buffer.
    return image.copy()
