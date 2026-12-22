from __future__ import annotations

import re
import shutil
import subprocess
import threading

from ...domain.errors import ServiceError
from ...domain.language import language_name
from ...localization import tr
from ...services.base import TextToSpeech

_LOCALE = re.compile(r"^[a-z]{2,3}[_-][A-Za-z]{2,4}$")
_voices: list[tuple[str, str]] | None = None
_voices_lock = threading.Lock()


def available() -> bool:
    return shutil.which("say") is not None


def _parse_voices(output: str) -> list[tuple[str, str]]:
    voices: list[tuple[str, str]] = []
    for line in output.splitlines():
        head = line.split("#", 1)[0].strip()
        if not head:
            continue
        tokens = head.split()
        if len(tokens) < 2 or not _LOCALE.match(tokens[-1]):
            continue
        voices.append((" ".join(tokens[:-1]), tokens[-1].replace("-", "_")))
    return voices


def _load_voices() -> list[tuple[str, str]]:
    global _voices
    with _voices_lock:
        if _voices is not None:
            return _voices
        executable = shutil.which("say")
        if executable is None:
            _voices = []
            return _voices
        try:
            result = subprocess.run(
                [executable, "-v", "?"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            _voices = []
            return _voices
        _voices = _parse_voices(result.stdout) if result.returncode == 0 else []
        return _voices


def _voice_for(language: str) -> str | None:
    if not language:
        return None
    code = language.replace("-", "_").lower()
    base = code.split("_")[0]
    voices = _load_voices()
    for name, locale in voices:
        if locale.lower() == code:
            return name
    for name, locale in voices:
        if locale.lower().startswith(base + "_"):
            return name
    return None


class SystemTTS(TextToSpeech):
    id = "system-tts"

    @property
    def name(self) -> str:
        return tr("service.system_tts")

    def __init__(self) -> None:
        self._proc: subprocess.Popen | None = None
        self._stop: threading.Event | None = None
        self._lock = threading.Lock()

    def speak(self, text: str, language: str) -> None:
        if not text.strip():
            return

        executable = shutil.which("say")
        if executable is None:
            raise ServiceError(tr("errors.no_tts"), kind="unavailable")

        voice = _voice_for(language)
        if language and voice is None:
            raise ServiceError(
                tr("errors.tts_no_voice", language=language_name(language)),
                kind="unsupported",
            )

        command = [executable]
        if voice:
            command += ["-v", voice]

        stop = threading.Event()
        with self._lock:
            self._stop = stop
            self._proc = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            proc = self._proc
        try:
            _, error = proc.communicate(text.encode("utf-8"))
        finally:
            with self._lock:
                if self._proc is proc:
                    self._proc = None
                if self._stop is stop:
                    self._stop = None

        if stop.is_set():
            return
        if proc.returncode not in (0, None):
            detail = (error or b"").decode("utf-8", "replace").strip()
            raise ServiceError(
                tr("errors.speech", message=detail or f"exit {proc.returncode}"),
                kind="error",
            )

    def stop(self) -> None:
        with self._lock:
            stop = self._stop
            proc = self._proc
        if stop is not None:
            stop.set()
        if proc is not None and proc.poll() is None:
            proc.terminate()
