@echo off
chcp 65001 > nul
echo ================================================
echo 海洋漂移预测系统 - Web版启动器
echo ================================================
echo.

:: 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

:: 启动Web服务器
echo [1/3] 启动Web服务器 (端口 8080)...
start "Web服务器" python -m http.server 8080

:: 等待服务器启动
timeout /t 2 /nobreak > nul

:: 检查服务器是否启动
netstat -an | findstr ":8080" > nul
if errorlevel 1 (
    echo [错误] Web服务器启动失败
    pause
    exit /b 1
)
echo [完成] Web服务器已启动

:: 检查ngrok是否配置
echo.
echo [2/3] 检查ngrok配置...
if not exist "ngrok.yml" (
    echo [警告] 未检测到ngrok配置文件
    echo.
    echo 请先配置ngrok authtoken：
    echo 1. 访问 https://dashboard.ngrok.com/signup 注册账户
    echo 2. 登录后在 https://dashboard.ngrok.com/get-started/your-authtoken 获取token
    echo 3. 运行此脚本，或手动运行: ngrok config add-authtoken YOUR_TOKEN
    echo.
    echo 配置完成后，重新运行此脚本
    pause
    exit /b 1
)

:: 启动ngrok隧道
echo [3/3] 启动ngrok内网穿透...
start "ngrok隧道" ngrok http 8080

:: 等待ngrok启动
timeout /t 3 /nobreak > nul

echo.
echo ================================================
echo 启动完成！
echo.
echo 请在ngrok窗口中查看访问链接
echo 链接格式类似: https://xxxx-xx.ngrok-free.app
echo.
echo 注意：
echo 1. 不要关闭任何窗口
echo 2. 链接在ngrok重启后会改变
echo 3. 如需停止，按 Ctrl+C 在对应窗口
echo ================================================
echo.
pause
