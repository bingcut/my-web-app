#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海洋漂移预测系统 - 智能启动器
自动完成所有配置并生成访问链接
"""

import os
import sys
import time
import socket
import subprocess
import webbrowser
from pathlib import Path
import json

def print_banner():
    """打印横幅"""
    print("\n" + "="*70)
    print("  🌊  海洋漂移预测系统 - Web版一键启动器  🌊")
    print("="*70)

def check_requirements():
    """检查系统要求"""
    print("\n[检查环境...]")
    
    # 检查Python
    try:
        version = sys.version_info
        print(f"  ✅ Python {version.major}.{version.minor}.{version.micro}")
    except:
        print("  ❌ 未找到Python，请先安装Python 3.7+")
        return False
    
    # 检查ngrok
    try:
        result = subprocess.run(['ngrok', '--version'], 
                              capture_output=True, text=True, timeout=5)
        version = result.stdout.strip()
        print(f"  ✅ ngrok已安装: {version}")
    except FileNotFoundError:
        print("  ❌ 未找到ngrok")
        print("     请下载安装: https://ngrok.com/download")
        return False
    except:
        print("  ❌ ngrok检查失败")
        return False
    
    return True

def check_port(port):
    """检查端口是否可用"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('127.0.0.1', port))
        sock.close()
        return True
    except:
        return False

def start_web_server(port=8080):
    """启动Web服务器"""
    print(f"\n[1/4] 启动Web服务器 (端口 {port})...")
    
    if not check_port(port):
        print(f"  ⚠️  端口 {port} 已被占用")
        print("     假设Web服务器已在运行...")
    else:
        # 启动服务器
        server_process = subprocess.Popen(
            [sys.executable, '-m', 'http.server', str(port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=Path(__file__).parent,
            creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
        )
        print(f"  ✅ Web服务器已启动")
        time.sleep(1.5)
    
    # 验证服务器是否运行
    try:
        import urllib.request
        urllib.request.urlopen(f'http://localhost:{port}', timeout=2)
        print("  ✅ 服务器响应正常")
        return True
    except:
        print("  ❌ 服务器启动失败")
        return False

def setup_ngrok():
    """检查和设置ngrok"""
    print("\n[2/4] 检查ngrok配置...")
    
    # 检查authtoken
    try:
        result = subprocess.run(['ngrok', 'config', 'check-authtoken'],
                              capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0 or 'valid' in result.stdout.lower():
            print("  ✅ ngrok authtoken已配置")
            return True
    except:
        pass
    
    print("  ⚠️  ngrok authtoken未配置")
    print("\n  请选择配置方式:")
    print("  1. 手动输入authtoken")
    print("  2. 跳过（仅本地访问）")
    
    choice = input("\n  请输入选项 (1/2): ").strip()
    
    if choice == '1':
        print("\n  请获取authtoken:")
        print("  1. 访问 https://dashboard.ngrok.com/signup 注册")
        print("  2. 登录 https://dashboard.ngrok.com/get-started/your-authtoken")
        print("  3. 复制authtoken")
        
        authtoken = input("\n  请粘贴authtoken: ").strip()
        
        if authtoken:
            try:
                result = subprocess.run(['ngrok', 'config', 'add-authtoken', authtoken],
                                      capture_output=True, timeout=10)
                if result.returncode == 0:
                    print("  ✅ authtoken配置成功!")
                    return True
                else:
                    print(f"  ❌ 配置失败: {result.stderr}")
            except Exception as e:
                print(f"  ❌ 配置失败: {e}")
    
    return False

def start_ngrok(port=8080):
    """启动ngrok并获取链接"""
    print("\n[3/4] 启动ngrok内网穿透...")
    
    try:
        # 启动ngrok进程
        process = subprocess.Popen(
            ['ngrok', 'http', str(port), '--log', 'stdout'],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            buflinesize=1
        )
        
        print("  等待ngrok启动...")
        time.sleep(4)
        
        # 尝试获取链接
        url = None
        for _ in range(10):  # 尝试10次
            try:
                import urllib.request
                import json
                response = urllib.request.urlopen('http://localhost:4040/api/tunnels', timeout=2)
                data = json.loads(response.read().decode())
                
                for tunnel in data.get('tunnels', []):
                    if tunnel.get('proto') == 'https':
                        url = tunnel.get('public_url')
                        break
                
                if url:
                    break
            except:
                pass
            time.sleep(1)
        
        if url:
            print(f"  ✅ 隧道已创建!")
            return url, process
        else:
            print("  ⚠️  未能自动获取链接")
            return None, process
            
    except Exception as e:
        print(f"  ❌ ngrok启动失败: {e}")
        return None, None

def display_result(url, port):
    """显示结果"""
    print("\n[4/4] 显示访问信息...")
    
    print("\n" + "="*70)
    print("  🎉  启动成功！")
    print("="*70)
    
    if url:
        print(f"\n  📱 远程访问链接:")
        print(f"\n  🔗  {url}\n")
        
        print("  使用说明:")
        print("  • 直接在浏览器中打开上方链接")
        print("  • 可以将此链接分享给任何人")
        print("  • 链接支持电脑和手机浏览器")
        print("  • 保持此窗口打开，不要关闭")
        
        # 询问是否打开浏览器
        open_browser = input("\n  是否自动打开浏览器? (y/n): ").strip().lower()
        if open_browser == 'y':
            webbrowser.open(url)
    else:
        print(f"\n  ⚠️  ngrok未完全配置")
        print(f"  本地访问: http://localhost:{port}")
        print("\n  如需远程访问，请配置ngrok authtoken")
    
    print("\n" + "="*70)
    print("  按 Ctrl+C 停止服务")
    print("="*70 + "\n")
    
    return url

def main():
    """主函数"""
    print_banner()
    
    # 检查环境
    if not check_requirements():
        input("\n按Enter键退出...")
        return
    
    # 启动Web服务器
    if not start_web_server():
        input("\n按Enter键退出...")
        return
    
    # 设置ngrok
    ngrok_ready = setup_ngrok()
    
    # 启动ngrok
    url, process = start_ngrok()
    
    # 显示结果
    display_result(url if ngrok_ready else None, 8080)
    
    # 保持运行
    if process:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n正在停止服务...")
            process.terminate()
            process.wait(timeout=5)
            print("✅ 服务已停止")
    
    input("\n按Enter键退出...")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消启动")
    except Exception as e:
        print(f"\n\n发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按Enter键退出...")
