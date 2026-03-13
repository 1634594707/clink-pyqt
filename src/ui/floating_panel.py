from __future__ import annotations

import base64

from PyQt6.QtCore import QBuffer, QIODevice, QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QMouseEvent, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src.storage.models import ClipboardEntry, ContentType


class FloatingPanel(QWidget):
    clear_requested = pyqtSignal()
    delete_requested = pyqtSignal(str)
    favorite_requested = pyqtSignal(str, bool)
    copy_requested = pyqtSignal(object)
    copy_plain_requested = pyqtSignal(object)
    clear_non_favorites_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    library_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, max_items: int = 100) -> None:
        super().__init__()
        self._drag_position: QPoint | None = None
        self._dragging = False
        self._max_items = max_items
        self._hover_preview_entry_id: str | None = None

        self._clipboard = QApplication.clipboard()

        self._setup_ui()
        self._setup_window()

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedSize(300, 400)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
            """
            QWidget#Card {
                background-color: rgba(255, 255, 255, 0.96);
                border-radius: 14px;
                border: 1px solid rgba(229, 231, 235, 0.55);
            }

            QLabel#Title {
                color: #111827;
                font-size: 12px;
                font-weight: 600;
            }

            QLabel#Status {
                color: rgba(17, 24, 39, 0.55);
                font-size: 11px;
            }

            QLineEdit#Search {
                padding: 6px 10px;
                border: 1px solid rgba(229, 231, 235, 0.95);
                border-radius: 10px;
                background: rgba(255, 255, 255, 0.92);
                font-size: 12px;
                color: #111827;
            }
            QLineEdit#Search:focus {
                border: 1px solid rgba(37, 99, 235, 0.9);
            }

            QPushButton#IconBtn {
                border-radius: 10px;
                border: none;
                background: transparent;
            }
            QPushButton#IconBtn:hover {
                background: rgba(37, 99, 235, 0.10);
            }
            QPushButton#IconBtn:pressed {
                background: rgba(37, 99, 235, 0.16);
            }

            QListWidget {
                border: none;
                background: transparent;
                outline: none;
                font-size: 12px;
                color: #111827;
            }
            QListWidget::item {
                margin: 2px 2px;
                padding: 8px 10px;
                border-radius: 10px;
            }
            QListWidget::item:hover {
                background-color: rgba(243, 244, 246, 0.9);
            }
            QListWidget::item:selected {
                background-color: rgba(37, 99, 235, 0.12);
            }

            QScrollBar:vertical {
                border: none;
                background: transparent;
                width: 10px;
                margin: 8px 2px 8px 0px;
            }
            QScrollBar::handle:vertical {
                background: rgba(17, 24, 39, 0.18);
                border-radius: 5px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(17, 24, 39, 0.28);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
            """
        )

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        self._card = QFrame()
        self._card.setObjectName("Card")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 10)
        shadow.setColor(Qt.GlobalColor.black)
        shadow.setEnabled(True)
        self._card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(10, 10, 10, 10)
        card_layout.setSpacing(8)

        self._header = QFrame()
        header_layout = QHBoxLayout(self._header)
        header_layout.setContentsMargins(2, 2, 2, 2)
        header_layout.setSpacing(6)

        title = QLabel("Clink")
        title.setObjectName("Title")
        header_layout.addWidget(title)

        self._status = QLabel("")
        self._status.setObjectName("Status")
        header_layout.addWidget(self._status)

        header_layout.addStretch(1)

        self._more_btn = QToolButton()
        self._more_btn.setObjectName("IconBtn")
        self._more_btn.setFixedSize(30, 30)
        self._more_btn.setText("⋮")
        self._more_btn.setToolTip("More")
        self._more_btn.clicked.connect(self._show_more_menu)
        header_layout.addWidget(self._more_btn)

        self._clear_btn = QPushButton()
        self._clear_btn.setObjectName("IconBtn")
        self._clear_btn.setFixedSize(30, 30)
        self._clear_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        self._clear_btn.setIconSize(self._clear_btn.size() * 0.55)
        self._clear_btn.setToolTip("Clear")
        self._clear_btn.clicked.connect(self._on_clear_clicked)
        header_layout.addWidget(self._clear_btn)

        self._quit_btn = QPushButton()
        self._quit_btn.setObjectName("IconBtn")
        self._quit_btn.setFixedSize(30, 30)
        self._quit_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCloseButton))
        self._quit_btn.setIconSize(self._quit_btn.size() * 0.55)
        self._quit_btn.setToolTip("Quit")
        self._quit_btn.clicked.connect(self.quit_requested.emit)
        header_layout.addWidget(self._quit_btn)

        card_layout.addWidget(self._header)

        self._search = QLineEdit()
        self._search.setObjectName("Search")
        self._search.setPlaceholderText("Search...")
        self._search.textChanged.connect(self._apply_filter)
        card_layout.addWidget(self._search)

        self.history_list = QListWidget()
        self.history_list.setMouseTracking(True)
        self.history_list.itemDoubleClicked.connect(self._restore_item)
        self.history_list.itemEntered.connect(self._on_history_item_entered)
        self.history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.history_list.customContextMenuRequested.connect(self._show_context_menu)
        card_layout.addWidget(self.history_list, 1)

        self._hover_preview = QFrame(self)
        self._hover_preview.setVisible(False)
        self._hover_preview.setObjectName("HoverPreview")
        self._hover_preview.setWindowFlags(Qt.WindowType.ToolTip)
        self._hover_preview.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._hover_preview.setStyleSheet(
            """
            QFrame#HoverPreview {
                background-color: rgba(255, 255, 255, 0.98);
                border: 1px solid rgba(229, 231, 235, 0.95);
                border-radius: 10px;
            }
            """
        )

        hover_layout = QVBoxLayout(self._hover_preview)
        hover_layout.setContentsMargins(10, 10, 10, 10)
        hover_layout.setSpacing(6)

        self._hover_text = QLabel()
        self._hover_text.setWordWrap(True)
        self._hover_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._hover_text.setStyleSheet("color: #111827; font-size: 12px;")

        self._hover_image = QLabel()
        self._hover_image.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hover_layout.addWidget(self._hover_text)
        hover_layout.addWidget(self._hover_image)

        self.history_list.viewport().installEventFilter(self)

        root.addWidget(self._card)

    def set_opacity(self, opacity: float) -> None:
        if opacity < 0.1:
            opacity = 0.1
        if opacity > 1.0:
            opacity = 1.0
        self.setWindowOpacity(opacity)

    def set_max_items(self, max_items: int) -> None:
        if max_items < 1:
            max_items = 1
        self._max_items = max_items
        while self.history_list.count() > self._max_items:
            self.history_list.takeItem(self.history_list.count() - 1)

    def set_status(self, text: str) -> None:
        self._status.setText(text)

    def clear_entries(self) -> None:
        self.history_list.clear()
        self._search.clear()

    def load_entries(self, entries: list[ClipboardEntry]) -> None:
        self.history_list.clear()
        for e in reversed(entries):
            self.add_entry(e)

    def add_entry(self, entry: ClipboardEntry) -> None:
        item = QListWidgetItem(self._format_preview(entry))
        item.setData(Qt.ItemDataRole.UserRole, entry)
        self.history_list.insertItem(0, item)

        self._apply_filter(self._search.text())

        while self.history_list.count() > self._max_items:
            self.history_list.takeItem(self.history_list.count() - 1)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._header.underMouse():
            self._dragging = True
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and self._drag_position is not None:
            self.move(event.globalPosition().toPoint() - self._drag_position)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._dragging = False
        self._drag_position = None

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hide_hover_preview()

    def eventFilter(self, obj, event):
        if obj is self.history_list.viewport():
            et = event.type()
            if et == event.Type.Leave:
                self._hide_hover_preview()
            elif et == event.Type.MouseMove and self._hover_preview.isVisible():
                gp = getattr(event, "globalPosition", None)
                if gp is not None:
                    self._move_hover_preview(gp().toPoint())
        return super().eventFilter(obj, event)

    def _on_clear_clicked(self) -> None:
        self.clear_requested.emit()

    def _show_more_menu(self) -> None:
        menu = QMenu(self)
        settings_action = menu.addAction("Settings")
        library_action = menu.addAction("Library")
        hide_action = menu.addAction("Hide")
        menu.addSeparator()
        clear_action = menu.addAction("Clear")

        chosen = menu.exec(self._more_btn.mapToGlobal(self._more_btn.rect().bottomLeft()))
        if chosen is None:
            return
        if chosen == settings_action:
            self.settings_requested.emit()
        elif chosen == library_action:
            self.library_requested.emit()
        elif chosen == hide_action:
            self.hide()
        elif chosen == clear_action:
            self.clear_requested.emit()

    def _apply_filter(self, text: str) -> None:
        q = (text or "").strip().lower()
        for i in range(self.history_list.count()):
            item = self.history_list.item(i)
            entry = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(entry, ClipboardEntry):
                hay = (entry.preview or "").lower()
                item.setHidden(bool(q) and q not in hay)

    def _on_history_item_entered(self, item: QListWidgetItem) -> None:
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            self._hide_hover_preview()
            return

        if entry.id == self._hover_preview_entry_id and self._hover_preview.isVisible():
            return

        self._hover_preview_entry_id = entry.id
        global_pos = self.history_list.mapToGlobal(self.history_list.visualItemRect(item).center())
        self._show_hover_preview(entry, global_pos)

    def _show_hover_preview(self, entry: ClipboardEntry, global_pos: QPoint) -> None:
        max_w = 320
        max_img = 240

        if entry.content_type == ContentType.IMAGE:
            img = self._base64_to_image(entry.content)
            if img is None or img.isNull():
                self._hover_image.setPixmap(QPixmap())
                self._hover_image.setText("[Image]")
            else:
                pix = QPixmap.fromImage(img)
                self._hover_image.setText("")
                self._hover_image.setPixmap(
                    pix.scaled(
                        max_img,
                        max_img,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            self._hover_text.setVisible(False)
            self._hover_image.setVisible(True)
            self._hover_preview.setFixedWidth(max_img + 20)

        else:
            text = entry.content if entry.content_type == ContentType.TEXT else (entry.preview or entry.content)
            self._hover_text.setText(text)
            self._hover_text.setVisible(True)
            self._hover_image.setVisible(False)
            self._hover_text.setMaximumWidth(max_w)
            self._hover_preview.setFixedWidth(max_w)

        self._hover_preview.adjustSize()
        self._move_hover_preview(global_pos)
        self._hover_preview.show()

    def _move_hover_preview(self, global_pos: QPoint) -> None:
        offset = QPoint(14, 14)
        desired = global_pos + offset

        screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            w = self._hover_preview.width()
            h = self._hover_preview.height()
            x = desired.x()
            y = desired.y()
            if x + w > geo.right():
                x = max(geo.left(), global_pos.x() - w - offset.x())
            if y + h > geo.bottom():
                y = max(geo.top(), global_pos.y() - h - offset.y())
            desired = QPoint(x, y)

        self._hover_preview.move(desired)

    def _hide_hover_preview(self) -> None:
        self._hover_preview_entry_id = None
        if hasattr(self, "_hover_preview") and self._hover_preview.isVisible():
            self._hover_preview.hide()

    def _restore_item(self, item: QListWidgetItem) -> None:
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            return

        if entry.content_type == ContentType.TEXT:
            self._clipboard.setText(entry.content)
            return

        if entry.content_type == ContentType.IMAGE:
            img = self._base64_to_image(entry.content)
            if img is not None and not img.isNull():
                self._clipboard.setImage(img)

    def _format_preview(self, entry: ClipboardEntry) -> str:
        prefix = "★ " if entry.favorite else ""
        return prefix + (entry.preview or "")

    def _show_context_menu(self, pos) -> None:
        item = self.history_list.itemAt(pos)
        if item is None:
            return

        entry = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            return

        menu = QMenu(self)

        copy_action = menu.addAction("Copy")
        copy_plain_action = menu.addAction("Copy as Plain Text")
        fav_text = "Unfavorite" if entry.favorite else "Favorite"
        fav_action = menu.addAction(fav_text)
        del_action = menu.addAction("Delete")
        menu.addSeparator()
        clear_non_fav_action = menu.addAction("Clear Non-Favorites")

        chosen = menu.exec(self.history_list.mapToGlobal(pos))
        if chosen is None:
            return

        if chosen == copy_action:
            self.copy_requested.emit(entry)
            self._restore_item(item)
            return

        if chosen == copy_plain_action:
            self.copy_plain_requested.emit(entry)
            return

        if chosen == fav_action:
            self.favorite_requested.emit(entry.id, not entry.favorite)
            return

        if chosen == del_action:
            self.delete_requested.emit(entry.id)
            return

        if chosen == clear_non_fav_action:
            self.clear_non_favorites_requested.emit()

    def _base64_to_image(self, b64: str) -> QImage | None:
        try:
            raw = base64.b64decode(b64.encode("ascii"), validate=False)
        except Exception:
            return None

        img = QImage()
        img.loadFromData(raw)
        if not img.isNull():
            return img

        buffer = QBuffer()
        buffer.setData(raw)
        if not buffer.open(QIODevice.OpenModeFlag.ReadOnly):
            return None
        img2 = QImage()
        img2.load(buffer, "PNG")
        return img2
