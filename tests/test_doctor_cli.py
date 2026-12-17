from __future__ import annotations

import io

import pytest

from getabflop import __version__
from getabflop.__main__ import main
from getabflop.doctor import (
    FAIL,
    OK,
    WARN,
    CheckResult,
    exit_code,
    format_results,
    run_checks,
    run_doctor,
)


def test_run_checks_returns_valid_results() -> None:
    results = run_checks()
    assert results, "siempre debe haber al menos una comprobación"
    for result in results:
        assert isinstance(result, CheckResult)
        assert result.status in {OK, WARN, FAIL}
        assert result.name
        assert result.detail


def test_format_results_is_aligned() -> None:
    results = [
        CheckResult("Sesión", OK, "X11"),
        CheckResult("PySide6", FAIL, "no instalado"),
    ]
    lines = format_results(results).splitlines()
    assert lines == [
        "[ OK ] Sesión   X11",
        "[FAIL] PySide6  no instalado",
    ]


def test_exit_code() -> None:
    assert exit_code([CheckResult("a", OK, "")]) == 0
    assert exit_code([CheckResult("a", WARN, "")]) == 0
    assert exit_code([CheckResult("a", OK, ""), CheckResult("b", FAIL, "")]) == 1


def test_run_doctor_prints_summary() -> None:
    out = io.StringIO()
    code = run_doctor(out=out)
    text = out.getvalue()
    assert "getabflop doctor" in text
    assert "Resumen:" in text
    assert code in (0, 1)
    assert ("[FAIL]" in text) == (code == 1)


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_cli_pending_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["snap"]) == 2
    captured = capsys.readouterr()
    assert "snap" in captured.err
    assert "M1" in captured.err


def test_cli_doctor(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["doctor"])
    captured = capsys.readouterr()
    assert code in (0, 1)
    assert "Resumen:" in captured.out
