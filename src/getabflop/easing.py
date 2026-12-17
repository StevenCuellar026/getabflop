"""Easing curves.

Every easing maps a normalized time ``t`` in ``[0, 1]`` to a progress value.
Most curves stay within ``[0, 1]``; ``ease_out_back`` is allowed to overshoot
slightly above 1 to give a springy feel.
"""

from __future__ import annotations

import math
from collections.abc import Callable

Easing = Callable[[float], float]


def clamp01(t: float) -> float:
    """Clamp *t* to the closed interval [0, 1]."""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return float(t)


def linear(t: float) -> float:
    return clamp01(t)


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t * t * t


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    inv = 1.0 - t
    return 1.0 - inv * inv * inv


def ease_out_quint(t: float) -> float:
    t = clamp01(t)
    inv = 1.0 - t
    return 1.0 - inv**5


def ease_in_quint(t: float) -> float:
    t = clamp01(t)
    return t**5


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    inv = -2.0 * t + 2.0
    return 1.0 - (inv * inv * inv) / 2.0


def ease_in_out_sine(t: float) -> float:
    t = clamp01(t)
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Overshoot then settle. *overshoot* controls how far past 1 it goes."""
    t = clamp01(t)
    c3 = overshoot + 1.0
    inv = t - 1.0
    return 1.0 + c3 * inv * inv * inv + overshoot * inv * inv


EASINGS: dict[str, Easing] = {
    "linear": linear,
    "ease_in_cubic": ease_in_cubic,
    "ease_out_cubic": ease_out_cubic,
    "ease_out_quint": ease_out_quint,
    "ease_in_quint": ease_in_quint,
    "ease_in_out_cubic": ease_in_out_cubic,
    "ease_in_out_sine": ease_in_out_sine,
    "ease_out_back": ease_out_back,
}


def get_easing(name: str) -> Easing:
    """Look up an easing by name; raise ``KeyError`` if unknown."""
    try:
        return EASINGS[name]
    except KeyError as exc:
        known = ", ".join(sorted(EASINGS))
        raise KeyError(f"easing desconocido: {name!r} (disponibles: {known})") from exc
