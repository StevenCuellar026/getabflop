"""Environment diagnostics for ``getabflop doctor``.

The X11-specific checks are imported lazily so this module can be imported,
tested and run on Windows during development.
"""

from __future__ import annotations

import contextlib
import importlib.metadata
import importlib.util
import os
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from .config import ConfigError, default_config_path, load_config

OK = "OK"
WARN = "WARN"
FAIL = "FAIL"

_STATUS_ORDER = {OK: 0, WARN: 1, FAIL: 2}


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    detail: str


def _is_linux() -> bool:
    return sys.platform.startswith("linux")


def _distro_pretty_name() -> str | None:
    try:
        text = Path("/etc/os-release").read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip().strip('"')
    return None


def _package_version(dist: str) -> str | None:
    try:
        return importlib.metadata.version(dist)
    except importlib.metadata.PackageNotFoundError:
        return None


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------


def _session_checks() -> tuple[list[CheckResult], bool]:
    """Check platform/session. Returns (results, should_run_x11_checks)."""
    results: list[CheckResult] = []
    session = os.environ.get("XDG_SESSION_TYPE", "").strip().lower()
    display = os.environ.get("DISPLAY", "").strip()
    has_display = bool(display)

    if not _is_linux():
        detail = (
            f"{platform.system()} {platform.release()} — desarrollo; los checks de X11 se omiten"
        )
        results.append(CheckResult("Sesión", WARN, detail))
        return results, False

    distro = _distro_pretty_name() or "Linux"
    if session == "x11" and has_display:
        results.append(CheckResult("Sesión", OK, f"{distro} · X11 · DISPLAY={display}"))
        return results, True

    if session == "wayland" or os.environ.get("WAYLAND_DISPLAY"):
        detail = (
            f"{distro} · Wayland detectado. getabflop solo funciona en la sesión X11 de "
            "Plasma: elige 'Plasma (X11)' en la pantalla de inicio de sesión"
        )
        results.append(CheckResult("Sesión", FAIL, detail))
    elif session == "x11" and not has_display:
        results.append(
            CheckResult("Sesión", FAIL, "XDG_SESSION_TYPE=x11 pero DISPLAY no está definido")
        )
    elif not session:
        results.append(
            CheckResult(
                "Sesión",
                FAIL,
                "XDG_SESSION_TYPE no está definido; ejecuta getabflop desde tu sesión gráfica",
            )
        )
    else:
        results.append(CheckResult("Sesión", FAIL, f"sesión no soportada: {session!r}"))
    return results, False


def _python_xlib_check() -> tuple[list[CheckResult], bool]:
    if importlib.util.find_spec("Xlib") is None:
        return [CheckResult("python-xlib", FAIL, "no instalado")], False
    version = _package_version("python-xlib") or "?"
    return [CheckResult("python-xlib", OK, f"v{version}")], True


def _x11_checks() -> list[CheckResult]:
    """Checks that need a live X server. Only call when DISPLAY is usable."""
    results: list[CheckResult] = []
    xlib_results, ok = _python_xlib_check()
    results.extend(xlib_results)
    if not ok:
        return results

    from Xlib import X, display

    try:
        d = display.Display()
    except Exception as exc:
        results.append(CheckResult("Conexión X11", FAIL, f"no se pudo abrir el display: {exc}"))
        return results
    results.append(CheckResult("Conexión X11", OK, f"DISPLAY={os.environ.get('DISPLAY', '')}"))

    try:
        results.extend(_x11_server_checks(d, X, display))
    finally:
        with contextlib.suppress(Exception):
            d.close()
    return results


