from __future__ import annotations

import base64

from PyQt6.QtCore import QBuffer, QIODevice, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStyle,
    QTextEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.storage.models import ClipboardEntry, ContentType


class ImageViewerDialog(QDialog):
    """Dialog for viewing images at full size with zoom support."""
    
    def __init__(self, entry: ClipboardEntry, parent=None) -> None:
        super().__init__(parent)
        self._entry = entry
        self.setWindowTitle("Image Viewer")
        self.resize(800, 600)
        
        # Build base64 image
        img = self._base64_to_image(entry.content)
        if img is None or img.isNull():
            self.close()
            return
        
        self._original_pixmap = QPixmap.fromImage(img)
        self._scale_factor = 1.0
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        self._zoom_out_btn = QPushButton("-")
        self._zoom_out_btn.setFixedSize(32, 32)
        self._zoom_out_btn.clicked.connect(self._zoom_out)
        
        self._zoom_label = QLabel("100%")
        self._zoom_label.setFixedWidth(60)
        self._zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self._zoom_in_btn = QPushButton("+")
        self._zoom_in_btn.setFixedSize(32, 32)
        self._zoom_in_btn.clicked.connect(self._zoom_in)
        
        self._fit_btn = QPushButton("Fit")
        self._fit_btn.setFixedSize(50, 32)
        self._fit_btn.clicked.connect(self._fit_to_window)
        
        self._original_btn = QPushButton("1:1")
        self._original_btn.setFixedSize(50, 32)
        self._original_btn.clicked.connect(self._original_size)
        
        toolbar.addStretch(1)
        toolbar.addWidget(self._zoom_out_btn)
        toolbar.addWidget(self._zoom_label)
        toolbar.addWidget(self._zoom_in_btn)
        toolbar.addSpacing(10)
        toolbar.addWidget(self._fit_btn)
        toolbar.addWidget(self._original_btn)
        toolbar.addStretch(1)
        
        layout.addLayout(toolbar)
        
        # Scroll area for image
        from PyQt6.QtWidgets import QScrollArea
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_label.setPixmap(self._original_pixmap)
        
        self._scroll_area.setWidget(self._image_label)
        layout.addWidget(self._scroll_area, 1)
        
        # Image info
        info = QLabel(f"Size: {self._original_pixmap.width()}x{self._original_pixmap.height()} px")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)
        
        self._fit_to_window()
    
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
    
    def _update_image(self) -> None:
        scaled = self._original_pixmap.scaled(
            int(self._original_pixmap.width() * self._scale_factor),
            int(self._original_pixmap.height() * self._scale_factor),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self._image_label.setPixmap(scaled)
        self._zoom_label.setText(f"{int(self._scale_factor * 100)}%")
    
    def _zoom_in(self) -> None:
        self._scale_factor = min(self._scale_factor * 1.25, 5.0)
        self._update_image()
    
    def _zoom_out(self) -> None:
        self._scale_factor = max(self._scale_factor / 1.25, 0.1)
        self._update_image()
    
    def _fit_to_window(self) -> None:
        view_w = self._scroll_area.viewport().width() - 20
        view_h = self._scroll_area.viewport().height() - 20
        img_w = self._original_pixmap.width()
        img_h = self._original_pixmap.height()
        
        if img_w == 0 or img_h == 0:
            return
        
        scale_w = view_w / img_w
        scale_h = view_h / img_h
        self._scale_factor = min(scale_w, scale_h, 1.0)
        self._update_image()
    
    def _original_size(self) -> None:
        self._scale_factor = 1.0
        self._update_image()


class MainWindow(QWidget):
    delete_requested = pyqtSignal(str)
    favorite_requested = pyqtSignal(str, bool)
    copy_requested = pyqtSignal(object)
    copy_plain_requested = pyqtSignal(object)
    clear_non_favorites_requested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Clink Library")
        self.resize(520, 640)

        self._clipboard = QApplication.clipboard()
        self._entries: list[ClipboardEntry] = []

        self.setStyleSheet(
            """
            QWidget {
                background: #ffffff;
                color: #111827;
                font-size: 12px;
            }
            QLineEdit {
                padding: 8px 10px;
                border: 1px solid #e5e7eb;
                border-radius: 10px;
                background: #ffffff;
            }
            QLineEdit:focus {
                border: 1px solid #2563eb;
            }
            QListWidget {
                border: 1px solid rgba(229, 231, 235, 0.75);
                border-radius: 12px;
                padding: 4px;
                outline: none;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-radius: 10px;
                margin: 2px;
            }
            QListWidget::item:hover {
                background: #f3f4f6;
            }
            QListWidget::item:selected {
                background: rgba(37, 99, 235, 0.12);
            }
            QPushButton#IconBtn {
                border: none;
                background: transparent;
                padding: 7px;
                border-radius: 10px;
                min-width: 36px;
                min-height: 36px;
            }
            QPushButton#IconBtn:hover {
                background: rgba(37, 99, 235, 0.10);
            }
            QPushButton#IconBtn:pressed {
                background: rgba(37, 99, 235, 0.16);
            }
            QFrame#Preview {
                border: 1px solid rgba(229, 231, 235, 0.75);
                border-radius: 12px;
                background: #ffffff;
            }
            QTextEdit {
                border: none;
                background: transparent;
            }
            """
        )

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search...")
        self._search.textChanged.connect(self._render)

        self._favorites_only = QCheckBox("Favorites")
        self._favorites_only.stateChanged.connect(self._render)

        self._copy_btn = QPushButton()
        self._copy_btn.setObjectName("IconBtn")
        self._copy_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogApplyButton))
        self._copy_btn.clicked.connect(self._copy_selected)
        self._copy_btn.setToolTip("Copy")

        self._favorite_btn = QPushButton()
        self._favorite_btn.setObjectName("IconBtn")
        self._favorite_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogYesButton))
        self._favorite_btn.clicked.connect(self._toggle_favorite_selected)
        self._favorite_btn.setToolTip("Favorite")

        self._delete_btn = QPushButton()
        self._delete_btn.setObjectName("IconBtn")
        self._delete_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        self._delete_btn.clicked.connect(self._delete_selected)
        self._delete_btn.setToolTip("Delete")

        top = QHBoxLayout()
        title = QLabel("Library")
        title.setStyleSheet("font-weight: 600; font-size: 13px;")
        top.addWidget(title)
        top.addStretch(1)
        top.addWidget(self._favorites_only)
        top.addWidget(self._copy_btn)
        top.addWidget(self._favorite_btn)
        top.addWidget(self._delete_btn)

        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._restore_item)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.customContextMenuRequested.connect(self._show_context_menu)
        self._list.currentItemChanged.connect(self._update_preview)

        self._preview = QFrame()
        self._preview.setObjectName("Preview")
        preview_layout = QVBoxLayout(self._preview)
        preview_layout.setContentsMargins(12, 12, 12, 12)
        preview_layout.setSpacing(10)

        self._preview_title = QLabel("Preview")
        self._preview_title.setStyleSheet("font-weight: 600; font-size: 12px;")
        preview_layout.addWidget(self._preview_title)

        self._preview_text = QTextEdit()
        self._preview_text.setReadOnly(True)
        self._preview_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._preview_image = QLabel()
        self._preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_image.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._preview_image.setCursor(Qt.CursorShape.PointingHandCursor)
        self._preview_image.mousePressEvent = self._on_image_clicked

        preview_layout.addWidget(self._preview_text, 1)
        preview_layout.addWidget(self._preview_image, 1)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._list)
        splitter.addWidget(self._preview)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([220, 300])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        layout.addLayout(top)
        layout.addWidget(self._search)
        layout.addWidget(splitter, 1)

        self._show_empty_preview()

    def load_entries(self, entries: list[ClipboardEntry]) -> None:
        self._entries = list(entries)
        self._render()

    def _render(self) -> None:
        q = self._search.text().strip().lower()
        fav_only = self._favorites_only.isChecked()

        self._list.clear()
        for e in self._entries:
            if fav_only and not e.favorite:
                continue
            text = (e.preview or "")
            if q and q not in text.lower():
                continue
            
            # Build display text with highlight
            display_text = self._highlight_text(text, q) if q else ("★ " if e.favorite else "") + text
            if not q:
                display_text = ("★ " if e.favorite else "") + text
            
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, e)
            
            if q:
                # Use rich text for highlighting
                item.setText(display_text)
            else:
                item.setText(display_text)
            
            self._list.addItem(item)

        if self._list.count() == 0:
            self._show_empty_preview()
        elif self._list.currentItem() is None:
            self._list.setCurrentRow(0)

    def _highlight_text(self, text: str, query: str) -> str:
        """Highlight matching text with HTML."""
        if not query:
            return text
        
        # Escape HTML special characters
        import html
        escaped_text = html.escape(text)
        escaped_query = html.escape(query)
        
        # Case-insensitive replace with highlight
        # Find all occurrences and wrap with highlight span
        result = escaped_text
        idx = result.lower().find(escaped_query.lower())
        
        if idx == -1:
            return escaped_text
        
        # Build highlighted version
        highlighted = ""
        last_idx = 0
        query_len = len(query)
        
        while idx != -1:
            # Add text before match
            highlighted += result[last_idx:idx]
            # Add highlighted match
            match_text = result[idx:idx + query_len]
            highlighted += f'<span style="background-color: rgba(37, 99, 235, 0.25); color: #2563eb; font-weight: 600; border-radius: 2px; padding: 0 2px;">{match_text}</span>'
            # Move past this match
            last_idx = idx + query_len
            # Find next match
            idx = result.lower().find(escaped_query.lower(), last_idx)
        
        # Add remaining text
        highlighted += result[last_idx:]
        
        return highlighted

    def _delete_selected(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(entry, ClipboardEntry):
            self.delete_requested.emit(entry.id)

    def _copy_selected(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(entry, ClipboardEntry):
            self.copy_requested.emit(entry)
            self._restore_item(item)

    def _toggle_favorite_selected(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(entry, ClipboardEntry):
            self.favorite_requested.emit(entry.id, not entry.favorite)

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

    def _on_image_clicked(self, event) -> None:
        """Open image viewer dialog when preview image is clicked."""
        item = self._list.currentItem()
        if item is None:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            return
        if entry.content_type != ContentType.IMAGE:
            return
        
        # Show image viewer dialog
        viewer = ImageViewerDialog(entry, self)
        viewer.exec()

    def _show_empty_preview(self) -> None:
        self._preview_text.setVisible(True)
        self._preview_image.setVisible(False)
        self._preview_title.setText("Preview")
        self._preview_text.setPlainText("Select an item to preview")

    def _update_preview(self, current: QListWidgetItem | None, previous: QListWidgetItem | None) -> None:
        if current is None:
            self._show_empty_preview()
            return
        entry = current.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            self._show_empty_preview()
            return

        if entry.content_type == ContentType.TEXT:
            self._preview_title.setText("Text")
            self._preview_text.setVisible(True)
            self._preview_image.setVisible(False)
            self._preview_text.setPlainText(entry.content)
            return

        if entry.content_type == ContentType.IMAGE:
            self._preview_title.setText("Image")
            self._preview_text.setVisible(False)
            self._preview_image.setVisible(True)
            self._render_image_preview(entry)
            return

        self._preview_title.setText("Preview")
        self._preview_text.setVisible(True)
        self._preview_image.setVisible(False)
        self._preview_text.setPlainText(entry.content)

    def _render_image_preview(self, entry: ClipboardEntry) -> None:
        img = self._base64_to_image(entry.content)
        if img is None or img.isNull():
            self._preview_image.setText("[Image]")
            self._preview_image.setPixmap(QPixmap())
            return

        pix = QPixmap.fromImage(img)
        self._preview_image.setText("")
        self._preview_image.setPixmap(
            pix.scaled(
                self._preview_image.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        item = self._list.currentItem()
        if item is None:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, ClipboardEntry):
            return
        if entry.content_type != ContentType.IMAGE:
            return
        self._render_image_preview(entry)

    def _show_context_menu(self, pos) -> None:
        item = self._list.itemAt(pos)
        if item is None:
            menu = QMenu(self)
            clear_non_fav_action = menu.addAction("Clear Non-Favorites")
            chosen = menu.exec(self._list.mapToGlobal(pos))
            if chosen == clear_non_fav_action:
                self.clear_non_favorites_requested.emit()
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

        chosen = menu.exec(self._list.mapToGlobal(pos))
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
