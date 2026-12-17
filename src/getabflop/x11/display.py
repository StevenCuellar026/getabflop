"""X11 connection, EWMH helpers and window capture (python-xlib).

``Xlib`` is only imported when a connection is actually opened, so this module
can be imported on Windows.
"""

from __future__ import annotations

from typing import Any

from ..geometry import Rect
from .capture import Capture, CaptureError


class X11Error(RuntimeError):
    """Raised when an X11 request fails."""


class X11Connection:
    """Thin wrapper around a python-xlib ``Display`` with EWMH helpers."""

    def __init__(self) -> None:
        self._dpy: Any = None

    # -- lifecycle ---------------------------------------------------------

    def open(self) -> X11Connection:
        if self._dpy is not None:
            return self
        try:
            from Xlib import display
        except ImportError as exc:  # pragma: no cover - python-xlib is a dependency
            raise X11Error("python-xlib no está instalado") from exc
        try:
            self._dpy = display.Display()
        except Exception as exc:
            raise X11Error(f"no se pudo abrir el display X11: {exc}") from exc
        return self

    def close(self) -> None:
        if self._dpy is not None:
            try:
                self._dpy.close()
            finally:
                self._dpy = None

    def __enter__(self) -> X11Connection:
        return self.open()

    def __exit__(self, *_exc: object) -> None:
        self.close()

    @property
    def display(self) -> Any:
        if self._dpy is None:
            raise X11Error("la conexión X11 no está abierta")
        return self._dpy

    # -- helpers -----------------------------------------------------------

    def _root(self) -> Any:
        return self.display.screen().root

    def _atom(self, name: str) -> Any:
        return self.display.intern_atom(name)

    def _window(self, window_id: int) -> Any:
        return self.display.create_resource_object("window", window_id)

    def screen_size(self) -> tuple[int, int]:
        screen = self.display.screen()
        return int(screen.width_in_pixels), int(screen.height_in_pixels)

    # -- EWMH queries ------------------------------------------------------

    def active_window(self) -> int | None:
        """Return the ``_NET_ACTIVE_WINDOW`` id, or ``None`` when there is none."""
        try:
            prop = self._root().get_full_property(self._atom("_NET_ACTIVE_WINDOW"), 0)
        except Exception as exc:
            raise X11Error(f"no se pudo leer _NET_ACTIVE_WINDOW: {exc}") from exc
        if prop is None or not len(prop.value):
            return None
        window_id = int(prop.value[0])
        return window_id or None

    def client_list(self) -> list[int]:
        """Return the ``_NET_CLIENT_LIST`` (management order) as window ids."""
        try:
            prop = self._root().get_full_property(self._atom("_NET_CLIENT_LIST"), 0)
        except Exception as exc:
            raise X11Error(f"no se pudo leer _NET_CLIENT_LIST: {exc}") from exc
        if prop is None:
            return []
        return [int(window_id) for window_id in prop.value]

    def window_title(self, window_id: int) -> str:
        """Best-effort window title: ``_NET_WM_NAME`` first, then ``WM_NAME``."""
        for prop_name in ("_NET_WM_NAME", "WM_NAME"):
            try:
                prop = self._window(window_id).get_full_property(self._atom(prop_name), 0)
            except Exception:
                continue
            if prop is None or prop.value is None:
                continue
            raw = prop.value
            text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
            text = text.rstrip("\x00").strip()
            if text:
                return text
        return ""

    # -- geometry / capture ------------------------------------------------

    def window_rect(self, window_id: int) -> Rect:
        """Root-coordinate rectangle covered by *window_id*."""
        window = self._window(window_id)
        try:
            geometry = window.get_geometry()
            origin = window.translate_coords(self._root(), 0, 0)
        except Exception as exc:
            raise X11Error(
                f"no se pudo leer la geometría de la ventana {window_id}: {exc}"
            ) from exc
        return Rect(
            x=float(origin.x),
            y=float(origin.y),
            width=float(geometry.width),
            height=float(geometry.height),
        )

    def capture_window(self, window_id: int) -> Capture:
        """Capture the visible (on-screen) part of *window_id* as raw pixels."""
        from Xlib import X

        rect = self.window_rect(window_id)
        screen_w, screen_h = self.screen_size()

        vis_x = max(int(rect.x), 0)
        vis_y = max(int(rect.y), 0)
        vis_right = min(int(rect.right), screen_w)
        vis_bottom = min(int(rect.bottom), screen_h)
        width = vis_right - vis_x
        height = vis_bottom - vis_y
        if width <= 0 or height <= 0:
            raise CaptureError("la ventana está completamente fuera de la pantalla")

        try:
            reply = self._window(window_id).get_image(
                vis_x - int(rect.x),
                vis_y - int(rect.y),
                width,
                height,
                X.ZPixmap,
                0xFFFFFFFF,
            )
        except Exception as exc:
            raise CaptureError(f"XGetImage falló para la ventana {window_id}: {exc}") from exc

        data = bytes(reply.data)
        if len(data) != 0 and height > 0 and len(data) % height != 0:
            raise CaptureError(
                f"respuesta inesperada de XGetImage: {len(data)} bytes para {height} filas"
            )
        stride = len(data) // height if height else 0
        capture = Capture(
            width=width,
            height=height,
            depth=int(reply.depth),
            bytes_per_line=stride,
            data=data,
            x=vis_x,
            y=vis_y,
        )
        # Validate the pixel layout early so callers get a clear error.
        _ = capture.bytes_per_pixel
        return capture
