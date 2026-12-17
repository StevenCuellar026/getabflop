from __future__ import annotations

import pytest

from getabflop.geometry import Rect, compute_direction


def test_rect_basics() -> None:
    rect = Rect(10, 20, 100, 50)
    assert rect.right == 110
    assert rect.bottom == 70
    moved = rect.translated(-100, 5)
    assert moved == Rect(-90, 25, 100, 50)
    assert rect == Rect(10, 20, 100, 50)  # original untouched


def test_forward_navigation_exits_left() -> None:
    assert compute_direction(1, 3) == "left"


def test_backward_navigation_exits_right() -> None:
    assert compute_direction(3, 1) == "right"


def test_lower_index_is_treated_as_backward() -> None:
    # Without knowing KWin's internal cursor, a numerically lower destination
    # means "backward" unless the reverse key (Shift) says otherwise.
    assert compute_direction(4, 0) == "right"


def test_reverse_flag_flips_direction() -> None:
    assert compute_direction(1, 3, reverse=True) == "right"
    assert compute_direction(3, 1, reverse=True) == "left"


def test_unknown_indices_fall_back_to_reverse_flag() -> None:
    assert compute_direction(None, 2) == "left"
    assert compute_direction(2, None, reverse=True) == "right"
    assert compute_direction(2, 2) == "left"
    assert compute_direction(2, 2, reverse=True) == "right"


def test_configured_direction_wins() -> None:
    assert compute_direction(1, 3, configured="right") == "right"
    assert compute_direction(3, 1, configured="left", reverse=True) == "left"


def test_invalid_configured_direction() -> None:
    with pytest.raises(ValueError, match="dirección"):
        compute_direction(1, 2, configured="up")
