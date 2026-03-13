from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from enum import IntEnum
from typing import Callable, Dict, Optional

from PyQt6.QtCore import QObject, pyqtSignal, QAbstractNativeEventFilter


class WindowsHotKeyManager(QObject):
    """Windows system-wide hotkey manager using RegisterHotKey API."""
    
    hotkey_triggered = pyqtSignal(int)
    
    # Windows API constants
    WM_HOTKEY = 0x0312
    MOD_ALT = 0x0001
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    MOD_WIN = 0x0008
    
    # Virtual key codes
    VK_MAP = {
        'F1': 0x70, 'F2': 0x71, 'F3': 0x72, 'F4': 0x73,
        'F5': 0x74, 'F6': 0x75, 'F7': 0x76, 'F8': 0x77,
        'F9': 0x78, 'F10': 0x79, 'F11': 0x7A, 'F12': 0x7B,
        'V': 0x56, 'C': 0x43, 'X': 0x58, 'Z': 0x5A,
        '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34, '5': 0x35,
        '6': 0x36, '7': 0x37, '8': 0x38, '9': 0x39, '0': 0x30,
    }
    
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._hotkeys: Dict[int, Callable[[], None]] = {}
        self._next_id = 1
        self._enabled = False
        
        # Windows API functions
        try:
            self._user32 = ctypes.windll.user32
            self._enabled = True
        except Exception:
            self._enabled = False
    
    def register_hotkey(
        self, 
        modifiers: list[str], 
        key: str, 
        callback: Callable[[], None]
    ) -> int | None:
        """Register a system-wide hotkey.
        
        Args:
            modifiers: List of 'ctrl', 'alt', 'shift', 'win'
            key: Key name like 'F1', 'V', 'C', etc.
            callback: Function to call when hotkey is pressed
            
        Returns:
            Hotkey ID if successful, None otherwise
        """
        if not self._enabled:
            return None
        
        # Build modifier flags
        mod_flags = 0
        for mod in modifiers:
            mod_lower = mod.lower()
            if mod_lower == 'alt':
                mod_flags |= self.MOD_ALT
            elif mod_lower == 'ctrl':
                mod_flags |= self.MOD_CONTROL
            elif mod_lower == 'shift':
                mod_flags |= self.MOD_SHIFT
            elif mod_lower == 'win':
                mod_flags |= self.MOD_WIN
        
        # Get virtual key code
        vk = self.VK_MAP.get(key.upper())
        if vk is None:
            return None
        
        hotkey_id = self._next_id
        self._next_id += 1
        
        # Register with Windows
        result = self._user32.RegisterHotKey(
            None,  # hWnd (None for application-wide)
            hotkey_id,
            mod_flags,
            vk
        )
        
        if result == 0:
            return None
        
        self._hotkeys[hotkey_id] = callback
        return hotkey_id
    
    def unregister_hotkey(self, hotkey_id: int) -> bool:
        """Unregister a hotkey."""
        if not self._enabled or hotkey_id not in self._hotkeys:
            return False
        
        result = self._user32.UnregisterHotKey(None, hotkey_id)
        if result != 0:
            del self._hotkeys[hotkey_id]
            return True
        return False
    
    def unregister_all(self) -> None:
        """Unregister all hotkeys."""
        for hotkey_id in list(self._hotkeys.keys()):
            self.unregister_hotkey(hotkey_id)
    
    def process_hotkey_message(self, msg) -> bool:
        """Process Windows message. Call this from nativeEventFilter.
        
        Returns True if message was handled.
        """
        if not self._enabled:
            return False
        
        if msg.message == self.WM_HOTKEY:
            hotkey_id = msg.lParam & 0xFFFF
            if hotkey_id in self._hotkeys:
                callback = self._hotkeys[hotkey_id]
                try:
                    callback()
                except Exception:
                    pass
                return True
        return False


class HotKeyEventFilter(QAbstractNativeEventFilter):
    """Event filter to catch Windows hotkey messages."""
    
    def __init__(self, hotkey_manager: WindowsHotKeyManager) -> None:
        super().__init__()
        self._hotkey_manager = hotkey_manager
    
    def nativeEventFilter(self, event_type, message):
        """Filter native events for hotkey messages."""
        if event_type == b"windows_generic_MSG" or event_type == b"windows_MSG":
            # Convert sip.voidptr to int for ctypes compatibility
            msg_ptr = int(message)
            msg = ctypes.cast(msg_ptr, ctypes.POINTER(wintypes.MSG)).contents
            if self._hotkey_manager.process_hotkey_message(msg):
                return True, 0
        return False, 0
