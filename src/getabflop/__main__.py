"""Command-line entry point for getabflop."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import __version__

# Commands that are announced in the CLI but arrive in later milestones.
_PENDING_COMMANDS = {
    "demo": "M2 (reproducción de efectos sobre una captura)",
    "daemon": "M3 (observación de Alt+Tab e integración con KWin)",
    "config": "M4 (gestión de la configuración)",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="getabflop",
        description=(
            "Animación personalizada al cambiar de ventana con Alt+Tab en KDE Plasma (X11)."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    sub = parser.add_subparsers(dest="command", metavar="<comando>", required=True)

    doctor = sub.add_parser(
        "doctor",
        help="diagnostica el entorno (sesión X11, RECORD, compositing, dependencias)",
    )
    doctor.add_argument(
        "--config",
        metavar="RUTA",
        default=None,
        help="ruta alternativa al config.toml",
    )

    snap = sub.add_parser(
        "snap",
        help="guarda un PNG de la ventana activa (útil para depurar la captura)",
    )
    snap.add_argument(
        "-o",
        "--output",
        metavar="RUTA",
        default=None,
        help="archivo de salida (por defecto: getabflop-snap.png)",
    )
    snap.add_argument(
        "--window",
        metavar="ID",
        type=_window_id,
        default=None,
        help="id de ventana en decimal o hexadecimal (por defecto: la activa)",
    )

    for name, milestone in _PENDING_COMMANDS.items():
        sub.add_parser(name, help=f"próximamente — {milestone}")

    return parser


def _window_id(value: str) -> int:
    from .snap import parse_window_id

    return parse_window_id(value)


def _cmd_doctor(args: argparse.Namespace) -> int:
    from .doctor import run_doctor

    return run_doctor(config_path=args.config)


def _cmd_snap(args: argparse.Namespace) -> int:
    from .snap import run_snap

    return run_snap(output=args.output, window_id=args.window)


def _cmd_pending(args: argparse.Namespace) -> int:
    milestone = _PENDING_COMMANDS[args.command]
    print(
        f"getabflop {args.command}: todavía no está implementado; llegará en {milestone}.",
        file=sys.stderr,
    )
    return 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return _cmd_doctor(args)
    if args.command == "snap":
        return _cmd_snap(args)
    return _cmd_pending(args)


if __name__ == "__main__":
    raise SystemExit(main())
