"""Finds the programs watch_listen.py needs, on any computer. Own folder first, then the system."""
import os, shutil
from pathlib import Path

HOME = Path(os.environ.get("WATCH_LISTEN_DIR") or Path.home() / ".local/share/watch-listen")


def _find(*names):
    for n in names:
        hit = shutil.which(n, path=str(HOME)) or shutil.which(n)
        if hit:
            return hit
    return None


def ffmpeg():
    return _find("ffmpeg")


def whisper():
    return _find("whisper-cli", "whisper-cpp")


def model():
    found = sorted(HOME.glob("ggml-*.bin"), key=lambda p: p.stat().st_size)
    return str(found[-1]) if found else None
