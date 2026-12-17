"""``getabflop snap`` — save the active window to a PNG for inspection."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TextIO

from .raster import capture_to_qimage
from .x11.capture import CaptureError
from .x11.display import X11Connection, X11Error


def run_snap(
    output: str | None = None,
    window_id: int | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
) -> int:
    stream = out if out is not None else sys.stdout
    errors = err if err is not None else sys.stderr
    destination = Path(output) if output else Path("getabflop-snap.png")

    try:
        with X11Connection() as conn:
            target = window_id if window_id is not None else conn.active_window()
            if target is None:
                print("getabflop snap: no hay ninguna ventana activa", file=errors)
                return 1
            title = conn.window_title(target)
            capture = conn.capture_window(target)
    except (X11Error, CaptureError) as exc:
        print(f"getabflop snap: {exc}", file=errors)
        return 1

    try:
        image = capture_to_qimage(capture)
    except CaptureError as exc:
        print(f"getabflop snap: {exc}", file=errors)
        return 1

    if not image.save(str(destination), "PNG"):
        print(f"getabflop snap: no se pudo escribir {destination}", file=errors)
        return 1

    print(f"Ventana: {title or '(sin título)'}", file=stream)
    print(
        f"Región: {capture.width}x{capture.height} px en ({capture.x}, {capture.y}) · "
        f"depth {capture.depth}",
        file=stream,
    )
    print(f"Guardado: {destination.resolve()}", file=stream)
    return 0


def parse_window_id(value: str) -> int:
    """Parse a window id given in decimal (``12345``) or hex (``0x3039``)."""
    try:
        return int(value, 0)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"id de ventana inválido: {value!r}") from exc
