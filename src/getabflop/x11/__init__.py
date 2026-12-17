"""X11 backend (python-xlib).

Everything in this package requires an X server. Imports of ``Xlib`` must stay
inside functions/modules so the rest of getabflop can be imported and tested
on Windows during development.
"""

from __future__ import annotations

import os
import sys


def is_x11_session() -> bool:
    """True when running on Linux with an X11 session and DISPLAY set."""
    return (
        sys.platform.startswith("linux")
        and os.environ.get("XDG_SESSION_TYPE", "").lower() == "x11"
        and bool(os.environ.get("DISPLAY"))
    )
