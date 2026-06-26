#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海洋漂移预测系统 - 自动配置工具
一键完成ngrok配置和启动服务
"""

import subprocess
import time
import os
import sys

def clear_screen():
    """清屏"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_step(title):
    """打印步骤标题"""
    print(f"\n{'='*50}")
    print(f"  {title}")
    print(f"{'='*50}")

def get_authtoken():
    """获取用户的authtoken"""
    print_step("🔑 步骤1: 输入ngrok Authtoken")
    print("\n请从ngrok仪表盘复制您的authtoken:")
    print("https://dashboard.ngrok.com/get-started/your-authtoken")
    print("\n粘贴您的authtoken (然后按Enter):")
    authtoken = input("➜ ").strip()
    
    if not authtoken:
        print("\n❌ 错误: 请输入有效的authtoken")
        return None
    
    return authtoken

def configure_ngrok(authtoken):
    """配置ngrok"""
    print_step("⚙️ 步骤2: 配置ngrok")
    
    try:
        result = subprocess.run(
            ['.\\ngrok.exe', 'config', 'add-authtoken', authtoken],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            print("✅ ngrok配置成功!")
            return True
        else:
            print(f"❌ 配置失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 配置失败: {e}")
        return False

def start_web_server():
    """启动Web服务器"""
    print_step("🚀 步骤3: 启动Web服务器")
    
    try:
        # 检查端口是否被占用
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(('127.0.0.1', 8080))
            sock.close()
        except:
            print("⚠️  端口8080已被占用，假设服务器已在运行")
            return True
        
        # 启动服务器
        subprocess.Popen(
            [sys.executable, '-m', 'http.server', '8080'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        time.sleep(2)
        print("✅ Web服务器启动成功!")
        return True
    except Exception as e:
        print(f"❌ Web服务器启动失败: {e}")
        return False

def start_ngrok():
    """启动ngrok并获取链接"""
    print_step("🌐 步骤4: 创建内网穿透隧道")
    
    try:
        # 启动ngrok
        process = subprocess.Popen(
            ['.\\ngrok.exe', 'http', '8080'],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        
        print("等待ngrok启动...")
        time.sleep(5)
        
        # 尝试从API获取链接
        try:
            import urllib.request
            import json
            
            for _ in range(5):
                try:
                    response = urllib.request.urlopen('http://localhost:4040/api/tunnels', timeout=2)
                    data = json.loads(response.read().decode())
                    
                    for tunnel in data.get('tunnels', []):
                        if tunnel.get('proto') == 'https':
                            url = tunnel.get('public_url')
                            print(f"\n🎉 远程访问链接已生成!")
                            print(f"\n🔗 {url}")
                            print(f"\n✅ ngrok隧道创建成功!")
                            return url
                except:
                    time.sleep(1)
            
            print("⚠️  未能自动获取链接，请在ngrok窗口中查看")
            return None
            
        except Exception as e:
            print(f"⚠️  获取链接失败: {e}")
            print("请在ngrok窗口中查看远程访问链接")
            return None
            
    except Exception as e:
        print(f"❌ ngrok启动失败: {e}")
        return None

def show_result(url):
    """显示最终结果"""
    print_step("🎯 配置完成")
    
    print("\n" + "="*50)
    print("  🎉 启动成功！")
    print("="*50)
    
    if url:
        print(f"\n📱 远程访问链接:")
        print(f"\n   {url}")
        print(f"\n💡 使用说明:")
        print("• 复制上方链接在浏览器中打开")
        print("• 可以将此链接分享给任何人")
        print("• 保持命令窗口打开，不要关闭")
        print("• 按 Ctrl+C 停止服务")
    else:
        print("\n⚠️  远程链接未自动获取")
        print("请查看ngrok窗口获取访问链接")
        print(f"\n本地访问: http://localhost:8080")
    
    print("\n" + "="*50)

def main():
    clear_screen()
    
    print("🌊 海洋漂移预测系统 - 自动配置工具")
    print("="*50)
    print("\n此工具将帮您自动完成:")
    print("1. 配置ngrok authtoken")
    print("2. 启动Web服务器")
    print("3. 创建内网穿透隧道")
    print("4. 生成远程访问链接")
    
    # 步骤1: 获取authtoken
    authtoken = get_authtoken()
    if not authtoken:
        input("\n按Enter键退出...")
        return
    
    # 步骤2: 配置ngrok
    if not configure_ngrok(authtoken):
        input("\n按Enter键退出...")
        return
    
    # 步骤3: 启动Web服务器
    if not start_web_server():
        input("\n按Enter键退出...")
        return
    
    # 步骤4: 启动ngrok
    url = start_ngrok()
    
    # 显示结果
    show_result(url)
    
    input("\n按Enter键继续...")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消配置")
    except Exception as e:
        print(f"\n\n发生错误: {e}")
        input("\n按Enter键退出...")
