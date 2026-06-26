#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统验证脚本 - 检查所有组件是否就绪
"""

import sys
import subprocess
import socket
import os

def check_python():
    """检查Python"""
    try:
        version = sys.version_info
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    except:
        print("❌ Python未安装")
        return False

def check_ngrok():
    """检查ngrok"""
    try:
        result = subprocess.run(['ngrok', '--version'], 
                              capture_output=True, text=True, timeout=5)
        print(f"✅ ngrok已安装: {result.stdout.strip()}")
        
        # 检查authtoken
        result = subprocess.run(['ngrok', 'config', 'check-authtoken'],
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ ngrok authtoken已配置")
            return True
        else:
            print("⚠️  ngrok authtoken未配置")
            print("   请运行: ngrok config add-authtoken YOUR_TOKEN")
            return False
    except FileNotFoundError:
        print("❌ ngrok未安装")
        print("   请下载: https://ngrok.com/download")
        return False
    except:
        print("⚠️  ngrok检查失败")
        return False

def check_web_server():
    """检查Web服务器"""
    try:
        import urllib.request
        response = urllib.request.urlopen('http://localhost:8080', timeout=2)
        print("✅ Web服务器正在运行 (http://localhost:8080)")
        return True
    except:
        print("⚠️  Web服务器未运行")
        print("   请运行: python -m http.server 8080")
        return False

def check_port():
    """检查端口"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('127.0.0.1', 8080))
        sock.close()
        print("✅ 端口8080可用")
        return True
    except:
        print("⚠️  端口8080已被占用")
        return False

def main():
    print("\n" + "="*50)
    print("  海洋漂移预测系统 - 环境检查")
    print("="*50 + "\n")
    
    results = []
    results.append(("Python", check_python()))
    results.append(("端口8080", check_port()))
    results.append(("Web服务器", check_web_server()))
    results.append(("ngrok", check_ngrok()))
    
    print("\n" + "="*50)
    print("  检查结果汇总")
    print("="*50)
    
    all_passed = True
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"  {name}: {status}")
        if not passed and name != "ngrok":
            all_passed = False
    
    print("\n" + "="*50)
    
    if all_passed:
        print("\n🎉 所有必需组件已就绪！")
        print("\n下一步:")
        print("1. 双击运行 '快速启动.bat'")
        print("2. 或运行 'python 智能启动器.py'")
        print("3. 获取远程访问链接")
    else:
        print("\n⚠️  部分组件未就绪")
        print("\n请按照提示解决上述问题后重试")
    
    print("="*50 + "\n")

if __name__ == '__main__':
    main()
    input("按Enter键退出...")
