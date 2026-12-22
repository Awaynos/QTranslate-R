from __future__ import annotations

import shutil
import subprocess
import time

CAPTURE_TIMEOUT = 0.8
COMMAND_TIMEOUT = 2.0


def _run(
    args: list[str],
    data: bytes | None = None,
    *,
    capture: bool = True,
) -> subprocess.CompletedProcess | None:
    options = {
        "input": data,
        "timeout": COMMAND_TIMEOUT,
        "check": False,
    }
    if capture:
        options["capture_output"] = True
    else:
        options["stdout"] = subprocess.DEVNULL
        options["stderr"] = subprocess.DEVNULL
    try:
        return subprocess.run(args, **options)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _decode(result: subprocess.CompletedProcess | None) -> str | None:
    if result is None or result.returncode != 0:
        return None
    text = result.stdout.decode("utf-8", "replace")
    return text if text else None


def _clipboard_text() -> str | None:
    executable = shutil.which("pbpaste")
    if not executable:
        return None
    return _decode(_run([executable]))


def _send_shortcut(key: str) -> bool:
    executable = shutil.which("osascript")
    if not executable:
        return False
    script = f'tell application "System Events" to keystroke "{key}" using command down'
    result = _run([executable, "-e", script])
    return result is not None and result.returncode == 0


def copy_selection() -> bool:
    before = _clipboard_text()
    if not _send_shortcut("c"):
        return False
    deadline = time.time() + CAPTURE_TIMEOUT
    while time.time() < deadline:
        current = _clipboard_text()
        if current and current != before:
            return True
        time.sleep(0.05)
    current = _clipboard_text()
    return bool(current) and current != before


def capture_selection() -> str | None:
    return None


def set_clipboard(text: str) -> bool:
    executable = shutil.which("pbcopy")
    if not executable:
        return False
    result = _run([executable], text.encode("utf-8"), capture=False)
    return result is not None and result.returncode == 0


def paste_clipboard() -> None:
    _send_shortcut("v")
