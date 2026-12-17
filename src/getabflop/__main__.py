"""Command-line entry point for getabflop."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import __version__

# Commands that are announced in the CLI but arrive in later milestones.
_PENDING_COMMANDS = {
    "snap": "M1 (captura de la ventana activa)",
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

    for name, milestone in _PENDING_COMMANDS.items():
        sub.add_parser(name, help=f"próximamente — {milestone}")

    return parser


def _cmd_doctor(args: argparse.Namespace) -> int:
    from .doctor import run_doctor

    return run_doctor(config_path=args.config)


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
    return _cmd_pending(args)


if __name__ == "__main__":
    raise SystemExit(main())
