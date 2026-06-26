@echo off
chcp 65001 >nul
echo ========================================
echo   海南岛周围遇险人员漂移预测系统
echo   完整打包脚本 - Windows 版本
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

echo [1/6] 检查依赖包...
python -c "import fastapi, uvicorn, numpy" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装必要依赖...
    pip install fastapi uvicorn numpy pydantic starlette python-multipart
)

echo.
echo [2/6] 检查 PyInstaller...
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装 PyInstaller...
    pip install pyinstaller
)

echo.
echo [3/6] 清理旧文件...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "独立分发包" rmdir /s /q "独立分发包"

echo.
echo [4/6] 打包应用（这可能需要几分钟）...
pyinstaller --name="海南岛漂移预测系统" --onefile --windowed --add-data="index.html;." --add-data="06_api_server.py;." --hidden-import=uvicorn --hidden-import=fastapi --hidden-import=starlette --hidden-import=pydantic --hidden-import=numpy app_launcher.py

echo.
echo [5/6] 创建独立分发包...
python 创建独立分发包.py

echo.
echo [6/6] 打包完成！
echo.
echo ========================================
echo   打包成功！
echo ========================================
echo.
echo 独立分发包位置:
echo   %cd%\独立分发包\
echo.
echo 使用方法:
echo   1. 进入 '独立分发包' 文件夹
echo   2. 双击 '海南岛漂移预测系统.exe' 运行
echo   3. 软件会自动打开浏览器访问
echo.
echo 分发说明:
echo   - 直接复制整个 '独立分发包' 文件夹
echo   - 发送这个文件夹给其他人即可使用
echo   - 接收者无需安装 Python 或任何依赖
echo.
pause
