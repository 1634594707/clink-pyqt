from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass
from typing import Any, Optional

import socketio
from PyQt6.QtCore import QObject, pyqtSignal


@dataclass(frozen=True)
class WiFiConfig:
    host: str = "0.0.0.0"
    port: int = 3001
    peer_url: Optional[str] = None


class WiFiAdapter(QObject):
    received = pyqtSignal(object)
    status_changed = pyqtSignal(str)

    def __init__(self, device_id: str, config: WiFiConfig) -> None:
        super().__init__()
        self._device_id = device_id
        self._config = config

        self._server_sio: Optional[socketio.Server] = None
        self._server_thread: Optional[threading.Thread] = None

        self._client: Optional[socketio.Client] = None
        self._client_thread: Optional[threading.Thread] = None
        self._client_connected = threading.Event()

    @property
    def device_id(self) -> str:
        return self._device_id

    def start_server(self) -> None:
        if self._server_thread is not None:
            return

        self._server_sio = socketio.Server(async_mode="threading", cors_allowed_origins="*")

        @self._server_sio.event
        def connect(sid, environ):
            self.status_changed.emit("client_connected")

        @self._server_sio.event
        def disconnect(sid):
            self.status_changed.emit("client_disconnected")

        @self._server_sio.on("clipboard_sync")
        def clipboard_sync(sid, data):
            self._handle_incoming(data)
            return True

        app = socketio.WSGIApp(self._server_sio)

        def run() -> None:
            try:
                from wsgiref.simple_server import make_server

                self.status_changed.emit("server_starting")
                with make_server(self._config.host, int(self._config.port), app) as httpd:
                    self.status_changed.emit("server_started")
                    httpd.serve_forever()
            except OSError as e:
                winerror = getattr(e, "winerror", None)
                if winerror == 10048:
                    self.status_changed.emit("server_error:port_in_use")
                else:
                    self.status_changed.emit(f"server_error:{e}")
            except Exception as e:
                self.status_changed.emit(f"server_error:{e}")

        self._server_thread = threading.Thread(target=run, name="clink-wifi-server", daemon=True)
        self._server_thread.start()

    def connect_peer(self) -> None:
        if not self._config.peer_url:
            return
        if self._client_thread is not None:
            return

        self._client = socketio.Client(reconnection=True)

        @self._client.event
        def connect():
            self._client_connected.set()
            self.status_changed.emit("peer_connected")

        @self._client.event
        def disconnect():
            self._client_connected.clear()
            self.status_changed.emit("peer_disconnected")

        @self._client.on("clipboard_sync")
        def clipboard_sync(data):
            self._handle_incoming(data)

        def run() -> None:
            try:
                self.status_changed.emit("peer_connecting")
                self._client.connect(self._config.peer_url, transports=["websocket", "polling"])
                self._client.wait()
            except Exception as e:
                self.status_changed.emit(f"peer_error:{e}")

        self._client_thread = threading.Thread(target=run, name="clink-wifi-client", daemon=True)
        self._client_thread.start()

    def send(self, payload: dict[str, Any]) -> None:
        msg = dict(payload)
        msg.setdefault("origin", self._device_id)

        if self._server_sio is not None:
            try:
                self._server_sio.emit("clipboard_sync", msg)
            except Exception:
                pass

        if self._client is not None and self._client_connected.is_set():
            try:
                self._client.emit("clipboard_sync", msg)
            except Exception:
                pass

    def _handle_incoming(self, data: Any) -> None:
        try:
            if isinstance(data, str):
                data = json.loads(data)
        except Exception:
            return

        if not isinstance(data, dict):
            return

        origin = data.get("origin")
        if origin and origin == self._device_id:
            return

        self.received.emit(data)


def ensure_device_id(existing: Optional[str]) -> str:
    if existing and isinstance(existing, str) and existing.strip():
        return existing
    return str(uuid.uuid4())
