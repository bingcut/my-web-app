@echo off
chcp 65001 >nul
echo ========================================
echo   海南岛周围遇险人员漂移预测系统
echo   打包脚本 - Windows 版本
echo ========================================
echo.

:: 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/5] 检查依赖包...
python -c "import fastapi, uvicorn, numpy" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装必要依赖...
    pip install fastapi uvicorn numpy pydantic starlette python-multipart
)

echo.
echo [2/5] 检查 PyInstaller...
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装 PyInstaller...
    pip install pyinstaller
)

echo.
echo [3/5] 生成打包规范文件...
python build_package.py

echo.
echo [4/5] 开始打包（这可能需要几分钟）...
pyinstaller "海南岛漂移预测系统.spec" --clean

echo.
echo [5/5] 打包完成！
echo.
echo ========================================
echo   打包成功！
echo ========================================
echo.
echo 可执行文件位置:
echo   dist\海南岛漂移预测系统\海南岛漂移预测系统.exe
echo.
echo 使用方法:
echo   1. 进入 dist\海南岛漂移预测系统 目录
echo   2. 双击 "海南岛漂移预测系统.exe" 运行
echo   3. 软件会自动打开浏览器访问
echo.
echo 分发说明:
echo   - 可以直接复制整个 "海南岛漂移预测系统" 文件夹
echo   - 只需发送这个文件夹给其他人即可
echo   - 接收者无需安装 Python 或任何依赖
echo.
pause
