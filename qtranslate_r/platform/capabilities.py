from __future__ import annotations

import shutil
import sys

from .base import Capabilities


def _linux() -> Capabilities:
    from .linux.env import session_type, tool_path
    from .linux.hotkey import available as hotkeys_available
    from .linux.spellcheck import available as spell_available

    clipboard = any(tool_path(name) for name in ("wl-paste", "xclip", "xsel"))
    injection = any(tool_path(name) for name in ("wtype", "ydotool", "xdotool"))
    screen = session_type() == "x11" or bool(tool_path("slurp") and tool_path("grim"))
    speech = any(tool_path(name) for name in ("spd-say", "espeak-ng", "espeak"))
    audio = any(tool_path(name) for name in ("ffplay", "mpv", "paplay"))
    return Capabilities(
        global_hotkeys=hotkeys_available(),
        selection_capture=clipboard,
        replace_selection=injection,
        screen_capture=screen,
        system_tts=speech,
        audio_playback=audio,
        spellcheck=spell_available(),
        tray=True,
    )


def _darwin() -> Capabilities:
    from .macos import audio, hotkey, speech
    from .macos.spellcheck import available as spell_available

    clipboard = bool(shutil.which("pbpaste") and shutil.which("pbcopy"))
    automation = bool(shutil.which("osascript"))
    return Capabilities(
        global_hotkeys=hotkey.available(),
        selection_capture=clipboard and automation,
        replace_selection=automation,
        screen_capture=bool(shutil.which("screencapture")),
        system_tts=speech.available(),
        audio_playback=audio.available(),
        spellcheck=spell_available(),
        tray=True,
    )


def capabilities() -> Capabilities:
    if sys.platform == "win32":
        return Capabilities(
            global_hotkeys=True,
            selection_capture=True,
            replace_selection=True,
            screen_capture=True,
            system_tts=True,
            audio_playback=True,
            spellcheck=True,
            tray=True,
        )
    if sys.platform == "darwin":
        return _darwin()
    return _linux()
