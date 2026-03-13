from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class ContentType(Enum):
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"


@dataclass(frozen=True)
class ClipboardEntry:
    id: str
    content_type: ContentType
    content: str
    preview: str
    timestamp: datetime
    size: int
    favorite: bool = False
    source_device: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "content_type": self.content_type.value,
            "content": self.content,
            "preview": self.preview,
            "timestamp": self.timestamp.isoformat(),
            "size": self.size,
            "favorite": self.favorite,
            "source_device": self.source_device,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ClipboardEntry":
        return cls(
            id=str(data["id"]),
            content_type=ContentType(str(data["content_type"])),
            content=str(data["content"]),
            preview=str(data.get("preview") or ""),
            timestamp=datetime.fromisoformat(str(data["timestamp"])),
            size=int(data.get("size") or 0),
            favorite=bool(data.get("favorite") or False),
            source_device=data.get("source_device"),
        )
