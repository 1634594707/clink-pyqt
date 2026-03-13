# Qt+Python 跨设备剪贴板同步应用设计文档

## 1. 系统架构

### 1.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                      Qt+Python 应用                              │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ 悬浮面板 UI │  │ 设置对话框  │  │     系统托盘            │  │
│  │  (PyQt6)    │  │  (PyQt6)    │  │                         │  │
│  └──────┬──────┘  └──────┬──────┘  └────────────┬────────────┘  │
│         │                │                      │                │
│         └────────────────┼──────────────────────┘                │
│                          │ 信号/槽 (Qt Signals)                   │
│                          ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                       核心层 (Core)                          │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │ │
│  │  │ 剪贴板监听器 │  │  同步管理器  │  │   设备管理器     │   │ │
│  │  └──────────────┘  └──────────────┘  └──────────────────┘   │ │
│  │  ┌──────────────────────────────────────────────────────┐   │ │
│  │  │                    事件总线 (EventBus)                │   │ │
│  │  └──────────────────────────────────────────────────────┘   │ │
│  └──────────────────────────┬──────────────────────────────────┘ │
│                             │                                     │
│                             ▼                                     │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    适配器层 (Adapters)                       │ │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────────────┐     │ │
│  │  │ WiFi 适配器│  │蓝牙适配器  │  │    USB 适配器      │     │ │
│  │  │(socketio)  │  │ (pybluez)  │  │    (pyusb)         │     │ │
│  │  └─────┬──────┘  └─────┬──────┘  └─────────┬──────────┘     │ │
│  └────────┼───────────────┼───────────────────┼────────────────┘ │
│           │               │                   │                  │
│           ▼               ▼                   ▼                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    存储层 (Storage)                          │ │
│  │  ┌──────────────────────────────────────────────────────┐   │ │
│  │  │              SQLite 数据库                            │   │ │
│  │  └──────────────────────────────────────────────────────┘   │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
            │               │                   │
            ▼               ▼                   ▼
     ┌──────────┐    ┌──────────┐        ┌──────────┐
     │ 手机设备 │    │ 蓝牙设备 │        │ USB 设备 │
     │ (WiFi)   │    │          │        │          │
     └──────────┘    └──────────┘        └──────────┘
```

### 1.2 Qt 信号槽机制

使用 Qt 的信号槽机制实现模块间通信：

```python
from PyQt6.QtCore import QObject, pyqtSignal

class ClipboardSignals(QObject):
    content_changed = pyqtSignal(object)  # 剪贴板内容变化
    sync_started = pyqtSignal()           # 同步开始
    sync_completed = pyqtSignal()         # 同步完成
    device_connected = pyqtSignal(str)    # 设备连接
    device_disconnected = pyqtSignal(str) # 设备断开
```

## 2. 核心模块设计

### 2.1 剪贴板监听模块

```python
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QClipboard
from PyQt6.QtWidgets import QApplication
import hashlib
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class ClipboardContent:
    id: str
    content_type: str  # 'text', 'image', 'file'
    content: str
    preview: str
    timestamp: datetime
    size: int

class ClipboardMonitor(QObject):
    content_changed = pyqtSignal(object)
    
    def __init__(self, interval: int = 500):
        super().__init__()
        self.interval = interval
        self.last_text_hash: Optional[str] = None
        self.last_image_hash: Optional[str] = None
        self.timer = QTimer()
        self.timer.timeout.connect(self._check_clipboard)
        self.clipboard = QApplication.clipboard()
        
    def start(self):
        self.timer.start(self.interval)
        
    def stop(self):
        self.timer.stop()
        
    def _check_clipboard(self):
        self._check_text()
        self._check_image()
        
    def _check_text(self):
        text = self.clipboard.text()
        if text:
            text_hash = hashlib.md5(text.encode()).hexdigest()
            if text_hash != self.last_text_hash:
                self.last_text_hash = text_hash
                content = ClipboardContent(
                    id=self._generate_id(),
                    content_type='text',
                    content=text,
                    preview=text[:100] + '...' if len(text) > 100 else text,
                    timestamp=datetime.now(),
                    size=len(text.encode())
                )
                self.content_changed.emit(content)
                
    def _check_image(self):
        image = self.clipboard.image()
        if not image.isNull():
            image_hash = self._hash_image(image)
            if image_hash != self.last_image_hash:
                self.last_image_hash = image_hash
                content = ClipboardContent(
                    id=self._generate_id(),
                    content_type='image',
                    content=self._image_to_base64(image),
                    preview='[Image]',
                    timestamp=datetime.now(),
                    size=image.size().width() * image.size().height() * 4
                )
                self.content_changed.emit(content)
                
    def _generate_id(self) -> str:
        import uuid
        return str(uuid.uuid4())
        
    def _hash_image(self, image) -> str:
        data = image.toImage().bits().asstring(image.size().width() * image.size().height() * 4)
        return hashlib.md5(data).hexdigest()
        
    def _image_to_base64(self, image) -> str:
        from PyQt6.QtCore import QBuffer, QIODevice
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, 'PNG')
        import base64
        return base64.b64encode(buffer.data()).decode()
