"""Configuration loading, validation and timing helpers.

The config is a TOML file at ``$XDG_CONFIG_HOME/getabflop/config.toml``
(falling back to ``~/.config/getabflop/config.toml``). Every key is optional:
a missing file or missing keys fall back to the defaults defined here.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EFFECT_NAMES = ("push", "cover", "zoom", "fade")
DIRECTIONS = ("auto", "left", "right")

MIN_DURATION_MS = 40
MAX_DURATION_MS_LIMIT = 2000
MIN_FPS = 15
MAX_FPS = 240
MIN_GHOST_FADE_MS = 0
MAX_GHOST_FADE_MS = 500

REPEAT_DECAY = 0.75
REPEAT_FLOOR_MS = 60


class ConfigError(ValueError):
    """Raised when the configuration file is malformed or has invalid values."""


@dataclass(frozen=True)
class GeneralConfig:
    enabled: bool = True
    respect_kde_animation_speed: bool = True
    duration_ms: int = 180
    fps: int = 60


@dataclass(frozen=True)
class TriggerConfig:
    keys: str = "alt+tab"
    reverse_keys: str = "alt+shift+tab"
    same_app_keys: str = "alt+grave"
    cancel_keys: str = "escape"


@dataclass(frozen=True)
class EffectConfig:
    name: str = "push"
    direction: str = "auto"
    shadow: bool = True
    edge_highlight: bool = True
    ghost_fade_ms: int = 60


@dataclass(frozen=True)
class PerformanceConfig:
    compress_on_repeat: bool = True
    max_duration_ms: int = 320


@dataclass(frozen=True)
class Config:
    general: GeneralConfig = field(default_factory=GeneralConfig)
    trigger: TriggerConfig = field(default_factory=TriggerConfig)
    effect: EffectConfig = field(default_factory=EffectConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)


def default_config_path() -> Path:
    """Return the per-user config path, honouring ``XDG_CONFIG_HOME``."""
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "getabflop" / "config.toml"


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _section(data: dict[str, Any], name: str, allowed: tuple[str, ...]) -> dict[str, Any]:
    raw = data.get(name, {})
    if not isinstance(raw, dict):
        raise ConfigError(f"[{name}] debe ser una tabla TOML")
    unknown = sorted(set(raw) - set(allowed))
    if unknown:
        raise ConfigError(
            f"Claves desconocidas en [{name}]: {', '.join(unknown)} "
            f"(permitidas: {', '.join(allowed)})"
        )
    return raw


def _top_level_keys(data: dict[str, Any]) -> None:
    allowed = {"general", "trigger", "effect", "performance"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigError(
            f"Secciones desconocidas: {', '.join(unknown)} "
            f"(permitidas: {', '.join(sorted(allowed))})"
        )


def _bool(section: dict[str, Any], key: str, default: bool, where: str) -> bool:
    value = section.get(key, default)
    if not isinstance(value, bool):
        raise ConfigError(f"{where}.{key} debe ser true o false (recibido: {value!r})")
    return value


def _int(section: dict[str, Any], key: str, default: int, where: str, *, lo: int, hi: int) -> int:
    value = section.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{where}.{key} debe ser un entero (recibido: {value!r})")
    if not lo <= value <= hi:
        raise ConfigError(f"{where}.{key} debe estar entre {lo} y {hi} (recibido: {value!r})")
    return value


def _str(
    section: dict[str, Any],
    key: str,
    default: str,
    where: str,
    *,
    choices: tuple[str, ...] | None = None,
) -> str:
    value = section.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"{where}.{key} debe ser texto (recibido: {value!r})")
    normalized = value.strip().lower()
    if choices is not None and normalized not in choices:
        raise ConfigError(
            f"{where}.{key} debe ser uno de: {', '.join(choices)} (recibido: {value!r})"
        )
    if not normalized:
        raise ConfigError(f"{where}.{key} no puede estar vacío")
    return normalized


def _keys(section: dict[str, Any], key: str, default: str, where: str) -> str:
    value = section.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"{where}.{key} debe ser texto (recibido: {value!r})")
    tokens = [token.strip().lower() for token in value.split("+")]
    if not tokens or any(not token for token in tokens):
        raise ConfigError(
            f"{where}.{key} debe ser una combinación como 'alt+tab' (recibido: {value!r})"
        )
    return "+".join(tokens)


# ---------------------------------------------------------------------------
# Parsing / loading
# ---------------------------------------------------------------------------


def parse_config(data: dict[str, Any]) -> Config:
    """Validate a decoded TOML mapping and build a :class:`Config`."""
    _top_level_keys(data)

    g = _section(data, "general", ("enabled", "respect_kde_animation_speed", "duration_ms", "fps"))
    general = GeneralConfig(
        enabled=_bool(g, "enabled", True, "general"),
        respect_kde_animation_speed=_bool(g, "respect_kde_animation_speed", True, "general"),
        duration_ms=_int(
            g, "duration_ms", 180, "general", lo=MIN_DURATION_MS, hi=MAX_DURATION_MS_LIMIT
        ),
        fps=_int(g, "fps", 60, "general", lo=MIN_FPS, hi=MAX_FPS),
    )

    t = _section(data, "trigger", ("keys", "reverse_keys", "same_app_keys", "cancel_keys"))
    trigger = TriggerConfig(
        keys=_keys(t, "keys", "alt+tab", "trigger"),
        reverse_keys=_keys(t, "reverse_keys", "alt+shift+tab", "trigger"),
        same_app_keys=_keys(t, "same_app_keys", "alt+grave", "trigger"),
        cancel_keys=_keys(t, "cancel_keys", "escape", "trigger"),
    )

    e = _section(data, "effect", ("name", "direction", "shadow", "edge_highlight", "ghost_fade_ms"))
    effect = EffectConfig(
        name=_str(e, "name", "push", "effect", choices=EFFECT_NAMES),
        direction=_str(e, "direction", "auto", "effect", choices=DIRECTIONS),
        shadow=_bool(e, "shadow", True, "effect"),
        edge_highlight=_bool(e, "edge_highlight", True, "effect"),
        ghost_fade_ms=_int(
            e,
            "ghost_fade_ms",
            60,
            "effect",
            lo=MIN_GHOST_FADE_MS,
            hi=MAX_GHOST_FADE_MS,
        ),
    )

    p = _section(data, "performance", ("compress_on_repeat", "max_duration_ms"))
    performance = PerformanceConfig(
        compress_on_repeat=_bool(p, "compress_on_repeat", True, "performance"),
        max_duration_ms=_int(
            p,
            "max_duration_ms",
            320,
            "performance",
            lo=MIN_DURATION_MS,
            hi=MAX_DURATION_MS_LIMIT,
        ),
    )

    return Config(general=general, trigger=trigger, effect=effect, performance=performance)


def load_config(path: str | os.PathLike[str] | None = None) -> Config:
    """Load config from *path* (or the default location). Missing file -> defaults."""
    config_path = Path(path) if path is not None else default_config_path()
    try:
        raw = config_path.read_bytes()
    except FileNotFoundError:
        return Config()
    except OSError as exc:
        raise ConfigError(f"No se pudo leer {config_path}: {exc}") from exc

    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"TOML inválido en {config_path}: {exc}") from exc

    return parse_config(data)


# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------


def resolve_duration_ms(
    config: Config,
    *,
    animation_factor: float = 1.0,
    repeats: int = 0,
) -> int:
    """Return the effective animation duration in milliseconds.

    - Disabled in config or a KDE animation factor of 0 -> 0 ms.
    - ``animation_factor`` comes from ``kdeglobals`` (``AnimationDurationFactor``).
    - ``repeats`` is how many extra times the trigger fired in quick succession;
      each repeat shortens the animation, with a floor of 60 ms (never longer
      than the already-scaled duration).
    """
    if not config.general.enabled:
        return 0

    duration = float(config.general.duration_ms)
    if config.general.respect_kde_animation_speed:
        factor = max(0.0, float(animation_factor))
        if factor == 0.0:
            return 0
        duration *= factor

    if config.performance.compress_on_repeat and repeats > 0:
        floor = min(float(REPEAT_FLOOR_MS), duration)
        duration = max(floor, duration * (REPEAT_DECAY**repeats))

    duration = min(duration, float(config.performance.max_duration_ms))
    return round(duration)
