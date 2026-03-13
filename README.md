# Clink - Qt+Python 跨设备剪贴板同步应用

## 项目简介

Clink 是一款结合 Qt 跨平台 UI 能力和 Python 快速开发优势的剪贴板同步应用。核心逻辑用 Python 实现，UI 层用 Qt 构建悬浮面板，兼顾开发效率与性能，支持 Windows、macOS 和 Linux 系统。

## 核心特性

- **原生悬浮面板** - 基于 Qt 的原生 UI，系统级置顶窗口
- **多协议同步** - 支持 WiFi、蓝牙、USB 三种连接方式
- **跨平台支持** - Windows、macOS、Linux 全平台覆盖
- **实时同步** - 剪贴板内容变更自动同步到已连接设备
- **历史记录** - SQLite 本地存储剪贴板历史
- **轻量高效** - Python 开发，打包体积约 50MB

## 技术栈

| 模块 | 技术选型 | 说明 |
|------|----------|------|
| UI 框架 | PyQt6 | 悬浮面板/跨平台 UI |
| 核心逻辑 | Python 3.10+ | 剪贴板监听/适配器 |
| 通信层 | python-socketio + pybluez + pyusb | 多协议同步 |
| 剪贴板监听 | PyQt6.QtClipboard | 系统剪贴板监控 |
| 数据存储 | SQLite3 | 本地历史存储 |
| 打包工具 | PyInstaller | 跨平台打包 |

## 快速开始

### 环境要求

- Python 3.10+
- pip 21+

### 安装依赖

```bash
cd Qt+Python
pip install -r requirements.txt
```

### 开发模式

```bash
python main.py
```

### 构建打包

```bash
# 安装打包工具
pip install pyinstaller

# Windows
pyinstaller --windowed --onefile --icon=resources/icons/icon.ico main.py

# macOS
pyinstaller --windowed --onefile --icon=resources/icons/icon.icns main.py

# Linux
pyinstaller --windowed --onefile main.py
```

## 项目结构

详见 [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md)

## 设计文档

详见 [DESIGN.md](./DESIGN.md)

## 许可证

MIT License
