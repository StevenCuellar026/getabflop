from __future__ import annotations

import pytest

from getabflop.easing import EASINGS, ease_out_back, get_easing


@pytest.mark.parametrize("name", sorted(EASINGS))
def test_endpoints(name: str) -> None:
    fn = EASINGS[name]
    assert fn(0.0) == pytest.approx(0.0, abs=1e-9)
    assert fn(1.0) == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize("name", sorted(EASINGS))
def test_clamps_out_of_range_input(name: str) -> None:
    fn = EASINGS[name]
    assert fn(-5.0) == pytest.approx(0.0, abs=1e-9)
    assert fn(7.0) == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize("name", sorted(set(EASINGS) - {"ease_out_back"}))
def test_values_stay_in_unit_interval_and_are_monotonic(name: str) -> None:
    fn = EASINGS[name]
    previous = 0.0
    for i in range(101):
        value = fn(i / 100)
        assert 0.0 <= value <= 1.0
        assert value >= previous - 1e-12
        previous = value


def test_ease_out_curves_start_fast() -> None:
    # At 25% of time, an ease-out curve should already be well past 25%.
    for name in ("ease_out_cubic", "ease_out_quint"):
        assert EASINGS[name](0.25) > 0.5


def test_ease_in_curves_start_slow() -> None:
    for name in ("ease_in_cubic", "ease_in_quint"):
        assert EASINGS[name](0.25) < 0.25


def test_ease_out_back_overshoots() -> None:
    peak = max(ease_out_back(i / 100) for i in range(101))
    assert peak > 1.05


def test_get_easing() -> None:
    assert get_easing("linear")(0.5) == pytest.approx(0.5)
    with pytest.raises(KeyError, match="desconocido"):
        get_easing("nope")
