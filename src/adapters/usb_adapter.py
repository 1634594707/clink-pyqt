from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from PyQt6.QtCore import QObject, pyqtSignal


@dataclass(frozen=True)
class USBConfig:
    vendor_id: Optional[int] = None  # USB vendor ID to filter
    product_id: Optional[int] = None  # USB product ID to filter
    auto_connect: bool = False


class USBAdapter(QObject):
    """USB adapter for wired device sync (placeholder implementation).
    
    Note: Full implementation requires pyusb which may need libusb installed.
    This is a framework ready for future implementation.
    """
    
    received = pyqtSignal(object)
    status_changed = pyqtSignal(str)
    device_connected = pyqtSignal(str)  # device identifier
    device_disconnected = pyqtSignal(str)
    
    def __init__(self, device_id: str, config: USBConfig) -> None:
        super().__init__()
        self._device_id = device_id
        self._config = config
        self._available = False
        self._connected_device: Optional[str] = None
        
        # Check if pyusb is available
        try:
            import usb.core
            import usb.util
            self._available = True
        except ImportError:
            self._available = False
            self.status_changed.emit("unavailable: pyusb not installed")
    
    @property
    def device_id(self) -> str:
        return self._device_id
    
    @property
    def is_available(self) -> bool:
        return self._available
    
    def start_monitoring(self) -> None:
        """Start monitoring for USB device connections."""
        if not self._available:
            self.status_changed.emit("error: usb not available")
            return
        
        self.status_changed.emit("monitoring_started")
        # TODO: Implement device monitoring thread
        # This would periodically check for devices matching vendor/product ID
    
    def scan_devices(self) -> list[tuple[int, int, str]]:
        """Scan for connected USB devices.
        
        Returns list of (vendor_id, product_id, serial_number) tuples.
        """
        if not self._available:
            return []
        
        devices = []
        try:
            import usb.core
            # Find all USB devices
            devs = usb.core.find(find_all=True)
            for dev in devs:
                try:
                    serial = usb.util.get_string(dev, dev.iSerialNumber) if dev.iSerialNumber else None
                    devices.append((dev.idVendor, dev.idProduct, serial or "unknown"))
                except Exception:
                    pass
        except Exception as e:
            self.status_changed.emit(f"scan_error:{e}")
        
        return devices
    
    def connect_device(self, vendor_id: int, product_id: int) -> bool:
        """Connect to a specific USB device."""
        if not self._available:
            return False
        
        self.status_changed.emit(f"connecting:{vendor_id:04x}:{product_id:04x}")
        # TODO: Implement USB device connection and endpoint setup
        return False
    
    def disconnect(self) -> None:
        """Disconnect from current USB device."""
        if self._connected_device:
            self._connected_device = None
            self.status_changed.emit("disconnected")
    
    def send(self, payload: dict[str, Any]) -> bool:
        """Send data via USB bulk transfer."""
        if not self._available or not self._connected_device:
            return False
        
        # TODO: Implement USB bulk transfer
        return False
    
    def is_connected(self) -> bool:
        return self._connected_device is not None
