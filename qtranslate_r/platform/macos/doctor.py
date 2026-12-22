from __future__ import annotations

import platform as system_platform
import shutil
import sys

from ...config.paths import cache_dir, config_dir, data_dir
from ..capabilities import capabilities

_TOOLS = (
    "say",
    "afplay",
    "pbcopy",
    "pbpaste",
    "osascript",
    "screencapture",
    "tesseract",
)


def _module_available(name: str) -> bool:
    try:
        __import__(name)
    except Exception:
        return False
    return True


def report() -> list[str]:
    release = system_platform.mac_ver()[0] or "unknown"
    caps = capabilities()
    lines = [
        "QTranslate Remake: platform diagnostics",
        f"system: macOS {release} ({system_platform.machine()})",
        f"python: {sys.version.split()[0]}",
        "",
        "paths:",
        f"  data: {data_dir()}",
        f"  config: {config_dir()}",
        f"  cache: {cache_dir()}",
        "",
        "features:",
        f"  global_hotkeys: {'yes' if caps.global_hotkeys else 'no'}",
        f"  selection_capture: {'yes' if caps.selection_capture else 'no'}",
        f"  replace_selection: {'yes' if caps.replace_selection else 'no'}",
        f"  screen_capture: {'yes' if caps.screen_capture else 'no'}",
        f"  system_tts: {'yes' if caps.system_tts else 'no'}",
        f"  audio_playback: {'yes' if caps.audio_playback else 'no'}",
        f"  spellcheck: {'yes' if caps.spellcheck else 'no'}",
        f"  tray: {'yes' if caps.tray else 'no'}",
        "",
        "modules:",
        f"  Quartz: {'yes' if _module_available('Quartz') else 'no'}",
        f"  Vision: {'yes' if _module_available('Vision') else 'no'}",
        f"  AppKit: {'yes' if _module_available('AppKit') else 'no'}",
        "",
        "tools:",
    ]
    for name in _TOOLS:
        lines.append(f"  {name}: {shutil.which(name) or 'not found'}")
    return lines
