#!/usr/bin/env python3
"""Build script for Calcio Storico Fiorentino distribution.

Runs PyInstaller to create a standalone executable.
On macOS, also creates a .app bundle.
"""

import os
import shutil
import subprocess
import sys

GAME_NAME = "CalciStorico"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def clean():
    """Remove previous build artifacts."""
    for d in ("build", "dist"):
        path = os.path.join(PROJECT_DIR, d)
        if os.path.exists(path):
            shutil.rmtree(path)
            print(f"Cleaned {path}")


def build():
    """Run PyInstaller with the spec file."""
    spec_file = os.path.join(PROJECT_DIR, "calico.spec")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        spec_file,
    ]
    print(f"Running: {' '.join(cmd)}")
    subprocess.check_call(cmd)


def main():
    clean()
    build()
    print("\nBuild complete!")
    print(f"Output: {os.path.join(PROJECT_DIR, 'dist', GAME_NAME)}")


if __name__ == "__main__":
    main()
