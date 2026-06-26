#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海洋漂移预测系统 - Web版一键启动器
自动配置ngrok并创建远程访问链接
"""

import os
import sys
import time
import socket
import subprocess
import webbrowser
from pathlib import Path

def check_port(port):
    """检查端口是否被占用"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('127.0.0.1', port))
        sock.close()
        return False  # 端口未被占用
    except:
        return True  # 端口已被占用

def start_web_server(port=8080):
    """启动Web服务器"""
    print(f"\n[步骤1/3] 启动Web服务器 (端口 {port})...")
    
    if check_port(port):
        print(f"  ⚠️  端口 {port} 已被占用，Web服务器可能已在运行")
    else:
        # 启动Web服务器
        server_process = subprocess.Popen(
            [sys.executable, '-m', 'http.server', str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=Path(__file__).parent
        )
        print(f"  ✅ Web服务器已启动 (PID: {server_process.pid})")
        time.sleep(1)
    
    return True

def setup_ngrok():
    """检查和配置ngrok"""
    print("\n[步骤2/3] 检查ngrok配置...")
    
    # 检查ngrok是否安装
    try:
        result = subprocess.run(['ngrok', '--version'], 
                              capture_output=True, text=True)
        print(f"  ✅ ngrok已安装: {result.stdout.strip()}")
    except FileNotFoundError:
        print("  ❌ 未找到ngrok，请先安装ngrok:")
        print("     https://ngrok.com/download")
        return False
    
    # 检查authtoken
    try:
        result = subprocess.run(['ngrok', 'config', 'check-authtoken'],
                              capture_output=True, text=True)
        if 'valid' in result.stdout.lower() or 'invalid' not in result.stdout.lower():
            print("  ✅ ngrok authtoken已配置")
            return True
    except:
        pass
    
    print("  ⚠️  ngrok未配置authtoken")
    print("\n  请按以下步骤配置:")
    print("  1. 访问 https://dashboard.ngrok.com/signup 注册免费账户")
    print("  2. 登录后访问 https://dashboard.ngrok.com/get-started/your-authtoken")
    print("  3. 复制您的authtoken")
    print("  4. 在下方粘贴您的authtoken:")
    
    authtoken = input("\n  请输入authtoken: ").strip()
    
    if authtoken:
        try:
            subprocess.run(['ngrok', 'config', 'add-authtoken', authtoken],
                          capture_output=True)
            print("  ✅ authtoken配置成功!")
            return True
        except Exception as e:
            print(f"  ❌ 配置失败: {e}")
            return False
    
    return False

def start_ngrok_tunnel(port=8080):
    """启动ngrok隧道"""
    print("\n[步骤3/3] 启动ngrok内网穿透...")
    
    try:
        # 启动ngrok
        process = subprocess.Popen(
            ['ngrok', 'http', str(port), '--log', 'stdout'],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        
        print("  等待ngrok启动...")
        time.sleep(5)
        
        # 尝试从ngrok API获取链接
        try:
            import requests
            time.sleep(2)
            response = requests.get('http://localhost:4040/api/tunnels')
            tunnels = response.json().get('tunnels', [])
            
            for tunnel in tunnels:
                if tunnel.get('proto') == 'https':
                    public_url = tunnel.get('public_url')
                    print(f"\n{'='*60}")
                    print(f"🎉 访问链接已生成!")
                    print(f"{'='*60}")
                    print(f"\n📱 请复制以下链接在浏览器中打开:\n")
                    print(f"   {public_url}")
                    print(f"\n{'='*60}")
                    print(f"\n提示:")
                    print(f"• 链接可以分享给任何人远程访问")
                    print(f"• 链接在ngrok重启后会改变")
                    print(f"• 保持此窗口打开，不要关闭")
                    print(f"• 按 Ctrl+C 停止服务")
                    print(f"{'='*60}\n")
                    
                    # 自动打开浏览器
                    # webbrowser.open(public_url)
                    
                    return public_url, process
        except Exception as e:
            print(f"  尝试从输出中提取链接...")
            # 从输出中提取链接
            for line in iter(process.stdout.readline, ''):
                if 'ngrok-free.app' in line:
                    url = line.strip().split('->')[-1].strip()
                    print(f"\n🎉 访问链接: {url}\n")
                    return url, process
                if 'error' in line.lower():
                    print(f"  错误: {line}")
            
    except Exception as e:
        print(f"  ❌ 启动ngrok失败: {e}")
        return None, None

def main():
    print("="*60)
    print("  海洋漂移预测系统 - Web版一键启动器")
    print("="*60)
    print("\n此工具将帮助您:")
    print("1. 启动本地Web服务器")
    print("2. 配置ngrok内网穿透")
    print("3. 生成远程访问链接")
    
    # 启动Web服务器
    if not start_web_server():
        return
    
    # 配置ngrok
    if not setup_ngrok():
        print("\n请先配置ngrok authtoken后再试")
        print("或者手动启动Web服务器后访问: http://localhost:8080")
        return
    
    # 启动ngrok隧道
    url, process = start_ngrok_tunnel()
    
    if url and process:
        print("\n✅ 启动成功!")
        try:
            # 保持运行
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n正在停止服务...")
            process.terminate()
            process.wait()
            print("✅ 服务已停止")
    else:
        print("\n⚠️  未能获取访问链接")
        print("请检查ngrok是否正常运行")
        print(f"本地访问: http://localhost:8080")

if __name__ == '__main__':
    main()
