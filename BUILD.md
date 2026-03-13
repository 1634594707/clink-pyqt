# 构建说明

## 环境要求

- Python 3.10+
- Windows 10/11

## 安装依赖

```bash
pip install -r requirements.txt
```

## 开发运行

```bash
python main.py
```

## 打包发布

### Windows

双击运行构建脚本：

```bash
build_windows.bat
```

或手动执行：

```bash
python -m PyInstaller Clink.spec --clean --noconfirm
```

构建完成后，可执行文件位于 `dist/Clink.exe`

## 打包输出

- `dist/Clink.exe` - 单文件可执行程序
- `dist/Clink-Portable/` - 便携版文件夹

## 注意事项

1. 首次运行时会生成 `config.json` 配置文件
2. 数据库文件默认保存在程序目录下的 `clink.db`
3. 需要管理员权限才能设置开机自启
