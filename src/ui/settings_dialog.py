from __future__ import annotations

import socket

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from src.utils.autostart import WindowsAutoStartManager
from src.utils.config import Config


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None) -> None:
        super().__init__(parent)
        self._config = config

        self.setWindowTitle("Clink Settings")
        self.setModal(True)

        self._opacity = QDoubleSpinBox()
        self._opacity.setRange(0.1, 1.0)
        self._opacity.setSingleStep(0.05)
        self._opacity.setDecimals(2)
        self._opacity.setValue(float(self._config.get("ui.opacity", 0.95)))
        self._opacity.setFixedWidth(120)

        self._max_history = QSpinBox()
        self._max_history.setRange(1, 1000)
        self._max_history.setSingleStep(10)
        self._max_history.setValue(int(self._config.get("storage.max_history", 100)))
        self._max_history.setFixedWidth(120)

        self._wifi_host = QLineEdit(str(self._config.get("wifi.host", "0.0.0.0")))
        self._wifi_host.setFixedWidth(180)

        self._wifi_port = QSpinBox()
        self._wifi_port.setRange(1, 65535)
        self._wifi_port.setValue(int(self._config.get("wifi.port", 3001)))
        self._wifi_port.setFixedWidth(120)
        self._wifi_port.valueChanged.connect(self._refresh_connect_urls)

        self._peer_url = QLineEdit(str(self._config.get("wifi.peer_url", "")))
        self._peer_url.setPlaceholderText("http://<peer-ip>:3001")

        self._connect_urls = QComboBox()
        self._connect_urls.setMinimumWidth(240)
        self._refresh_connect_urls()

        self._copy_url_btn = QPushButton("Copy")
        self._copy_url_btn.clicked.connect(self._copy_connect_url)

        # Autostart checkbox
        self._autostart = QCheckBox("Start on Windows boot")
        self._autostart_manager = WindowsAutoStartManager()
        self._autostart.setChecked(self._autostart_manager.is_enabled())

        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        form.addRow("Opacity", self._opacity)
        form.addRow("Max History", self._max_history)
        form.addRow("WiFi Host", self._wifi_host)
        form.addRow("WiFi Port", self._wifi_port)
        self._set_peer_btn = QPushButton("Set Peer = Selected")
        self._set_peer_btn.clicked.connect(self._set_peer_from_selected)

        peer_row = QHBoxLayout()
        peer_row.setSpacing(8)
        peer_row.addWidget(self._peer_url, 1)
        peer_row.addWidget(self._set_peer_btn)
        form.addRow("Peer URL", peer_row)

        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        url_row.addWidget(self._connect_urls, 1)
        url_row.addWidget(self._copy_url_btn)
        form.addRow("Connect URL", url_row)
        form.addRow("", self._autostart)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.setSpacing(12)
        layout.addLayout(form)
        layout.addWidget(buttons)

        self.setLayout(layout)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.setStyleSheet(
            """
            QDialog {
                background: #ffffff;
            }
            QLabel {
                color: #111827;
                font-size: 12px;
            }
            QDoubleSpinBox, QSpinBox {
                padding: 6px 8px;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                background: #ffffff;
                selection-background-color: #2563eb;
            }
            QLineEdit {
                padding: 6px 8px;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                background: #ffffff;
                selection-background-color: #2563eb;
            }
            QComboBox {
                padding: 6px 8px;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                background: #ffffff;
                selection-background-color: #2563eb;
            }
            QDoubleSpinBox:focus, QSpinBox:focus {
                border: 1px solid #2563eb;
            }
            QLineEdit:focus {
                border: 1px solid #2563eb;
            }
            QComboBox:focus {
                border: 1px solid #2563eb;
            }
            QDialogButtonBox QPushButton {
                min-width: 84px;
                padding: 7px 12px;
                border-radius: 8px;
                border: 1px solid #e5e7eb;
                background: #f9fafb;
            }
            QDialogButtonBox QPushButton:hover {
                background: #f3f4f6;
            }
            QPushButton {
                padding: 7px 12px;
                border-radius: 8px;
                border: 1px solid #e5e7eb;
                background: #f9fafb;
            }
            QPushButton:hover {
                background: #f3f4f6;
            }
            """
        )

    def apply(self) -> None:
        self._config.set("ui.opacity", float(self._opacity.value()))
        self._config.set("storage.max_history", int(self._max_history.value()))
        self._config.set("wifi.host", str(self._wifi_host.text()).strip() or "0.0.0.0")
        self._config.set("wifi.port", int(self._wifi_port.value()))
        self._config.set("wifi.peer_url", str(self._peer_url.text()).strip())
        
        # Handle autostart
        autostart_enabled = self._autostart.isChecked()
        if autostart_enabled != self._autostart_manager.is_enabled():
            if autostart_enabled:
                self._autostart_manager.enable()
            else:
                self._autostart_manager.disable()

    @property
    def opacity(self) -> float:
        return float(self._opacity.value())

    @property
    def max_history(self) -> int:
        return int(self._max_history.value())

    def _copy_connect_url(self) -> None:
        selected = str(self._connect_urls.currentText()).strip()
        if not selected:
            return
        from PyQt6.QtWidgets import QApplication

        QApplication.clipboard().setText(selected)

    def _set_peer_from_selected(self) -> None:
        selected = str(self._connect_urls.currentText()).strip()
        if not selected:
            return
        self._peer_url.setText(selected)

    def _refresh_connect_urls(self) -> None:
        urls = self._build_connect_urls(int(self._wifi_port.value()))
        items = [u.strip() for u in urls.split(";") if u.strip()]
        current = str(self._connect_urls.currentText()).strip()

        self._connect_urls.blockSignals(True)
        self._connect_urls.clear()
        self._connect_urls.addItems(items)
        if current and current in items:
            self._connect_urls.setCurrentText(current)
        self._connect_urls.blockSignals(False)

    def _build_connect_urls(self, port: int) -> str:
        ips: list[str] = []
        try:
            hostname = socket.gethostname()
            _, _, addrs = socket.gethostbyname_ex(hostname)
            for ip in addrs:
                if ip and not ip.startswith("127.") and ip not in ips:
                    ips.append(ip)
        except Exception:
            ips = []

        if not ips:
            ips = ["127.0.0.1"]

        return "; ".join([f"http://{ip}:{port}" for ip in ips])
