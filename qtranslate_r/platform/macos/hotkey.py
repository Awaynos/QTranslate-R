from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Qt, Signal

from ...hotkeys import combination
from ..base import NullHotkey

try:
    import Quartz
except Exception:
    Quartz = None

_KEYS = {
    int(Qt.Key.Key_A): 0x00,
    int(Qt.Key.Key_S): 0x01,
    int(Qt.Key.Key_D): 0x02,
    int(Qt.Key.Key_F): 0x03,
    int(Qt.Key.Key_H): 0x04,
    int(Qt.Key.Key_G): 0x05,
    int(Qt.Key.Key_Z): 0x06,
    int(Qt.Key.Key_X): 0x07,
    int(Qt.Key.Key_C): 0x08,
    int(Qt.Key.Key_V): 0x09,
    int(Qt.Key.Key_B): 0x0B,
    int(Qt.Key.Key_Q): 0x0C,
    int(Qt.Key.Key_W): 0x0D,
    int(Qt.Key.Key_E): 0x0E,
    int(Qt.Key.Key_R): 0x0F,
    int(Qt.Key.Key_Y): 0x10,
    int(Qt.Key.Key_T): 0x11,
    int(Qt.Key.Key_1): 0x12,
    int(Qt.Key.Key_2): 0x13,
    int(Qt.Key.Key_3): 0x14,
    int(Qt.Key.Key_4): 0x15,
    int(Qt.Key.Key_6): 0x16,
    int(Qt.Key.Key_5): 0x17,
    int(Qt.Key.Key_Equal): 0x18,
    int(Qt.Key.Key_9): 0x19,
    int(Qt.Key.Key_7): 0x1A,
    int(Qt.Key.Key_Minus): 0x1B,
    int(Qt.Key.Key_8): 0x1C,
    int(Qt.Key.Key_0): 0x1D,
    int(Qt.Key.Key_BracketRight): 0x1E,
    int(Qt.Key.Key_O): 0x1F,
    int(Qt.Key.Key_U): 0x20,
    int(Qt.Key.Key_BracketLeft): 0x21,
    int(Qt.Key.Key_I): 0x22,
    int(Qt.Key.Key_P): 0x23,
    int(Qt.Key.Key_Return): 0x24,
    int(Qt.Key.Key_Enter): 0x24,
    int(Qt.Key.Key_L): 0x25,
    int(Qt.Key.Key_J): 0x26,
    int(Qt.Key.Key_Apostrophe): 0x27,
    int(Qt.Key.Key_K): 0x28,
    int(Qt.Key.Key_Semicolon): 0x29,
    int(Qt.Key.Key_Backslash): 0x2A,
    int(Qt.Key.Key_Comma): 0x2B,
    int(Qt.Key.Key_Slash): 0x2C,
    int(Qt.Key.Key_N): 0x2D,
    int(Qt.Key.Key_M): 0x2E,
    int(Qt.Key.Key_Period): 0x2F,
    int(Qt.Key.Key_Tab): 0x30,
    int(Qt.Key.Key_Space): 0x31,
    int(Qt.Key.Key_QuoteLeft): 0x32,
    int(Qt.Key.Key_Backspace): 0x33,
    int(Qt.Key.Key_Escape): 0x35,
    int(Qt.Key.Key_F1): 0x7A,
    int(Qt.Key.Key_F2): 0x78,
    int(Qt.Key.Key_F3): 0x63,
    int(Qt.Key.Key_F4): 0x76,
    int(Qt.Key.Key_F5): 0x60,
    int(Qt.Key.Key_F6): 0x61,
    int(Qt.Key.Key_F7): 0x62,
    int(Qt.Key.Key_F8): 0x64,
    int(Qt.Key.Key_F9): 0x65,
    int(Qt.Key.Key_F10): 0x6D,
    int(Qt.Key.Key_F11): 0x67,
    int(Qt.Key.Key_F12): 0x6F,
    int(Qt.Key.Key_Insert): 0x72,
    int(Qt.Key.Key_Home): 0x73,
    int(Qt.Key.Key_PageUp): 0x74,
    int(Qt.Key.Key_Delete): 0x75,
    int(Qt.Key.Key_PageDown): 0x79,
    int(Qt.Key.Key_End): 0x77,
    int(Qt.Key.Key_Left): 0x7B,
    int(Qt.Key.Key_Right): 0x7C,
    int(Qt.Key.Key_Down): 0x7D,
    int(Qt.Key.Key_Up): 0x7E,
}

