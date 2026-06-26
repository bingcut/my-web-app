"""
海南岛周围遇险人员漂移预测系统 - 启动器
打包为独立应用时的主入口点
"""

import sys
import os
import threading
import time
import webbrowser
from pathlib import Path
import logging

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_app_path():
    """获取应用路径（支持打包和开发模式）"""
    if getattr(sys, 'frozen', False):
        # 打包模式：从MEIPASS获取
        return Path(sys._MEIPASS)
    else:
        # 开发模式
        return Path(__file__).parent


def get_base_path():
    """获取应用基础路径（支持打包和开发模式）"""
    if getattr(sys, 'frozen', False):
        # 打包模式
        return Path(sys._MEIPASS)
    else:
        # 开发模式
        return Path(__file__).parent


def get_static_path():
    """获取静态文件路径"""
    if getattr(sys, 'frozen', False):
        # 打包模式：从MEIPASS获取
        return Path(sys._MEIPASS)
    else:
        # 开发模式
        return Path(__file__).parent


def start_server():
    """启动 FastAPI 服务器"""
    try:
        # 获取应用路径
        app_path = get_app_path()
        api_server_path = app_path / "06_api_server.py"
        
        # 导入应用
        import importlib.util
        spec = importlib.util.spec_from_file_location("api_server", str(api_server_path))
        api_server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api_server)
        
        import uvicorn
        
        logger.info("正在启动服务器...")
        
        # 在独立线程中启动服务器
        config = uvicorn.Config(
            api_server.app,
            host="127.0.0.1",
            port=8000,
            log_level="info"
        )
        server = uvicorn.Server(config)
        
        # 运行服务器
        server.run()
        
    except Exception as e:
        logger.error(f"服务器启动失败: {e}")
        import traceback
        traceback.print_exc()
        time.sleep(5)
        sys.exit(1)


def open_browser():
    """延迟打开浏览器"""
    time.sleep(2)  # 等待服务器启动
    
    url = "http://127.0.0.1:8000/"
    
    try:
        webbrowser.open(url)
        logger.info(f"已在浏览器中打开: {url}")
    except Exception as e:
        logger.warning(f"无法自动打开浏览器: {e}")
        logger.info(f"请手动访问: {url}")


def main():
    """主函数"""
    print("=" * 60)
    print("  海南岛周围遇险人员漂移预测系统")
    print("  Hainan Island Drift Prediction System")
    print("=" * 60)
    print()
    print("正在启动应用程序...")
    print()
    
    # 检查端口是否被占用
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 8000))
    sock.close()
    
    if result == 0:
        print("⚠️  端口 8000 已被占用，尝试关闭占用进程...")
        try:
            import subprocess
            subprocess.run(['taskkill', '/F', '/PID', str(result)], 
                         capture_output=True, shell=True)
        except:
            pass
        time.sleep(1)
    
    # 启动浏览器线程
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # 启动服务器
    start_server()


if __name__ == '__main__':
    main()
