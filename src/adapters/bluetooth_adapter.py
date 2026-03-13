from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from PyQt6.QtCore import QObject, pyqtSignal


@dataclass(frozen=True)
class BluetoothConfig:
    device_name: str = "Clink"
    service_uuid: str = "00001101-0000-1000-8000-00805F9B34FB"  # Standard SPP UUID
    discoverable: bool = True


class BluetoothAdapter(QObject):
    """Bluetooth adapter for device-to-device sync (placeholder implementation).
    
    Note: Full implementation requires pybluez which may have installation issues
    on some Windows systems. This is a framework ready for future implementation.
    """
    
    received = pyqtSignal(object)
    status_changed = pyqtSignal(str)
    device_discovered = pyqtSignal(str, str)  # name, address
    
    def __init__(self, device_id: str, config: BluetoothConfig) -> None:
        super().__init__()
        self._device_id = device_id
        self._config = config
        self._available = False
        self._connected = False
        
        # Check if bluetooth is available (pybluez not installed by default)
        try:
            import bluetooth
            self._available = True
        except ImportError:
            self._available = False
            self.status_changed.emit("unavailable: pybluez not installed")
    
    @property
    def device_id(self) -> str:
        return self._device_id
    
    @property
    def is_available(self) -> bool:
        return self._available
    
    def start_server(self) -> bool:
        """Start Bluetooth server (RFCOMM)."""
        if not self._available:
            self.status_changed.emit("error: bluetooth not available")
            return False
        
        self.status_changed.emit("server_starting")
        # TODO: Implement using bluetooth.BluetoothSocket
        self.status_changed.emit("server_started")
        return True
    
    def start_discovery(self) -> None:
        """Discover nearby Bluetooth devices."""
        if not self._available:
            return
        
        self.status_changed.emit("discovering")
        # TODO: Implement device discovery
        # devices = bluetooth.discover_devices(duration=8, lookup_names=True)
    
    def connect_to_device(self, address: str) -> bool:
        """Connect to a specific Bluetooth device."""
        if not self._available:
            return False
        
        self.status_changed.emit(f"connecting:{address}")
        # TODO: Implement connection
        return False
    
    def disconnect(self) -> None:
        """Disconnect from current device."""
        self._connected = False
        self.status_changed.emit("disconnected")
    
    def send(self, payload: dict[str, Any]) -> bool:
        """Send data to connected device."""
        if not self._available or not self._connected:
            return False
        
        # TODO: Implement sending via Bluetooth socket
        return False
    
    def is_connected(self) -> bool:
        return self._connected
