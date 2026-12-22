from __future__ import annotations

import atexit
import threading

try:
    import AppKit
    from Foundation import NSMakeRange, NSNotFound
except Exception:
    AppKit = None
    NSMakeRange = None
    NSNotFound = 0x7FFFFFFFFFFFFFFF

if AppKit is None:
    from ..linux import spellcheck as _fallback
else:
    _fallback = None

_TAGS = {
    "ar": "ar_SA",
    "be": "be_BY",
    "bg": "bg_BG",
    "cs": "cs_CZ",
    "da": "da_DK",
    "de": "de_DE",
    "el": "el_GR",
    "en": "en_US",
    "es": "es_ES",
    "fi": "fi_FI",
    "fr": "fr_FR",
    "he": "he_IL",
    "hi": "hi_IN",
    "hr": "hr_HR",
    "hu": "hu_HU",
    "id": "id_ID",
    "it": "it_IT",
    "ja": "ja_JP",
    "ka": "ka_GE",
    "kk": "kk_KZ",
    "ko": "ko_KR",
    "ms": "ms_MY",
    "nb": "nb_NO",
    "nl": "nl_NL",
    "no": "nb_NO",
    "pl": "pl_PL",
    "pt": "pt_BR",
    "pt-BR": "pt_BR",
    "ro": "ro_RO",
    "ru": "ru_RU",
    "sk": "sk_SK",
    "sl": "sl_SI",
    "sr": "sr_RS",
    "sv": "sv_SE",
    "th": "th_TH",
    "tr": "tr_TR",
    "uk": "uk_UA",
    "vi": "vi_VN",
    "zh": "zh_CN",
    "zh-TW": "zh_TW",
}


def available() -> bool:
    if AppKit is not None:
        return True
    return _fallback is not None and _fallback.available()


def language_tag(code: str) -> str:
    if _fallback is not None:
        return _fallback.language_tag(code)
    return _TAGS.get(code, _TAGS.get(code.lower(), code))


class SpellChecker:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._languages: list[str] | None = None
        self._resolved: dict[str, str | None] = {}
        self._cache: dict[tuple[str, str], bool] = {}
        self._fallback = _fallback.SpellChecker() if _fallback is not None else None

    def _available(self) -> list[str]:
        if self._languages is None:
            try:
                checker = AppKit.NSSpellChecker.sharedSpellChecker()
                self._languages = [str(item) for item in (checker.availableLanguages() or [])]
            except Exception:
                self._languages = []
        return self._languages

    def _language(self, code: str) -> str | None:
        if code in self._resolved:
            return self._resolved[code]
        available = self._available()
        if not available:
            self._resolved[code] = None
            return None

        tag = language_tag(code)
        lowered = {item.lower(): item for item in available}
        candidates = [tag, tag.replace("_", "-"), tag.split("_")[0]]
        result = None
        for candidate in candidates:
            low = candidate.lower()
            if low in lowered:
                result = lowered[low]
                break
        if result is None:
            base = tag.split("_")[0].split("-")[0].lower()
            for item in available:
                low = item.lower()
                if low == base or low.startswith(base + "_") or low.startswith(base + "-"):
                    result = item
                    break
        self._resolved[code] = result
        return result

    def supported(self, code: str) -> bool:
        if self._fallback is not None:
            return self._fallback.supported(code)
        with self._lock:
            return self._language(code) is not None

    def is_misspelled(self, word: str, code: str) -> bool:
        if self._fallback is not None:
            return self._fallback.is_misspelled(word, code)
        if not word:
            return False
        with self._lock:
            language = self._language(code)
            if language is None:
                return False
            key = (language, word)
            cached = self._cache.get(key)
            if cached is not None:
                return cached
            try:
                checker = AppKit.NSSpellChecker.sharedSpellChecker()
                location, length = checker.checkSpellingOfString_startingAt_language_wrap_inSpellDocumentWithTag_wordCount_(
                    word, 0, language, False, 0, None
                )
                result = location != NSNotFound and length > 0
            except Exception:
                result = False
            if len(self._cache) > 20000:
                self._cache.clear()
            self._cache[key] = result
            return result

    def suggestions(self, word: str, code: str, limit: int = 5) -> list[str]:
        if self._fallback is not None:
            return self._fallback.suggestions(word, code, limit)
        with self._lock:
            language = self._language(code)
            if language is None:
                return []
            try:
                checker = AppKit.NSSpellChecker.sharedSpellChecker()
                guesses = checker.guessesForWordRange_inString_language_inSpellDocumentWithTag_(
                    NSMakeRange(0, len(word)), word, language, 0
                )
            except Exception:
                return []
            if not guesses:
                return []
            return [str(item) for item in guesses][:limit]

    def close(self) -> None:
        if self._fallback is not None:
            self._fallback.close()
            return
        with self._lock:
            self._resolved.clear()
            self._cache.clear()


checker = SpellChecker()
atexit.register(checker.close)
