#!/usr/bin/env python3
"""Build script for Calcio Storico Fiorentino distribution."""

import os
import platform
import shutil
import subprocess
import sys

GAME_NAME = "CalciStorico"
VERSION = "1.0.0-beta"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_platform_tag():
    """Return a platform tag for the archive name."""
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "darwin":
        return f"macos-{machine}"
    elif system == "windows":
        return "windows-x64"
    elif system == "linux":
        return "linux-x64"
    return f"{system}-{machine}"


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


def package():
    """Create a distributable archive."""
    tag = get_platform_tag()
    archive_name = f"{GAME_NAME}-{VERSION}-{tag}"
    dist_dir = os.path.join(PROJECT_DIR, "dist")

    system = platform.system()
    if system == "Darwin":
        # On macOS, zip the .app bundle
        app_path = os.path.join(dist_dir, f"{GAME_NAME}.app")
        source = os.path.basename(app_path) if os.path.exists(app_path) else GAME_NAME
        archive_path = os.path.join(dist_dir, archive_name)
        shutil.make_archive(archive_path, "zip", dist_dir, source)
        print(f"Created: {archive_path}.zip")
    elif system == "Windows":
        archive_path = os.path.join(dist_dir, archive_name)
        shutil.make_archive(archive_path, "zip", dist_dir, GAME_NAME)
        print(f"Created: {archive_path}.zip")
    else:
        # Linux: tar.gz
        import tarfile
        source_dir = os.path.join(dist_dir, GAME_NAME)
        archive_path = os.path.join(dist_dir, f"{archive_name}.tar.gz")
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(source_dir, arcname=GAME_NAME)
        print(f"Created: {archive_path}")


def main():
    clean()
    build()
    package()
    print("\nBuild complete!")


if __name__ == "__main__":
    main()
