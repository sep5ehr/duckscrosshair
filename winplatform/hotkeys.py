"""Reliable Windows global keyboard and mouse shortcut handling."""

import logging
import sys
import threading
from dataclasses import dataclass
from typing import Callable, Dict, Optional

from PySide6.QtCore import QObject, Signal, QAbstractNativeEventFilter, QByteArray, QCoreApplication

logger = logging.getLogger(__name__)

WM_HOTKEY = 0x0312

VK_F1 = 0x70
VK_ESCAPE = 0x1B
VK_SPACE = 0x20
VK_TAB = 0x09
VK_RETURN = 0x0D
VK_BACK = 0x08
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_LEFT = 0x25
VK_UP = 0x26
VK_RIGHT = 0x27
VK_DOWN = 0x28
VK_HOME = 0x24
VK_END = 0x23
VK_PRIOR = 0x21
VK_NEXT = 0x22
VK_INSERT = 0x2D
VK_DELETE = 0x2E
VK_SNAPSHOT = 0x2C
VK_SCROLL = 0x91
VK_PAUSE = 0x13
VK_OEM_MINUS = 0xBD
VK_OEM_PLUS = 0xBB

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

MOUSE_BUTTON_NAMES = {
    "MOUSELEFT": "MouseLeft", "MB1": "MouseLeft", "LBUTTON": "MouseLeft",
    "MOUSERIGHT": "MouseRight", "MB2": "MouseRight", "RBUTTON": "MouseRight",
    "MOUSEMIDDLE": "MouseMiddle", "MB3": "MouseMiddle", "MBUTTON": "MouseMiddle",
    "MOUSEX1": "MouseX1", "MOUSE4": "MouseX1", "XBUTTON1": "MouseX1",
    "MOUSEX2": "MouseX2", "MOUSE5": "MouseX2", "XBUTTON2": "MouseX2",
}
MOUSE_BUTTON_VK = {
    "MouseLeft": 0x01, "MouseRight": 0x02, "MouseMiddle": 0x04,
    "MouseX1": 0x05, "MouseX2": 0x06,
}


@dataclass
class Hotkey:
    id: int
    key: int
    modifiers: int
    callback: Callable
    description: str = ""
    mouse_button: Optional[str] = None


class HotkeyFilter(QAbstractNativeEventFilter):
    """Translate WM_HOTKEY messages into manager callbacks."""

    def __init__(self, hotkey_manager):
        super().__init__()
        self.hotkey_manager = hotkey_manager

    def nativeEventFilter(self, eventType: QByteArray, message):
        if sys.platform != "win32":
            return False, 0
        try:
            from ctypes import wintypes, c_void_p, cast, POINTER
            raw_pointer = int(message) if hasattr(message, "__int__") else message
            msg = cast(c_void_p(raw_pointer), POINTER(wintypes.MSG)).contents
            if msg.message == WM_HOTKEY:
                self.hotkey_manager._handle_hotkey(int(msg.wParam))
                return True, 0
        except Exception:
            logger.exception("Failed to process native hotkey message")
        return False, 0