def _x11_server_checks(d: object, X: object, display_module: object) -> list[CheckResult]:
    results: list[CheckResult] = []

    # RECORD extension — needed to observe Alt+Tab without grabbing it.
    try:
        record_ext = d.query_extension("RECORD")  # type: ignore[attr-defined]
        if record_ext is not None and record_ext.present:
            results.append(CheckResult("Extensión RECORD", OK, f"opcode {record_ext.major_opcode}"))
        else:
            results.append(
                CheckResult("Extensión RECORD", FAIL, "ausente; no se puede observar Alt+Tab")
            )
    except Exception as exc:
        results.append(CheckResult("Extensión RECORD", FAIL, str(exc)))

    # Composite extension + a live compositing manager (_NET_WM_CM_S0 owner).
    try:
        comp_ext = d.query_extension("Composite")  # type: ignore[attr-defined]
        owner = d.screen().root.get_selection_owner(  # type: ignore[attr-defined]
            d.intern_atom("_NET_WM_CM_S0")  # type: ignore[attr-defined]
        )
        owner_id = getattr(owner, "id", owner) or 0
        if comp_ext is None or not comp_ext.present:
            results.append(CheckResult("Compositing", FAIL, "extensión Composite ausente"))
        elif not owner_id:
            results.append(
                CheckResult(
                    "Compositing",
                    FAIL,
                    "no hay compositor activo (_NET_WM_CM_S0 sin dueño); activa el "
                    "compositing de KDE",
                )
            )
        else:
            results.append(CheckResult("Compositing", OK, "compositor activo"))
    except Exception as exc:
        results.append(CheckResult("Compositing", WARN, f"no se pudo comprobar: {exc}"))

    # Window manager name via EWMH.
    try:
        root = d.screen().root  # type: ignore[attr-defined]
        check = root.get_full_property(
            d.intern_atom("_NET_SUPPORTING_WM_CHECK"),
            X.AnyPropertyType,  # type: ignore[attr-defined]
        )
        wm_name: str | None = None
        if check is not None and len(check.value):
            wm_window = d.create_resource_object("window", check.value[0])  # type: ignore[attr-defined]
            name_prop = wm_window.get_full_property(
                d.intern_atom("_NET_WM_NAME"),
                0,  # type: ignore[attr-defined]
            )
            if name_prop is not None and name_prop.value:
                raw = name_prop.value
                wm_name = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
        if wm_name:
            results.append(CheckResult("Gestor de ventanas", OK, wm_name))
        else:
            results.append(
                CheckResult(
                    "Gestor de ventanas",
                    WARN,
                    "no se pudo leer _NET_WM_NAME (¿KWin no ha arrancado?)",
                )
            )
    except Exception as exc:
        results.append(CheckResult("Gestor de ventanas", WARN, f"no se pudo comprobar: {exc}"))

    # Screen geometry.
    try:
        screen = d.screen()  # type: ignore[attr-defined]
        results.append(
            CheckResult(
                "Pantalla",
                OK,
                f"{screen.width_in_pixels}x{screen.height_in_pixels} px",
            )
        )
    except Exception as exc:
        results.append(CheckResult("Pantalla", WARN, f"no se pudo consultar: {exc}"))

    return results


def _pyside6_check(*, required: bool) -> CheckResult:
    if importlib.util.find_spec("PySide6") is None:
        status = FAIL if required else WARN
        return CheckResult("PySide6", status, "no instalado en este entorno")
    try:
        import PySide6

        version = getattr(PySide6, "__version__", None) or _package_version("PySide6") or "?"
    except Exception as exc:
        return CheckResult("PySide6", FAIL, f"instalado pero no importa: {exc}")
    return CheckResult("PySide6", OK, f"v{version}")


def _config_check(config_path: str | os.PathLike[str] | None) -> CheckResult:
    path = Path(config_path) if config_path is not None else default_config_path()
    try:
        load_config(path)
    except ConfigError as exc:
        return CheckResult("Configuración", FAIL, str(exc))
    if path.exists():
        return CheckResult("Configuración", OK, str(path))
    return CheckResult("Configuración", OK, f"valores por defecto ({path} aún no existe)")


# ---------------------------------------------------------------------------
# Runner / formatter
# ---------------------------------------------------------------------------


def run_checks(config_path: str | os.PathLike[str] | None = None) -> list[CheckResult]:
    """Run every diagnostic check and return the results in display order."""
    results, run_x11 = _session_checks()
    if run_x11:
        results.extend(_x11_checks())
    results.append(_pyside6_check(required=run_x11))
    results.append(_config_check(config_path))
    return results


def exit_code(results: list[CheckResult]) -> int:
    return 1 if any(r.status == FAIL for r in results) else 0


def format_results(results: list[CheckResult]) -> str:
    """Render results as an aligned plain-text table (ASCII only)."""
    width = max((len(r.name) for r in results), default=0)
    lines = []
    for r in results:
        badge = f"[{r.status:^4}]"
        lines.append(f"{badge} {r.name.ljust(width)}  {r.detail}")
    return "\n".join(lines)


def run_doctor(
    config_path: str | os.PathLike[str] | None = None,
    out: TextIO | None = None,
) -> int:
    """Print the diagnostic report and return the process exit code."""
    stream = out if out is not None else sys.stdout
    results = run_checks(config_path)

    print(f"getabflop doctor — {platform.system()} {platform.release()}", file=stream)
    print(file=stream)
    print(format_results(results), file=stream)
    print(file=stream)

    counts = {status: 0 for status in (OK, WARN, FAIL)}
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
    print(
        f"Resumen: {counts[OK]} OK · {counts[WARN]} WARN · {counts[FAIL]} FAIL",
        file=stream,
    )

    worst = max((_STATUS_ORDER.get(r.status, 0) for r in results), default=0)
    if worst == _STATUS_ORDER[FAIL]:
        print(
            "Hay comprobaciones en FAIL: corrige lo indicado antes de continuar.",
            file=stream,
        )
    return exit_code(results)
