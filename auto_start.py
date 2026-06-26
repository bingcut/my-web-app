import subprocess
import time
import requests
import os

ngrok_path = r'c:\Users\wrccrq\Documents\trae_projects\kindy\haiyang\ngrok.exe'
output_file = r'c:\Users\wrccrq\Documents\trae_projects\kindy\haiyang\ngrok_url.txt'
port = 8000

print(f"[*] 正在启动ngrok (端口 {port})...")

proc = subprocess.Popen(
    [ngrok_path, 'http', str(port)],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

max_wait = 30
start_time = time.time()
public_url = None

while time.time() - start_time < max_wait:
    try:
        resp = requests.get('http://127.0.0.1:4040/api/tunnels', timeout=5)
        data = resp.json()
        tunnels = data.get('tunnels', [])
        
        https_tunnel = None
        http_tunnel = None
        
        for t in tunnels:
            url = t.get('public_url', '')
            if url.startswith('https://'):
                https_tunnel = url
            elif url.startswith('http://'):
                http_tunnel = url
        
        if https_tunnel:
            public_url = https_tunnel
            break
        elif http_tunnel:
            public_url = http_tunnel
            break
            
    except Exception:
        pass
    
    time.sleep(2)

if public_url:
    with open(output_file, 'w') as f:
        f.write(public_url)
    
    print("=" * 60)
    print("✅ ngrok 启动成功！")
    print("=" * 60)
    print(f"🌐 公网访问链接: {public_url}")
    print(f"📍 本地地址: http://localhost:{port}")
    print(f"📄 URL已保存到: {output_file}")
    print("=" * 60)
    print("\n保持此窗口运行，按 Ctrl+C 停止服务...")
    
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n正在停止ngrok...")
        proc.terminate()
        proc.wait()
        print("ngrok已停止")
else:
    print("❌ 启动ngrok失败！")
    print("可能原因:")
    print("  1. ngrok未配置auth token")
    print("  2. 网络问题")
    print("  3. 端口被占用")
    proc.terminate()
