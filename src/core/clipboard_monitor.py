from __future__ import annotations

import base64
import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime

from PyQt6.QtCore import QBuffer, QIODevice, QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication

from src.storage.models import ClipboardEntry, ContentType


@dataclass(frozen=True)
class _ClipboardSnapshot:
    text_hash: str | None = None
    image_hash: str | None = None


class ClipboardMonitor(QObject):
    content_changed = pyqtSignal(object)

    def __init__(self, interval_ms: int = 500) -> None:
        super().__init__()
        self.interval_ms = interval_ms
        self._snapshot = _ClipboardSnapshot()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_clipboard)

        self._clipboard = QApplication.clipboard()

    def start(self) -> None:
        self._timer.start(self.interval_ms)

    def stop(self) -> None:
        self._timer.stop()

    def _check_clipboard(self) -> None:
        self._check_text()
        self._check_image()

    def _check_text(self) -> None:
        text = self._clipboard.text()
        if not text:
            return

        text_hash = hashlib.md5(text.encode("utf-8")).hexdigest()
        if text_hash == self._snapshot.text_hash:
            return

        self._snapshot = _ClipboardSnapshot(text_hash=text_hash, image_hash=self._snapshot.image_hash)

        entry = ClipboardEntry(
            id=str(uuid.uuid4()),
            content_type=ContentType.TEXT,
            content=text,
            preview=(text[:100] + "...") if len(text) > 100 else text,
            timestamp=datetime.now(),
            size=len(text.encode("utf-8")),
        )
        self.content_changed.emit(entry)

    def _check_image(self) -> None:
        image = self._clipboard.image()
        if image.isNull():
            return

        image_hash = self._hash_image(image)
        if image_hash == self._snapshot.image_hash:
            return

        self._snapshot = _ClipboardSnapshot(text_hash=self._snapshot.text_hash, image_hash=image_hash)

        entry = ClipboardEntry(
            id=str(uuid.uuid4()),
            content_type=ContentType.IMAGE,
            content=self._image_to_base64(image),
            preview="[Image]",
            timestamp=datetime.now(),
            size=image.size().width() * image.size().height() * 4,
        )
        self.content_changed.emit(entry)

    def _hash_image(self, image: QImage) -> str:
        size = image.sizeInBytes()
        data = image.bits().asstring(size)
        return hashlib.md5(data).hexdigest()

    def _image_to_base64(self, image: QImage) -> str:
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        return base64.b64encode(buffer.data()).decode("ascii")
