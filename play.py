#!/usr/bin/env python3
"""The Last Ninja: Lin-Fen - one-file launcher.

    python play.py           install what is missing, then start the game
    python play.py --test    install, run the unit tests, then start the game
    python play.py --check   install and run the tests only (no window)
    python play.py --setup   install dependencies only

Needs Python 3.10 or newer. Dependencies come from requirements.txt.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ROOT / "requirements.txt"
MIN_PYTHON = (3, 10)


def check_python() -> None:
    if sys.version_info < MIN_PYTHON:
        found = ".".join(str(v) for v in sys.version_info[:3])
        sys.exit(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required (found {found}).")


def install_dependencies() -> None:
    """Install pygame from requirements.txt when it is missing."""
    if importlib.util.find_spec("pygame") is not None:
        return
    print("Installing dependencies from requirements.txt ...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS)])


def run_tests() -> bool:
    print("Running unit tests ...")
    result = subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT)
    return result == 0


def launch_game() -> int:
    print("Starting The Last Ninja: Lin-Fen (Esc pauses, Enter starts) ...")
    return subprocess.call([sys.executable, str(ROOT / "main.py")], cwd=ROOT)


def main(argv: list[str]) -> int:
    known = {"--test", "--check", "--setup"}
    unknown = [a for a in argv if a not in known and a not in ("-h", "--help")]
    if unknown or any(a in ("-h", "--help") for a in argv):
        print(__doc__)
        return 0 if not unknown else 2

    check_python()
    install_dependencies()
    if "--setup" in argv:
        print("Dependencies are installed.")
        return 0
    if "--test" in argv or "--check" in argv:
        if not run_tests():
            print("Tests failed; not starting the game.")
            return 1
        print("All tests passed.")
        if "--check" in argv:
            return 0
    return launch_game()


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(0)
