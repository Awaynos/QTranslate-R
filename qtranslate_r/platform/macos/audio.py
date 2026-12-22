from __future__ import annotations

import shutil
import subprocess
import threading
from pathlib import Path

from ...localization import tr
from ..base import AudioError

_lock = threading.Lock()
_proc: subprocess.Popen | None = None
_stopped = False


def available() -> bool:
    return shutil.which("afplay") is not None


def play_file(path: Path) -> None:
    global _proc, _stopped

    if not path.is_file():
        raise AudioError(tr("errors.file_not_found"))

    executable = shutil.which("afplay")
    if executable is None:
        raise AudioError(tr("errors.audio_playback"))

    with _lock:
        _stopped = False
        proc = subprocess.Popen(
            [executable, str(path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _proc = proc

    try:
        code = proc.wait()
    finally:
        with _lock:
            if _proc is proc:
                _proc = None

    with _lock:
        stopped = _stopped
    if stopped:
        return
    if code != 0:
        raise AudioError(f"exit {code}")


def stop_playback() -> None:
    global _stopped

    with _lock:
        _stopped = True
        proc = _proc
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
