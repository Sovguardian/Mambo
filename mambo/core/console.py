"""Optional console window (Windows only).

The app starts without one (run.bat uses pythonw); Settings > Interface can open a log console for debugging.
"""

import ctypes
import logging
import os
import sys

_saved = None        # (stdout, stderr) from before we attached a console
_handler = None


def available() -> bool:
    return sys.platform == "win32"


def gui_python() -> str:
    """python.exe -> pythonw.exe (same install), so autostart / protocol links / restarts do not flash a console."""
    exe = sys.executable
    if available() and exe.lower().endswith("python.exe"):
        w = exe[:-len("python.exe")] + "pythonw.exe"
        if os.path.exists(w):
            return w
    return exe


def apply(show: bool):
    """Startup only touches a console we would have to create; one the app was launched from is left alone."""
    if show:
        _show()


def set_visible(show: bool):
    _show() if show else _hide()


def _show():
    global _saved, _handler
    k = ctypes.windll.kernel32 if available() else None
    if k is None or k.GetConsoleWindow() or not k.AllocConsole():     # not Windows / already has one / failed
        return
    k.SetConsoleTitleW("Mambo")
    k.SetConsoleCtrlHandler(None, True)                              # Ctrl+C must not kill the app
    hwnd = k.GetConsoleWindow()
    if hwnd:                                                         # the X button would kill the process: remove it
        u = ctypes.windll.user32
        u.DeleteMenu(u.GetSystemMenu(hwnd, False), 0xF060, 0)        # SC_CLOSE
    out = open("CONOUT$", "w", encoding="utf-8", errors="replace")
    _saved = (sys.stdout, sys.stderr)
    sys.stdout = sys.stderr = out
    _handler = logging.StreamHandler(out)
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.getLogger().addHandler(_handler)


def _hide():
    global _saved, _handler
    if not available():
        return
    if _handler:
        logging.getLogger().removeHandler(_handler)
        _handler = None
    if _saved:
        sys.stdout, sys.stderr = _saved
        _saved = None
    ctypes.windll.kernel32.FreeConsole()