_MODIFIER_MASK = (
    Quartz.kCGEventFlagMaskCommand
    | Quartz.kCGEventFlagMaskControl
    | Quartz.kCGEventFlagMaskAlternate
    | Quartz.kCGEventFlagMaskShift
) if Quartz is not None else 0


def virtual_key(qt_key: int) -> int | None:
    return _KEYS.get(int(qt_key))


def available() -> bool:
    return Quartz is not None


class _Emitter(QObject):
    activated = Signal()


class GlobalHotkey:
    def __init__(
        self,
        keycode: int,
        *,
        command: bool = False,
        control: bool = False,
        option: bool = False,
        shift: bool = False,
        hotkey_id: int = 1,
    ) -> None:
        self._keycode = keycode
        self._id = hotkey_id
        self._flags = 0
        if Quartz is not None:
            if command:
                self._flags |= Quartz.kCGEventFlagMaskCommand
            if control:
                self._flags |= Quartz.kCGEventFlagMaskControl
            if option:
                self._flags |= Quartz.kCGEventFlagMaskAlternate
            if shift:
                self._flags |= Quartz.kCGEventFlagMaskShift
        self._emitter = _Emitter()
        self._activated = self._emitter.activated
        self._registered = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def activated(self) -> Signal:
        return self._activated

    @property
    def registered(self) -> bool:
        return self._registered

    def start(self) -> None:
        if Quartz is None or self._thread is not None:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="macos-hotkey", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(1)
            self._thread = None

    def _callback(self, proxy, event_type, event, refcon):
        try:
            if event_type == Quartz.kCGEventKeyDown:
                keycode = Quartz.CGEventGetIntegerValueField(
                    event, Quartz.kCGKeyboardEventKeycode
                )
                flags = Quartz.CGEventGetFlags(event) & _MODIFIER_MASK
                if keycode == self._keycode and flags == self._flags:
                    self._activated.emit()
                    return None
        except Exception:
            pass
        return event

    def _run(self) -> None:
        mask = 1 << Quartz.kCGEventKeyDown
        tap = Quartz.CGEventTapCreate(
            Quartz.kCGSessionEventTap,
            Quartz.kCGHeadInsertEventTap,
            Quartz.kCGEventTapOptionDefault,
            mask,
            self._callback,
            None,
        )
        if tap is None:
            return

        source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
        loop = Quartz.CFRunLoopGetCurrent()
        Quartz.CFRunLoopAddSource(loop, source, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(tap, True)
        self._registered = True
        try:
            while not self._stop.is_set():
                Quartz.CFRunLoopRunInMode(Quartz.kCFRunLoopDefaultMode, 0.2, False)
        finally:
            Quartz.CGEventTapEnable(tap, False)
            Quartz.CFRunLoopRemoveSource(loop, source, Quartz.kCFRunLoopCommonModes)
            Quartz.CFMachPortInvalidate(tap)
            self._registered = False


def create_hotkey(sequence: str, hotkey_id: int):
    if Quartz is None:
        return NullHotkey()
    parsed = combination(sequence)
    if parsed is None:
        return NullHotkey()
    qt_key, ctrl, shift, alt, win = parsed
    keycode = virtual_key(qt_key)
    if keycode is None:
        return NullHotkey()
    return GlobalHotkey(
        keycode,
        command=ctrl,
        control=win,
        option=alt,
        shift=shift,
        hotkey_id=hotkey_id,
    )
