#!/usr/bin/env python3
"""Mambo — Mumble client entry point."""

import os
import sys
from pathlib import Path


def find_opus():
    """pymumble-rev needs libopus; on Windows take the opus.dll that ships with PyOgg."""
    if os.environ.get("PYMUMBLE_REV_LIBOPUS"):
        return
    here = Path(__file__).resolve().parent
    candidates = [here / "opus.dll", here / "mambo" / "resources" / "opus.dll"]
    try:
        import pyogg
        candidates.append(Path(pyogg.__file__).parent / "opus.dll")
    except ImportError:
        pass
    for c in candidates:
        if c.exists():
            os.environ["PYMUMBLE_REV_LIBOPUS"] = str(c)
            return


def main() -> int:
    try:
        from mambo.core import updater
        if updater.preflight():          # an update was applied: restart with a clean module state
            updater.relaunch()
    except SystemExit:
        raise
    except Exception as e:                # the updater must never stop the app from starting
        print(f"Mambo: updater error: {e}")
    find_opus()
    from mambo.qml_app import run
    return run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
