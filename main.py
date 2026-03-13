import sys
from pathlib import Path

from PyQt6.QtCore import QAbstractNativeEventFilter, QByteArray
from PyQt6.QtWidgets import QApplication

from src.core.clipboard_monitor import ClipboardMonitor
from src.core.event_bus import Event, EventBus, EventType
from src.adapters.wifi_adapter import WiFiAdapter, WiFiConfig, ensure_device_id
from src.storage.database import Database
from src.storage.models import ContentType
from src.ui.floating_panel import FloatingPanel
from src.ui.main_window import MainWindow
from src.ui.settings_dialog import SettingsDialog
from src.ui.tray_icon import TrayIcon
from src.utils.config import Config
from src.utils.hotkey_manager import WindowsHotKeyManager, HotKeyEventFilter


def main() -> int:
    app = QApplication(sys.argv)

    base_dir = Path(__file__).resolve().parent
    config = Config(base_dir / "config" / "default_config.json", base_dir / "config.json")

    db_path = str(config.get("storage.db_path", str(base_dir / "clink.db")))
    db_path_path = Path(db_path)
    if not db_path_path.is_absolute():
        db_path = str(base_dir / db_path_path)
    db = Database(db_path)

    event_bus = EventBus()

    panel = FloatingPanel(max_items=int(config.get("storage.max_history", 100)))
    library = MainWindow()

    entries_cache = db.get_history(limit=int(config.get("storage.max_history", 100)))

    panel.set_opacity(float(config.get("ui.opacity", 0.95)))

    def open_settings() -> None:
        dlg = SettingsDialog(config, panel)
        if dlg.exec():
            dlg.apply()
            panel.set_opacity(dlg.opacity)
            panel.set_max_items(dlg.max_history)

    def open_library() -> None:
        library.show()
        library.raise_()
        library.activateWindow()

    tray = TrayIcon(app, panel, on_settings=open_settings, on_library=open_library)
    tray.show()

    panel.settings_requested.connect(open_settings)
    panel.library_requested.connect(open_library)
    panel.quit_requested.connect(app.quit)

    # Setup global hotkeys
    hotkey_manager = WindowsHotKeyManager()
    
    def toggle_floating_panel() -> None:
        """Toggle floating panel visibility with global hotkey."""
        if panel.isVisible():
            panel.hide()
        else:
            panel.show()
            panel.raise_()
            panel.activateWindow()
    
    def quick_copy_latest() -> None:
        """Quick copy the most recent clipboard entry."""
        if entries_cache:
            latest = entries_cache[0]
            if latest.content_type == ContentType.TEXT:
                app.clipboard().setText(latest.content)
            elif latest.content_type == ContentType.IMAGE:
                try:
                    from PyQt6.QtGui import QImage
                    import base64
                    data = base64.b64decode(latest.content)
                    img = QImage()
                    img.loadFromData(data)
                    if not img.isNull():
                        app.clipboard().setImage(img)
                except Exception:
                    pass
    
    # Register hotkeys (Ctrl+Shift+V for toggle, Ctrl+Shift+C for quick copy)
    hotkey_manager.register_hotkey(['ctrl', 'shift'], 'V', toggle_floating_panel)
    hotkey_manager.register_hotkey(['ctrl', 'shift'], 'C', quick_copy_latest)
    
    # Install event filter for hotkeys
    event_filter = HotKeyEventFilter(hotkey_manager)
    app.installNativeEventFilter(event_filter)

    def render_views() -> None:
        panel.load_entries(entries_cache)
        library.load_entries(entries_cache)

    def cache_insert(entry) -> None:
        nonlocal entries_cache
        entries_cache = [e for e in entries_cache if e.id != entry.id]
        entries_cache.insert(0, entry)
        max_items = int(config.get("storage.max_history", 100))
        if len(entries_cache) > max_items:
            entries_cache = entries_cache[:max_items]

    def cache_sort() -> None:
        nonlocal entries_cache
        entries_cache.sort(
            key=lambda e: (
                0 if e.favorite else 1,
                -(e.timestamp.timestamp() if e.timestamp else 0),
            )
        )

    def on_clipboard_changed(entry):
        db.add_entry(entry)
        cache_insert(entry)
        cache_sort()
        render_views()
        event_bus.publish(Event(type=EventType.CLIPBOARD_CHANGED, data=entry, source="local"))

    def on_clear_requested() -> None:
        db.clear_history()
        entries_cache.clear()
        render_views()

    panel.clear_requested.connect(on_clear_requested)

    def on_delete_requested(entry_id: str) -> None:
        db.delete_entry(entry_id)
        entries_cache[:] = [e for e in entries_cache if e.id != entry_id]
        render_views()

    def on_favorite_requested(entry_id: str, favorite: bool) -> None:
        db.set_favorite(entry_id, favorite)
        for i, e in enumerate(entries_cache):
            if e.id == entry_id:
                entries_cache[i] = type(e)(
                    id=e.id,
                    content_type=e.content_type,
                    content=e.content,
                    preview=e.preview,
                    timestamp=e.timestamp,
                    size=e.size,
                    favorite=favorite,
                    source_device=e.source_device,
                )
                break
        cache_sort()
        render_views()

    panel.delete_requested.connect(on_delete_requested)
    panel.favorite_requested.connect(on_favorite_requested)
    library.delete_requested.connect(on_delete_requested)
    library.favorite_requested.connect(on_favorite_requested)

    def on_copy_plain_requested(entry) -> None:
        plain_text = entry.preview
        if entry.content_type == ContentType.IMAGE:
            try:
                size_kb = round(entry.size / 1024, 1) if entry.size else 0
                plain_text = f"[Image] {size_kb}KB"
            except Exception:
                plain_text = "[Image]"
        app.clipboard().setText(plain_text)

    def on_clear_non_favorites_requested() -> None:
        nonlocal entries_cache
        favorites = [e for e in entries_cache if e.favorite]
        removed_ids = [e.id for e in entries_cache if not e.favorite]
        entries_cache = favorites
        for entry_id in removed_ids:
            db.delete_entry(entry_id)
        render_views()

    panel.copy_plain_requested.connect(on_copy_plain_requested)
    library.copy_plain_requested.connect(on_copy_plain_requested)
    panel.clear_non_favorites_requested.connect(on_clear_non_favorites_requested)
    library.clear_non_favorites_requested.connect(on_clear_non_favorites_requested)

    monitor = ClipboardMonitor(interval_ms=int(config.get("sync.interval", 500)))
    monitor.content_changed.connect(on_clipboard_changed)
    monitor.start()

    render_views()

    device_id = ensure_device_id(config.get("device.id", ""))
    if config.get("device.id", "") != device_id:
        config.set("device.id", device_id)

    wifi = None
    if bool(config.get("sync.auto_sync", True)) and str(config.get("sync.default_adapter", "wifi")) == "wifi":
        wifi_cfg = WiFiConfig(
            host=str(config.get("wifi.host", "0.0.0.0")),
            port=int(config.get("wifi.port", 3001)),
            peer_url=str(config.get("wifi.peer_url", "")).strip() or None,
        )
        wifi = WiFiAdapter(device_id=device_id, config=wifi_cfg)
        wifi.start_server()
        panel.set_status(f"WiFi :{wifi_cfg.port}")
        if wifi_cfg.peer_url:
            wifi.connect_peer()
            panel.set_status(f"WiFi :{wifi_cfg.port} -> {wifi_cfg.peer_url}")

        def on_wifi_status_changed(status: str) -> None:
            base = f"WiFi :{wifi_cfg.port}"
            if wifi_cfg.peer_url:
                base = f"{base} -> {wifi_cfg.peer_url}"
            panel.set_status(f"{base} ({status})")

        seen_ids: set[str] = set()
        seen_order: list[str] = []

        def mark_seen(entry_id: str) -> bool:
            if entry_id in seen_ids:
                return False
            seen_ids.add(entry_id)
            seen_order.append(entry_id)
            if len(seen_order) > 500:
                old = seen_order.pop(0)
                seen_ids.discard(old)
            return True

        def on_wifi_received(msg: dict):
            if not isinstance(msg, dict):
                return
            if msg.get("type") != "clipboard":
                return
            data = msg.get("entry")
            if not isinstance(data, dict):
                return
            try:
                from src.storage.models import ClipboardEntry

                entry = ClipboardEntry.from_dict(data)
            except Exception:
                return

            if not mark_seen(entry.id):
                return

            origin = msg.get("origin")
            if origin and isinstance(origin, str):
                entry = type(entry)(
                    id=entry.id,
                    content_type=entry.content_type,
                    content=entry.content,
                    preview=entry.preview,
                    timestamp=entry.timestamp,
                    size=entry.size,
                    favorite=entry.favorite,
                    source_device=origin,
                )

            db.add_entry(entry)
            cache_insert(entry)
            cache_sort()
            render_views()

        wifi.received.connect(on_wifi_received)
        wifi.status_changed.connect(on_wifi_status_changed)

        def on_clipboard_changed_send(entry):
            mark_seen(entry.id)
            wifi.send({"type": "clipboard", "entry": entry.to_dict()})

        monitor.content_changed.connect(on_clipboard_changed_send)

    panel.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
