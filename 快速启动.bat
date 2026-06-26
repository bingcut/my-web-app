@echo off
chcp 65001 > nul
title 海洋漂移预测系统 - 启动中

echo.
echo ========================================
echo 海洋漂移预测系统 Web版
echo ========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python
    echo 请先安装Python 3.7或更高版本
    pause
    exit /b 1
)

:: 启动Web服务器
echo [1/3] 启动Web服务器...
start "Web服务器-端口8080" python -m http.server 8080
timeout /t 2 /nobreak > nul

:: 检查ngrok
where ngrok >nul 2>&1
if errorlevel 1 (
    echo [警告] 未检测到ngrok
    echo 请下载安装: https://ngrok.com/download
    echo.
    echo 您仍可以本地访问: http://localhost:8080
    echo.
)

:: 启动ngrok（如果可用）
where ngrok >nul 2>&1
if not errorlevel 1 (
    echo [2/3] 启动ngrok内网穿透...
    start "ngrok隧道" ngrok http 8080
    timeout /t 3 /nobreak > nul
    
    echo [3/3] 检查连接状态...
    echo.
)

:: 显示结果
echo ========================================
echo.
echo 启动完成！
echo.
echo 本地访问: http://localhost:8080
echo.
echo 如果ngrok已配置成功，请在ngrok窗口中查看远程访问链接
echo 链接格式: https://xxxx-xx.ngrok-free.app
echo.
echo 提示:
echo - 不要关闭命令提示符窗口
echo - 关闭ngrok窗口会断开远程访问
echo - 按 Ctrl+C 可以停止所有服务
echo.
echo ========================================
echo.
echo 按任意键打开浏览器预览...
pause > nul

:: 打开浏览器
start http://localhost:8080