class HotkeyManager(QObject):
    """Manages system-wide shortcuts without injecting into other processes."""

    hotkey_triggered = Signal(int)
    mouse_hotkey_triggered = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hotkeys: Dict[int, Hotkey] = {}
        self._mouse_hotkeys: Dict[tuple, int] = {}
        self._next_id = 1
        self._filter = HotkeyFilter(self)
        self._registered = False
        self._mouse_stop = threading.Event()
        self._mouse_thread = None
        self.mouse_hotkey_triggered.connect(self._handle_hotkey)

        app = QCoreApplication.instance()
        if app is not None:
            app.installNativeEventFilter(self._filter)

    def parse_hotkey_string(self, hotkey_str: str) -> tuple[int, int]:
        key, modifiers, _mouse = self.parse_hotkey_string_ex(hotkey_str)
        return key, modifiers

    def parse_hotkey_string_ex(self, hotkey_str: str) -> tuple[int, int, Optional[str]]:
        """Parse strings such as Ctrl+Shift+F9 or Alt+MouseX1."""
        parts = [part.strip().upper() for part in (hotkey_str or "").split("+") if part.strip()]
        modifiers = 0
        key = 0
        mouse_button = None

        for part in parts:
            if part in ("CTRL", "CONTROL"):
                modifiers |= MOD_CONTROL
            elif part == "ALT":
                modifiers |= MOD_ALT
            elif part == "SHIFT":
                modifiers |= MOD_SHIFT
            elif part in ("WIN", "WINDOWS", "META"):
                modifiers |= MOD_WIN
            else:
                mouse = MOUSE_BUTTON_NAMES.get(part)
                if mouse:
                    mouse_button = mouse
                else:
                    key = self._parse_key(part)

        if mouse_button and key:
            return 0, modifiers, None
        return key, modifiers, mouse_button

    def _parse_key(self, key_str: str) -> int:
        key_map = {
            "ESC": VK_ESCAPE, "ESCAPE": VK_ESCAPE, "SPACE": VK_SPACE,
            "TAB": VK_TAB, "ENTER": VK_RETURN, "RETURN": VK_RETURN,
            "BACKSPACE": VK_BACK, "BACK": VK_BACK,
            "LEFT": VK_LEFT, "UP": VK_UP, "RIGHT": VK_RIGHT, "DOWN": VK_DOWN,
            "HOME": VK_HOME, "END": VK_END, "PAGEUP": VK_PRIOR, "PGUP": VK_PRIOR,
            "PAGEDOWN": VK_NEXT, "PGDN": VK_NEXT, "INSERT": VK_INSERT, "INS": VK_INSERT,
            "DELETE": VK_DELETE, "DEL": VK_DELETE, "PRINTSCREEN": VK_SNAPSHOT,
            "PRTSC": VK_SNAPSHOT, "SCROLLLOCK": VK_SCROLL, "PAUSE": VK_PAUSE,
            "MINUS": VK_OEM_MINUS, "EQUAL": VK_OEM_PLUS, "PLUS": VK_OEM_PLUS,
        }
        if len(key_str) == 1 and key_str.isalnum():
            return ord(key_str)
        if key_str.startswith("F") and key_str[1:].isdigit():
            number = int(key_str[1:])
            if 1 <= number <= 12:
                return VK_F1 + number - 1
        return key_map.get(key_str, 0)

    def register_hotkey(self, hotkey_str: str, callback: Callable, description: str = "") -> Optional[int]:
        if sys.platform != "win32":
            logger.warning("Global hotkeys are supported only on Windows")
            return None

        key, modifiers, mouse_button = self.parse_hotkey_string_ex(hotkey_str)
        if mouse_button:
            combo = (mouse_button, modifiers)
            if combo in self._mouse_hotkeys:
                logger.error("Mouse shortcut already registered: %s", hotkey_str)
                return None
            hotkey_id = self._next_id
            self._next_id += 1
            self._hotkeys[hotkey_id] = Hotkey(
                hotkey_id, MOUSE_BUTTON_VK[mouse_button], modifiers,
                callback, description or hotkey_str, mouse_button
            )
            self._mouse_hotkeys[combo] = hotkey_id
            self._start_mouse_polling()
            logger.info("Registered mouse shortcut: %s (id=%s)", hotkey_str, hotkey_id)
            return hotkey_id

        if key == 0:
            logger.error("Invalid shortcut: %s", hotkey_str)
            return None

        hotkey_id = self._next_id
        self._next_id += 1
        try:
            from ctypes import windll
            if not windll.user32.RegisterHotKey(None, hotkey_id, modifiers | MOD_NOREPEAT, key):
                error = windll.kernel32.GetLastError()
                logger.error("Could not register %s (Windows error %s)", hotkey_str, error)
                return None
            self._hotkeys[hotkey_id] = Hotkey(
                hotkey_id, key, modifiers, callback, description or hotkey_str
            )
            self._registered = True
            logger.info("Registered shortcut: %s (id=%s)", hotkey_str, hotkey_id)
            return hotkey_id
        except Exception:
            logger.exception("Exception registering shortcut %s", hotkey_str)
            return None

    def _start_mouse_polling(self):
        if self._mouse_thread and self._mouse_thread.is_alive():
            return
        self._mouse_stop.clear()
        self._mouse_thread = threading.Thread(
            target=self._mouse_poll_loop, name="DucksCrosshairMouseKeys", daemon=True
        )
        self._mouse_thread.start()

    def _mouse_poll_loop(self):
        if sys.platform != "win32":
            return
        from ctypes import windll
        previous = {name: False for name in MOUSE_BUTTON_VK}
        while not self._mouse_stop.wait(0.01):
            modifiers = self._current_mouse_modifiers()
            for name, vk in MOUSE_BUTTON_VK.items():
                pressed = bool(windll.user32.GetAsyncKeyState(vk) & 0x8000)
                if pressed and not previous[name]:
                    hotkey_id = self._mouse_hotkeys.get((name, modifiers))
                    if hotkey_id is not None:
                        self.mouse_hotkey_triggered.emit(hotkey_id)
                previous[name] = pressed

    def _current_mouse_modifiers(self) -> int:
        from ctypes import windll
        modifiers = 0
        if windll.user32.GetAsyncKeyState(VK_SHIFT) & 0x8000:
            modifiers |= MOD_SHIFT
        if windll.user32.GetAsyncKeyState(VK_CONTROL) & 0x8000:
            modifiers |= MOD_CONTROL
        if windll.user32.GetAsyncKeyState(VK_MENU) & 0x8000:
            modifiers |= MOD_ALT
        if (windll.user32.GetAsyncKeyState(VK_LWIN) & 0x8000 or
                windll.user32.GetAsyncKeyState(VK_RWIN) & 0x8000):
            modifiers |= MOD_WIN
        return modifiers

    def _stop_mouse_polling(self):
        self._mouse_stop.set()
        thread = self._mouse_thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=0.2)
        self._mouse_thread = None

    def unregister_hotkey(self, hotkey_id: int) -> bool:
        hotkey = self._hotkeys.get(hotkey_id)
        if hotkey is None:
            return False

        if hotkey.mouse_button:
            self._mouse_hotkeys.pop((hotkey.mouse_button, hotkey.modifiers), None)
            self._hotkeys.pop(hotkey_id, None)
            if not self._mouse_hotkeys:
                self._stop_mouse_polling()
            return True

        if sys.platform == "win32":
            try:
                from ctypes import windll
                windll.user32.UnregisterHotKey(None, hotkey_id)
            except Exception:
                logger.exception("Could not unregister shortcut id=%s", hotkey_id)
        self._hotkeys.pop(hotkey_id, None)
        return True

    def unregister_all(self):
        for hotkey_id in list(self._hotkeys):
            self.unregister_hotkey(hotkey_id)
        self._hotkeys.clear()
        self._mouse_hotkeys.clear()
        self._stop_mouse_polling()
        self._registered = False

    def _handle_hotkey(self, hotkey_id: int):
        hotkey = self._hotkeys.get(hotkey_id)
        if hotkey is None:
            return
        logger.debug("Shortcut triggered: %s (id=%s)", hotkey.description, hotkey_id)
        try:
            hotkey.callback()
        except Exception:
            logger.exception("Shortcut callback failed: %s", hotkey.description)
        self.hotkey_triggered.emit(hotkey_id)

    def get_registered_hotkeys(self) -> Dict[int, Hotkey]:
        return self._hotkeys.copy()

    def check_conflicts(self, hotkey_str: str) -> list[str]:
        key, modifiers, mouse = self.parse_hotkey_string_ex(hotkey_str)
        conflicts = []
        for hotkey in self._hotkeys.values():
            if mouse:
                if hotkey.mouse_button == mouse and hotkey.modifiers == modifiers:
                    conflicts.append(hotkey.description)
            elif not hotkey.mouse_button and key and hotkey.key == key and hotkey.modifiers == modifiers:
                conflicts.append(hotkey.description)
        return conflicts


_hotkey_manager: Optional[HotkeyManager] = None


def get_hotkey_manager() -> HotkeyManager:
    global _hotkey_manager
    if _hotkey_manager is None:
        _hotkey_manager = HotkeyManager()
    return _hotkey_manager


def cleanup_hotkeys():
    global _hotkey_manager
    if _hotkey_manager is not None:
        _hotkey_manager.unregister_all()
        _hotkey_manager = None
