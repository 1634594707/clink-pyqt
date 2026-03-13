@echo off
REM Build script for Clink on Windows

echo ========================================
echo Clink Build Script for Windows
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.10+.
    pause
    exit /b 1
)

REM Check PyInstaller
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    python -m pip install pyinstaller
)

echo.
echo Step 1: Cleaning previous builds...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"

echo.
echo Step 2: Building executable...
python -m PyInstaller Clink.spec --clean --noconfirm

echo.
echo Step 3: Checking build...
if exist "dist\Clink.exe" (
    echo.
    echo ========================================
    echo Build successful!
    echo Executable: dist\Clink.exe
    echo ========================================
) else (
    echo.
    echo Error: Build failed. Check output above.
    pause
    exit /b 1
)

echo.
echo Step 4: Creating portable package...
if exist "dist\Clink-Portable" rmdir /s /q "dist\Clink-Portable"
mkdir "dist\Clink-Portable"
copy "dist\Clink.exe" "dist\Clink-Portable\"

REM Copy default config
if not exist "dist\Clink-Portable\config" mkdir "dist\Clink-Portable\config"
copy "config\default_config.json" "dist\Clink-Portable\config\"

echo.
echo ========================================
echo Build complete!
echo.
echo Single executable: dist\Clink.exe
echo Portable folder:  dist\Clink-Portable\
echo ========================================
pause