```

### 2.2 同步适配器基类

```python
from abc import ABC, abstractmethod
from typing import Callable, Optional
from dataclasses import dataclass
from enum import Enum

class AdapterStatus(Enum):
    DISCONNECTED = 'disconnected'
    CONNECTING = 'connecting'
    CONNECTED = 'connected'
    ERROR = 'error'

@dataclass
class DeviceInfo:
    id: str
    name: str
    adapter_type: str
    address: str
    last_seen: Optional[str] = None

class BaseAdapter(ABC):
    def __init__(self, adapter_type: str):
        self.adapter_type = adapter_type
        self.status = AdapterStatus.DISCONNECTED
        self.connected_device: Optional[DeviceInfo] = None
        self._on_data_received: Optional[Callable] = None
        
    @abstractmethod
    async def connect(self, device: DeviceInfo) -> bool:
        pass
        
    @abstractmethod
    async def disconnect(self) -> bool:
        pass
        
    @abstractmethod
    async def send(self, data: dict) -> bool:
        pass
        
    def on_data_received(self, callback: Callable):
        self._on_data_received = callback
        
    def is_connected(self) -> bool:
        return self.status == AdapterStatus.CONNECTED
        
    def get_status(self) -> AdapterStatus:
        return self.status
```

### 2.3 WiFi 适配器实现

```python
import socketio
from typing import Optional
import asyncio

class WiFiAdapter(BaseAdapter):
    def __init__(self, config: dict = None):
        super().__init__('wifi')
        self.config = config or {}
        self.host = self.config.get('host', '0.0.0.0')
        self.port = self.config.get('port', 3001)
        self.sio: Optional[socketio.AsyncServer] = None
        self.clients = set()
        
    async def connect(self, device: DeviceInfo = None) -> bool:
        try:
            self.status = AdapterStatus.CONNECTING
            
            self.sio = socketio.AsyncServer(
                async_mode='asgi',
                cors_allowed_origins='*'
            )
            
            @self.sio.event
            async def connect(sid, environ):
                self.clients.add(sid)
                self.status = AdapterStatus.CONNECTED
                self.connected_device = DeviceInfo(
                    id=sid,
                    name=f'Client-{sid[:8]}',
                    adapter_type='wifi',
                    address=environ.get('REMOTE_ADDR', 'unknown')
                )
                
            @self.sio.event
            async def disconnect(sid):
                self.clients.discard(sid)
                if not self.clients:
                    self.status = AdapterStatus.DISCONNECTED
                    self.connected_device = None
                    
            @self.sio.event
            async def clipboard_data(sid, data):
                if self._on_data_received:
                    await self._on_data_received(data)
                    
            return True
            
        except Exception as e:
            self.status = AdapterStatus.ERROR
            return False
            
    async def disconnect(self) -> bool:
        if self.sio:
            await self.sio.shutdown()
            self.sio = None
        self.clients.clear()
        self.status = AdapterStatus.DISCONNECTED
        self.connected_device = None
        return True
        
    async def send(self, data: dict) -> bool:
        if not self.is_connected():
            raise RuntimeError('WiFi adapter not connected')
        await self.sio.emit('clipboard_sync', data)
        return True
```

### 2.4 悬浮面板实现

```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QListWidget, QListWidgetItem
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QMouseEvent

class FloatingPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.drag_position: QPoint = None
        self._setup_ui()
        self._setup_window()
        
    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setFixedSize(300, 400)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.95);
                border-radius: 10px;
            }
        """)
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        self.history_list = QListWidget()
        self.history_list.setStyleSheet("""
            QListWidget {
                border: none;
                background: transparent;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #eee;
            }
            QListWidget::item:hover {
                background-color: #f5f5f5;
            }
        """)
        layout.addWidget(self.history_list)
        
    def add_clipboard_item(self, content: ClipboardContent):
        item = QListWidgetItem(content.preview)
        item.setData(Qt.ItemDataRole.UserRole, content)
        self.history_list.insertItem(0, item)
        
        while self.history_list.count() > 100:
            self.history_list.takeItem(self.history_list.count() - 1)
            
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            
    def mouseMoveEvent(self, event: QMouseEvent):
        if self.drag_position is not None:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            
    def mouseReleaseEvent(self, event: QMouseEvent):
        self.drag_position = None
```

### 2.5 事件总线

```python
from typing import Callable, Dict, List
from dataclasses import dataclass
from enum import Enum

class EventType(Enum):
    CLIPBOARD_CHANGED = 'clipboard_changed'
    DEVICE_CONNECTED = 'device_connected'
    DEVICE_DISCONNECTED = 'device_disconnected'
    SYNC_STARTED = 'sync_started'
    SYNC_COMPLETED = 'sync_completed'
    SYNC_ERROR = 'sync_error'
    SETTINGS_CHANGED = 'settings_changed'

@dataclass
class Event:
    type: EventType
    data: any
    source: str = None

class EventBus:
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        
    def subscribe(self, event_type: EventType, callback: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        
    def unsubscribe(self, event_type: EventType, callback: Callable):
        if event_type in self._subscribers:
            self._subscribers[event_type].remove(callback)
            
    def publish(self, event: Event):
        if event.type in self._subscribers:
            for callback in self._subscribers[event.type]:
                callback(event)
                
    def publish_async(self, event: Event):
        import asyncio
        if event.type in self._subscribers:
            for callback in self._subscribers[event.type]:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(event))
                else:
                    callback(event)
```

## 3. 数据流设计

### 3.1 数据同步流程

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ 系统剪贴板   │────▶│ 剪贴板监听器 │────▶│  事件总线    │
│ 变更事件     │     │              │     │              │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                         ┌────────────────────────┼────────────────────────┐
                         │                        │                        │
                         ▼                        ▼                        ▼
                  ┌──────────────┐        ┌──────────────┐        ┌──────────────┐
                  │ 数据库存储   │        │ 同步管理器   │        │ UI 更新      │
                  │ (SQLite)     │        │              │        │ (信号槽)     │
                  └──────────────┘        └──────┬───────┘        └──────────────┘
                                                 │
                                                 ▼
                                          ┌──────────────┐
                                          │ 适配器层     │
                                          │ (WiFi/BT/USB)│
                                          └──────┬───────┘
                                                 │
                                                 ▼
                                          ┌──────────────┐
                                          │ 远程设备     │
                                          └──────────────┘
```

### 3.2 数据模型

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class ContentType(Enum):
    TEXT = 'text'
    IMAGE = 'image'
    FILE = 'file'

@dataclass
class ClipboardEntry:
    id: str
    content_type: ContentType
    content: str
    preview: str
    timestamp: datetime
    size: int
    favorite: bool = False
    source_device: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'content_type': self.content_type.value,
            'content': self.content,
            'preview': self.preview,
            'timestamp': self.timestamp.isoformat(),
            'size': self.size,
            'favorite': self.favorite,
            'source_device': self.source_device
        }
        
    @classmethod
    def from_dict(cls, data: dict) -> 'ClipboardEntry':
        return cls(
            id=data['id'],
            content_type=ContentType(data['content_type']),
            content=data['content'],
            preview=data['preview'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            size=data['size'],
            favorite=data.get('favorite', False),
            source_device=data.get('source_device')
        )

@dataclass
class SyncMessage:
    action: str  # 'sync', 'request', 'ack'
    data: ClipboardEntry
    sequence: int
    checksum: str
```

## 4. 数据库设计

### 4.1 SQLite 表结构

```sql
-- 剪贴板历史表
CREATE TABLE clipboard_history (
    id TEXT PRIMARY KEY,
    content_type TEXT NOT NULL,
    content TEXT NOT NULL,
    preview TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    size INTEGER DEFAULT 0,
    favorite INTEGER DEFAULT 0,
    source_device TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 设备表
CREATE TABLE devices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    adapter_type TEXT NOT NULL,
    address TEXT,
    last_connected DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 设置表
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_clipboard_timestamp ON clipboard_history(timestamp DESC);
CREATE INDEX idx_clipboard_favorite ON clipboard_history(favorite);
CREATE INDEX idx_devices_type ON devices(adapter_type);
```

### 4.2 数据库操作类

```python
import sqlite3
from typing import List, Optional
from contextlib import contextmanager

class Database:
    def __init__(self, db_path: str = 'clink.db'):
        self.db_path = db_path
        self._init_db()
        
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
            
    def _init_db(self):
        with self.get_connection() as conn:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS clipboard_history (
                    id TEXT PRIMARY KEY,
                    content_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    preview TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    size INTEGER DEFAULT 0,
                    favorite INTEGER DEFAULT 0,
                    source_device TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
    def add_entry(self, entry: ClipboardEntry) -> bool:
        with self.get_connection() as conn:
            conn.execute('''
                INSERT INTO clipboard_history 
                (id, content_type, content, preview, timestamp, size, favorite, source_device)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                entry.id, entry.content_type.value, entry.content,
                entry.preview, entry.timestamp, entry.size,
                entry.favorite, entry.source_device
            ))
        return True
        
    def get_history(self, limit: int = 100) -> List[ClipboardEntry]:
        with self.get_connection() as conn:
            rows = conn.execute('''
                SELECT * FROM clipboard_history 
                ORDER BY timestamp DESC LIMIT ?
            ''', (limit,)).fetchall()
            return [self._row_to_entry(row) for row in rows]
            
    def _row_to_entry(self, row: sqlite3.Row) -> ClipboardEntry:
        return ClipboardEntry(
            id=row['id'],
            content_type=ContentType(row['content_type']),
            content=row['content'],
            preview=row['preview'],
            timestamp=datetime.fromisoformat(row['timestamp']),
            size=row['size'],
            favorite=bool(row['favorite']),
            source_device=row['source_device']
        )
```

## 5. 配置管理

```python
import json
from pathlib import Path
from typing import Any, Dict

class Config:
    DEFAULT_CONFIG = {
        'sync': {
            'auto_sync': True,
            'interval': 500,
            'default_adapter': 'wifi'
        },
        'wifi': {
            'port': 3001,
            'host': '0.0.0.0'
        },
        'bluetooth': {
            'device_name': 'Clink-Service'
        },
        'ui': {
            'theme': 'light',
            'opacity': 0.95,
            'floating_window': {
                'width': 300,
                'height': 400,
                'position': None
            }
        },
        'storage': {
            'max_history': 100,
            'auto_cleanup': True,
            'cleanup_days': 30
        }
    }
    
    def __init__(self, config_path: str = 'config.json'):
        self.config_path = Path(config_path)
        self._config = self._load_config()
        
    def _load_config(self) -> Dict:
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                return self._merge_config(self.DEFAULT_CONFIG, user_config)
        return self.DEFAULT_CONFIG.copy()
        
    def _merge_config(self, default: Dict, user: Dict) -> Dict:
        result = default.copy()
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result
        
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
        
    def set(self, key: str, value: Any):
        keys = key.split('.')
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self._save()
        
    def _save(self):
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)
```

## 6. 性能优化

### 6.1 剪贴板监听优化

- 使用 QTimer 替代轮询线程
- 图片内容使用哈希比对
- 大文件延迟处理

### 6.2 内存管理

- 限制历史记录数量
- 图片压缩存储
- 定期清理过期数据

### 6.3 UI 优化

- 使用虚拟列表渲染长列表
- 图片懒加载
- 异步加载历史记录

## 7. 错误处理

```python
from enum import Enum
from typing import Optional

class ErrorCode(Enum):
    CONNECTION_FAILED = 1001
    SYNC_ERROR = 1002
    CLIPBOARD_ACCESS_DENIED = 1003
    STORAGE_ERROR = 1004
    NETWORK_ERROR = 1005
    BLUETOOTH_ERROR = 1006
    USB_ERROR = 1007

class ClinkError(Exception):
    def __init__(self, code: ErrorCode, message: str, details: Optional[dict] = None):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)
        
    def to_dict(self) -> dict:
        return {
            'code': self.code.value,
            'message': self.message,
            'details': self.details
        }
```

## 8. 多线程注意事项

由于 Python 的 GIL 限制，需要注意：

1. **UI 线程安全** - 所有 UI 操作必须在主线程执行
2. **使用 QThread** - 耗时操作使用 QThread
3. **信号槽通信** - 线程间通过信号槽通信
4. **异步 I/O** - 使用 asyncio 处理网络操作

```python
from PyQt6.QtCore import QThread, pyqtSignal

class SyncWorker(QThread):
    sync_completed = pyqtSignal(bool)
    
    def __init__(self, adapter, data):
        super().__init__()
        self.adapter = adapter
        self.data = data
        
    def run(self):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self.adapter.send(self.data))
            self.sync_completed.emit(result)
        finally:
            loop.close()
```
