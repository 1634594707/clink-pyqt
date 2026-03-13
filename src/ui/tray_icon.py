from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QStyle, QSystemTrayIcon


class TrayIcon(QSystemTrayIcon):
    def __init__(
        self,
        app: QApplication,
        panel,
        on_settings: Callable[[], None] | None = None,
        on_library: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self._app = app
        self._panel = panel
        self._on_settings = on_settings
        self._on_library = on_library

        self.setIcon(app.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogInfoView))
        self.setToolTip("Clink")

        menu = QMenu()

        toggle_action = QAction("Show/Hide", self)
        toggle_action.triggered.connect(self._toggle_panel)
        menu.addAction(toggle_action)

        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self._settings)
        menu.addAction(settings_action)

        library_action = QAction("Library", self)
        library_action.triggered.connect(self._library)
        menu.addAction(library_action)

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._quit)
        menu.addAction(quit_action)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _toggle_panel(self) -> None:
        if self._panel.isVisible():
            self._panel.hide()
        else:
            self._panel.show()
            self._panel.raise_()
            self._panel.activateWindow()

    def _quit(self) -> None:
        self.hide()
        if self._panel is not None:
            self._panel.close()
        self._app.quit()

    def _settings(self) -> None:
        if self._on_settings is not None:
            self._on_settings()

    def _library(self) -> None:
        if self._on_library is not None:
            self._on_library()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._toggle_panel()
