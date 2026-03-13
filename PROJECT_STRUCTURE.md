# Qt+Python 项目结构文档

## 目录结构

```
Qt+Python/
├── main.py                    # 应用程序入口
├── requirements.txt           # Python 依赖
├── setup.py                   # 安装配置
├── README.md                  # 项目说明文档
├── PROJECT_STRUCTURE.md       # 项目结构文档
├── DESIGN.md                  # 设计文档
│
├── src/                       # 源代码目录
│   ├── __init__.py
│   │
│   ├── ui/                    # UI 模块
│   │   ├── __init__.py
│   │   ├── main_window.py     # 主窗口
│   │   ├── floating_panel.py  # 悬浮面板
│   │   ├── settings_dialog.py # 设置对话框
│   │   ├── tray_icon.py       # 系统托盘
│   │   │
│   │   ├── widgets/           # 自定义控件
│   │   │   ├── __init__.py
│   │   │   ├── clipboard_item.py    # 剪贴板项控件
│   │   │   ├── history_list.py      # 历史列表控件
│   │   │   ├── search_bar.py        # 搜索栏控件
│   │   │   └── device_card.py       # 设备卡片控件
│   │   │
│   │   └── styles/            # 样式文件
│   │       ├── __init__.py
│   │       ├── dark.qss       # 暗色主题
│   │       └── light.qss      # 亮色主题
│   │
│   ├── core/                  # 核心模块
│   │   ├── __init__.py
│   │   ├── clipboard_monitor.py    # 剪贴板监听器
│   │   ├── sync_manager.py         # 同步管理器
│   │   ├── device_manager.py       # 设备管理器
│   │   └── event_bus.py            # 事件总线
│   │
│   ├── adapters/              # 同步适配器
│   │   ├── __init__.py
│   │   ├── base.py            # 适配器基类
│   │   ├── wifi_adapter.py    # WiFi 适配器
│   │   ├── bluetooth_adapter.py    # 蓝牙适配器
│   │   └── usb_adapter.py     # USB 适配器
│   │
│   ├── storage/               # 存储模块
│   │   ├── __init__.py
│   │   ├── database.py        # 数据库管理
│   │   ├── models.py          # 数据模型
│   │   └── migrations/        # 数据库迁移
│   │       └── 001_init.sql
│   │
│   ├── utils/                 # 工具模块
│   │   ├── __init__.py
│   │   ├── logger.py          # 日志工具
│   │   ├── config.py          # 配置管理
│   │   ├── crypto.py          # 加密工具
│   │   └── platform_utils.py  # 平台工具
│   │
│   └── constants/             # 常量定义
│       ├── __init__.py
│       ├── app_constants.py   # 应用常量
│       └── error_codes.py     # 错误码
│
├── resources/                 # 资源文件
│   ├── icons/                 # 图标资源
│   │   ├── icon.ico           # Windows 图标
│   │   ├── icon.icns          # macOS 图标
│   │   ├── icon.png           # Linux 图标
│   │   │
│   │   └── tray/              # 托盘图标
│   │       ├── normal.png
│   │       ├── connected.png
│   │       └── disconnected.png
│   │
│   ├── fonts/                 # 字体文件
│   │   └── Roboto/
│   │
│   └── sounds/                # 提示音
│       └── notification.wav
│
├── config/                    # 配置文件
│   ├── default_config.json    # 默认配置
│   └── logging.conf           # 日志配置
│
├── tests/                     # 测试文件
│   ├── __init__.py
│   ├── conftest.py            # pytest 配置
│   ├── unit/                  # 单元测试
│   │   ├── __init__.py
│   │   ├── test_clipboard_monitor.py
│   │   ├── test_adapters.py
│   │   └── test_storage.py
│   │
│   └── integration/           # 集成测试
│       ├── __init__.py
│       └── test_sync.py
│
├── scripts/                   # 脚本文件
│   ├── build_windows.bat      # Windows 构建脚本
│   ├── build_macos.sh         # macOS 构建脚本
│   └── build_linux.sh         # Linux 构建脚本
│
└── docs/                      # 文档目录
    ├── api.md                 # API 文档
    └── user_guide.md          # 用户指南
```

## 模块说明

### UI 模块 (src/ui/)

负责所有用户界面的实现，基于 PyQt6 构建。

- **floating_panel.py** - 悬浮剪贴板面板，无边框置顶窗口
- **settings_dialog.py** - 设置对话框，配置连接和同步选项
- **tray_icon.py** - 系统托盘图标，提供快捷操作
- **widgets/** - 自定义可复用控件

### 核心模块 (src/core/)

应用的核心业务逻辑。

- **clipboard_monitor.py** - 监听系统剪贴板变化
- **sync_manager.py** - 协调各适配器进行数据同步
- **device_manager.py** - 管理已连接设备
- **event_bus.py** - 模块间事件通信

### 适配器模块 (src/adapters/)

多协议同步适配器实现。

- **wifi_adapter.py** - 基于 python-socketio 的 WiFi 同步
- **bluetooth_adapter.py** - 基于 pybluez 的蓝牙同步
- **usb_adapter.py** - 基于 pyusb 的 USB 同步

### 存储模块 (src/storage/)

数据持久化相关。

- **database.py** - SQLite 数据库操作
- **models.py** - 数据模型定义（使用 dataclass 或 SQLAlchemy）

## 文件命名规范

- Python 文件使用下划线命名：`clipboard_monitor.py`
- 类名使用大驼峰命名：`ClipboardMonitor`
- 常量使用大写下划线命名：`MAX_HISTORY_SIZE`
- 配置文件使用小写连字符：`default-config.json`

## 代码组织原则

1. **模块化设计** - 按功能划分模块，降低耦合
2. **依赖注入** - 使用依赖注入解耦组件
3. **类型提示** - 使用 Python 类型提示提高代码可读性
4. **异步编程** - 使用 asyncio 处理 I/O 密集操作
5. **配置分离** - 配置与代码分离，便于部署

## 依赖管理

### requirements.txt 结构

```
# UI 框架
PyQt6>=6.5.0

# 网络通信
python-socketio>=5.8.0
websocket-client>=1.5.0

# 蓝牙
pybluez>=0.23

# USB
pyusb>=1.2.0

# 数据存储
sqlalchemy>=2.0.0

# 加密
cryptography>=40.0.0

# 工具
pyinstaller>=5.0.0
python-dotenv>=1.0.0

# 开发依赖
pytest>=7.0.0
pytest-asyncio>=0.21.0
black>=23.0.0
mypy>=1.0.0
```
