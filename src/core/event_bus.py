from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable


class EventType(Enum):
    CLIPBOARD_CHANGED = "clipboard_changed"
    DEVICE_CONNECTED = "device_connected"
    DEVICE_DISCONNECTED = "device_disconnected"
    SYNC_STARTED = "sync_started"
    SYNC_COMPLETED = "sync_completed"
    SYNC_ERROR = "sync_error"
    SETTINGS_CHANGED = "settings_changed"


@dataclass(frozen=True)
class Event:
    type: EventType
    data: Any
    source: str | None = None


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[Callable[[Event], None]]] = {}

    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        self._subscribers.setdefault(event_type, []).append(callback)

    def unsubscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                cb for cb in self._subscribers[event_type] if cb is not callback
            ]

    def publish(self, event: Event) -> None:
        for callback in self._subscribers.get(event.type, []):
            callback(event)
