"""Resolve asset paths for both development and PyInstaller-bundled builds."""

import os
import sys


def get_assets_dir() -> str:
    """Return the absolute path to the assets directory.

    When running from source: calico/assets/ relative to the package.
    When bundled by PyInstaller: assets/ relative to sys._MEIPASS.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "assets")
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
