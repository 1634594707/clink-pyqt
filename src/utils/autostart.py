from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

import winreg


class WindowsAutoStartManager:
    """Manager for Windows startup/autostart functionality."""
    
    REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    APP_NAME = "Clink"
    
    def __init__(self, app_name: Optional[str] = None) -> None:
        self._app_name = app_name or self.APP_NAME
        self._executable_path = self._get_executable_path()
    
    def _get_executable_path(self) -> str:
        """Get the path to the executable or script."""
        if getattr(sys, 'frozen', False):
            # Running as compiled executable (PyInstaller)
            return sys.executable
        else:
            # Running as script
            main_script = Path(sys.argv[0]).resolve()
            return f'"{sys.executable}" "{main_script}"'
    
    def is_enabled(self) -> bool:
        """Check if autostart is currently enabled."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REGISTRY_KEY,
                0,
                winreg.KEY_READ
            ) as key:
                try:
                    value, _ = winreg.QueryValueEx(key, self._app_name)
                    return value == self._executable_path
                except FileNotFoundError:
                    return False
        except Exception:
            return False
    
    def enable(self) -> bool:
        """Enable autostart on Windows startup."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REGISTRY_KEY,
                0,
                winreg.KEY_WRITE
            ) as key:
                winreg.SetValueEx(
                    key,
                    self._app_name,
                    0,
                    winreg.REG_SZ,
                    self._executable_path
                )
            return True
        except Exception as e:
            print(f"Failed to enable autostart: {e}")
            return False
    
    def disable(self) -> bool:
        """Disable autostart on Windows startup."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REGISTRY_KEY,
                0,
                winreg.KEY_WRITE
            ) as key:
                try:
                    winreg.DeleteValue(key, self._app_name)
                    return True
                except FileNotFoundError:
                    return True  # Already disabled
        except Exception as e:
            print(f"Failed to disable autostart: {e}")
            return False
    
    def toggle(self) -> bool:
        """Toggle autostart state and return new state."""
        if self.is_enabled():
            return self.disable()
        else:
            return self.enable()
