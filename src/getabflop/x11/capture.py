"""Raw window captures (pure data, no Xlib and no Qt imports)."""

from __future__ import annotations

from dataclasses import dataclass


class CaptureError(RuntimeError):
    """Raised when a window cannot be captured or decoded."""


@dataclass(frozen=True)
class Capture:
    """Pixels of a window region, as returned by ``XGetImage`` (ZPixmap).

    *x* and *y* are the top-left corner of the captured region in root
    (screen) coordinates. *data* holds tightly packed rows of
    *bytes_per_line* bytes each, in the X server's native byte order.
    """

    width: int
    height: int
    depth: int
    bytes_per_line: int
    data: bytes
    x: int = 0
    y: int = 0

    @property
    def bytes_per_pixel(self) -> int:
        """Bytes per pixel (4 for 24/32-bit visuals, 2 for 15/16-bit)."""
        bpp = _detect_bytes_per_pixel(self.depth, self.width, self.bytes_per_line)
        expected = _row_stride(self.width, bpp)
        if self.bytes_per_line != expected:
            raise CaptureError(
                f"stride inesperado: {self.bytes_per_line} (esperado {expected} para "
                f"{self.width}px a {bpp} bytes/píxel)"
            )
        return bpp


def _row_stride(width: int, bytes_per_pixel: int) -> int:
    """Row size in bytes, padded to a multiple of 4 as X11 does."""
    return ((width * bytes_per_pixel + 3) // 4) * 4


def _detect_bytes_per_pixel(depth: int, width: int, stride: int) -> int:
    if depth in (24, 32) and stride >= width * 4:
        return 4
    if depth in (15, 16) and stride >= width * 2:
        return 2
    raise CaptureError(
        f"formato de píxel no soportado (depth={depth}, ancho={width}, stride={stride})"
    )
