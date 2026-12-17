"""Pure geometry and direction helpers (no X11, no Qt)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Direction = Literal["left", "right"]


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in logical pixels."""

    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def translated(self, dx: float, dy: float) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.width, self.height)


def compute_direction(
    prev_index: int | None,
    next_index: int | None,
    *,
    reverse: bool = False,
    configured: str = "auto",
) -> Direction:
    """Decide which side the *outgoing* window snapshot exits through.

    Navigation moves "forward" when the destination comes after the current
    window in the window list. In that case the incoming window arrives from
    the right and pushes the outgoing one out to the left.

    ``configured`` may force ``"left"`` or ``"right"``; ``"auto"`` derives the
    direction from the indices and falls back to *reverse* when they are equal
    or unknown (``None``).
    """
    if configured == "left":
        return "left"
    if configured == "right":
        return "right"
    if configured not in ("auto", ""):
        raise ValueError(f"dirección desconocida: {configured!r}")

    if prev_index is None or next_index is None or prev_index == next_index:
        return "right" if reverse else "left"

    forward = next_index > prev_index
    if reverse:
        forward = not forward
    return "left" if forward else "right"
