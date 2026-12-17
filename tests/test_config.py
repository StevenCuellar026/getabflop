from __future__ import annotations

import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from getabflop.config import (
    Config,
    ConfigError,
    default_config_path,
    load_config,
    parse_config,
    resolve_duration_ms,
)


def test_missing_file_returns_defaults(tmp_path: Path) -> None:
    config = load_config(tmp_path / "no-existe" / "config.toml")
    assert config == Config()
    assert config.general.duration_ms == 180
    assert config.effect.name == "push"


def test_empty_file_returns_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("", encoding="utf-8")
    assert load_config(path) == Config()


def test_partial_config_overrides_only_given_keys(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        '[general]\nduration_ms = 240\n[effect]\nname = "zoom"\n',
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.general.duration_ms == 240
    assert config.general.fps == 60
    assert config.effect.name == "zoom"
    assert config.effect.shadow is True


def test_full_valid_config(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
[general]
enabled = false
respect_kde_animation_speed = false
duration_ms = 300
fps = 120

[trigger]
keys = "Alt+Tab"
reverse_keys = "ALT+SHIFT+TAB"
same_app_keys = "alt+grave"
cancel_keys = "escape"

[effect]
name = "cover"
direction = "right"
shadow = false
edge_highlight = false
ghost_fade_ms = 0

[performance]
compress_on_repeat = false
max_duration_ms = 500
""",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.general.enabled is False
    assert config.general.duration_ms == 300
    assert config.general.fps == 120
    assert config.trigger.keys == "alt+tab"
    assert config.trigger.reverse_keys == "alt+shift+tab"
    assert config.effect.direction == "right"
    assert config.effect.shadow is False
    assert config.performance.compress_on_repeat is False
    assert config.performance.max_duration_ms == 500


def test_invalid_toml_raises_config_error(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("[general\nenabled = true", encoding="utf-8")
    with pytest.raises(ConfigError, match="TOML"):
        load_config(path)


@pytest.mark.parametrize(
    ("snippet", "match"),
    [
        ("[general]\nduration_ms = 10\n", "duration_ms"),
        ("[general]\nduration_ms = 99999\n", "duration_ms"),
        ("[general]\nduration_ms = true\n", "duration_ms"),
        ("[general]\nduration_ms = 180.5\n", "duration_ms"),
        ("[general]\nfps = 5\n", "fps"),
        ("[general]\nenabled = 1\n", "enabled"),
        ('[effect]\nname = "cube"\n', "name"),
        ('[effect]\ndirection = "up"\n', "direction"),
        ("[effect]\nghost_fade_ms = -1\n", "ghost_fade_ms"),
        ("[performance]\nmax_duration_ms = 20\n", "max_duration_ms"),
        ('[trigger]\nkeys = "alt++tab"\n', "keys"),
        ('[trigger]\nkeys = ""\n', "keys"),
        ("[general]\nunknown_key = 1\n", "unknown_key"),
        ("[nope]\nx = 1\n", "nope"),
        ("not_a_table = 1\n", "not_a_table"),
    ],
)
def test_invalid_values_raise_config_error(snippet: str, match: str) -> None:
    with pytest.raises(ConfigError, match=match):
        parse_config(tomllib.loads(snippet))


def test_default_config_path_honours_xdg(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert default_config_path() == tmp_path / "getabflop" / "config.toml"


# ---------------------------------------------------------------------------
# resolve_duration_ms
# ---------------------------------------------------------------------------


def test_duration_default() -> None:
    assert resolve_duration_ms(Config()) == 180


def test_duration_disabled_returns_zero() -> None:
    config = replace(Config(), general=replace(Config().general, enabled=False))
    assert resolve_duration_ms(config, animation_factor=1.0) == 0


def test_duration_respects_kde_factor() -> None:
    config = Config()
    assert resolve_duration_ms(config, animation_factor=0.5) == 90
    assert resolve_duration_ms(config, animation_factor=0.0) == 0


def test_duration_ignores_kde_factor_when_configured() -> None:
    general = replace(Config().general, respect_kde_animation_speed=False)
    config = replace(Config(), general=general)
    assert resolve_duration_ms(config, animation_factor=0.25) == 180


def test_duration_is_capped_by_max_duration() -> None:
    config = Config()
    # 180 * 2.0 = 360 -> capped at 320
    assert resolve_duration_ms(config, animation_factor=2.0) == 320


def test_duration_compresses_on_repeat() -> None:
    config = Config()
    assert resolve_duration_ms(config, repeats=1) == round(180 * 0.75)
    assert resolve_duration_ms(config, repeats=2) == round(180 * 0.75**2)


def test_duration_compression_has_a_floor() -> None:
    config = Config()
    assert resolve_duration_ms(config, repeats=10) == 60


def test_duration_compression_can_be_disabled() -> None:
    performance = replace(Config().performance, compress_on_repeat=False)
    config = replace(Config(), performance=performance)
    assert resolve_duration_ms(config, repeats=5) == 180
