from __future__ import annotations

import shutil
from pathlib import Path

from ...localization import tr
from ..base import OcrError

try:
    import Foundation
    import Vision
except Exception:
    Foundation = None
    Vision = None

_TAGS = {
    "ar": "ar-SA",
    "be": "be-BY",
    "bg": "bg-BG",
    "cs": "cs-CZ",
    "da": "da-DK",
    "de": "de-DE",
    "el": "el-GR",
    "en": "en-US",
    "es": "es-ES",
    "et": "et-EE",
    "fi": "fi-FI",
    "fr": "fr-FR",
    "he": "he-IL",
    "hi": "hi-IN",
    "hr": "hr-HR",
    "hu": "hu-HU",
    "id": "id-ID",
    "it": "it-IT",
    "ja": "ja-JP",
    "ka": "ka-GE",
    "kk": "kk-KZ",
    "ko": "ko-KR",
    "lt": "lt-LT",
    "lv": "lv-LV",
    "ms": "ms-MY",
    "nb": "nb-NO",
    "nl": "nl-NL",
    "no": "nb-NO",
    "pl": "pl-PL",
    "pt": "pt-BR",
    "ro": "ro-RO",
    "ru": "ru-RU",
    "sk": "sk-SK",
    "sl": "sl-SI",
    "sr": "sr-RS",
    "sv": "sv-SE",
    "th": "th-TH",
    "tr": "tr-TR",
    "uk": "uk-UA",
    "vi": "vi-VN",
    "zh": "zh-Hans",
    "zh-TW": "zh-Hant",
}

_DEFAULT_LANGUAGES = (
    "en-US",
    "ru-RU",
    "uk-UA",
    "de-DE",
    "fr-FR",
    "es-ES",
    "it-IT",
    "pt-BR",
    "zh-Hans",
    "zh-Hant",
    "ja-JP",
    "ko-KR",
)

_available: list[str] | None = None


def _tesseract():
    if Vision is not None or shutil.which("tesseract") is None:
        return None
    from ..linux import ocr as linux_ocr

    return linux_ocr


def language_tag(code: str) -> str:
    backend = _tesseract()
    if backend is not None:
        return backend.language_tag(code)
    return _TAGS.get(code, _TAGS.get(code.lower(), code))


def _vision_languages() -> list[str]:
    if Vision is None:
        return []
    try:
        request = Vision.VNRecognizeTextRequest.alloc().init()
        result = Vision.VNRecognizeTextRequest.supportedRecognitionLanguagesForTextRecognitionLevel_revision_error_(
            0, request.revision(), None
        )
    except Exception:
        return []
    if isinstance(result, tuple):
        result = result[0]
    return [str(item) for item in (result or [])]


def available_languages() -> list[str]:
    global _available
    if _available is None:
        backend = _tesseract()
        if backend is not None:
            _available = backend.available_languages()
        elif Vision is not None:
            _available = _vision_languages() or list(_DEFAULT_LANGUAGES)
        else:
            _available = []
    return _available


def pick_language(preferred: str = "") -> str:
    backend = _tesseract()
    if backend is not None:
        return backend.pick_language(preferred)

    languages = available_languages()
    if not languages:
        raise OcrError(tr("ocr.no_language"), kind="language")

    lowered = {item.lower(): item for item in languages}
    candidates = []
    if preferred:
        candidates.append(language_tag(preferred))
    candidates.append("en-US")

    for candidate in candidates:
        low = candidate.lower()
        if low in lowered:
            return lowered[low]
        base = low.split("-")[0]
        for key, value in lowered.items():
            if key.split("-")[0] == base:
                return value
    return languages[0]


def recognize(image_path: Path | str, preferred: str = "") -> tuple[str, str]:
    backend = _tesseract()
    if backend is not None:
        return backend.recognize(image_path, preferred)
    if Vision is None or Foundation is None:
        raise OcrError(tr("ocr.unavailable"), kind="unavailable")

    path = Path(image_path)
    if not path.is_file():
        raise OcrError(tr("errors.file_not_found"), kind="error")

    tag = pick_language(preferred)
    try:
        request = Vision.VNRecognizeTextRequest.alloc().init()
        request.setRecognitionLevel_(0)
        request.setRecognitionLanguages_([tag])
        request.setUsesLanguageCorrection_(True)
        url = Foundation.NSURL.fileURLWithPath_(str(path))
        handler = Vision.VNImageRequestHandler.alloc().initWithURLOptions_(url, None)
        result = handler.performRequests_error_([request], None)
    except Exception as exc:
        raise OcrError(tr("ocr.failed", message=str(exc) or tr("ocr.unavailable")), kind="error") from exc

    if isinstance(result, tuple):
        ok, error = result
    else:
        ok, error = bool(result), None
    if not ok:
        message = str(error) if error else tr("ocr.unavailable")
        raise OcrError(tr("ocr.failed", message=message), kind="error")

    lines = []
    for observation in request.results() or []:
        candidates = observation.topCandidates_(1)
        if candidates:
            lines.append(str(candidates[0].string()))
    return "\n".join(lines), tag
