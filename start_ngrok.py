import subprocess
import time
import requests
import sys

def start_ngrok(port=8000):
    """启动ngrok并返回公网URL"""
    ngrok_path = r'c:\Users\wrccrq\Documents\trae_projects\kindy\haiyang\ngrok.exe'
    
    print(f"正在启动ngrok，端口: {port}...")
    proc = subprocess.Popen(
        [ngrok_path, 'http', str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    time.sleep(5)
    
    try:
        resp = requests.get('http://127.0.0.1:4040/api/tunnels', timeout=10)
        data = resp.json()
        tunnels = data.get('tunnels', [])
        
        if tunnels:
            for tunnel in tunnels:
                public_url = tunnel.get('public_url', '')
                if public_url.startswith('https://'):
                    print(f"\n✅ ngrok启动成功！")
                    print(f"\n🌐 远程访问链接: {public_url}")
                    print(f"\n📱 手机/电脑都可以用这个链接访问")
                    return public_url, proc
            for tunnel in tunnels:
                public_url = tunnel.get('public_url', '')
                if public_url:
                    print(f"\n✅ ngrok启动成功！")
                    print(f"\n🌐 远程访问链接: {public_url}")
                    return public_url, proc
        
        print("❌ 未找到ngrok隧道")
        return None, proc
        
    except Exception as e:
        print(f"❌ 获取ngrok URL失败: {e}")
        return None, proc

if __name__ == '__main__':
    url, proc = start_ngrok(8000)
    if url:
        print("\n" + "="*60)
        print("🚀 服务已启动！")
        print(f"📍 本地地址: http://localhost:8000")
        print(f"🌍 公网地址: {url}")
        print("="*60)
        print("\n按 Ctrl+C 停止服务...")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在停止服务...")
            proc.terminate()
    else:
        print("\nngrok启动失败，请检查是否已配置auth token")
        print("运行: ngrok config add-authtoken <your-token>")
