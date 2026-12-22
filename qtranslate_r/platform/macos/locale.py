from __future__ import annotations

import os
import re
import subprocess

_QUOTED = re.compile(r'"([^"]+)"')


def _code(value: str) -> str | None:
    raw = value.strip().split(".")[0].split("@")[0].replace("-", "_")
    if not raw or raw in {"C", "POSIX"}:
        return None
    parts = raw.split("_")
    language = parts[0].lower()
    if not language or not language.isalpha():
        return None
    if len(parts) > 1 and language == "pt" and parts[1].upper() == "BR":
        return "pt-BR"
    return language


def _apple_languages() -> str | None:
    try:
        result = subprocess.run(
            ["defaults", "read", "-g", "AppleLanguages"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    match = _QUOTED.search(result.stdout)
    return match.group(1) if match else None


def ui_language() -> str | None:
    value = _apple_languages()
    if value:
        code = _code(value)
        if code:
            return code
    for variable in ("AppleLocale", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable)
        if value:
            code = _code(value)
            if code:
                return code
    return None
