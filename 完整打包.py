"""
海南岛周围遇险人员漂移预测系统 - 完整打包脚本
"""

import os
import shutil
import subprocess
from pathlib import Path

def main():
    print("=" * 60)
    print("  海南岛周围遇险人员漂移预测系统")
    print("  完整打包脚本")
    print("=" * 60)
    print()
    
    current_dir = Path(__file__).parent
    
    # 1. 检查Python
    print("[1/6] 检查Python...")
    try:
        result = subprocess.run(['python', '--version'], capture_output=True, text=True)
        print(f"✓ Python已安装: {result.stdout.strip()}")
    except:
        print("✗ 错误：未找到Python")
        return
    
    # 2. 安装依赖
    print("\n[2/6] 检查依赖包...")
    try:
        subprocess.run(['python', '-c', 'import fastapi, uvicorn, numpy'], 
                      capture_output=True, check=True)
        print("✓ 依赖包已安装")
    except:
        print("  正在安装依赖包...")
        subprocess.run(['pip', 'install', 'fastapi', 'uvicorn', 'numpy', 
                      'pydantic', 'starlette', 'python-multipart'])
        print("✓ 依赖包安装完成")
    
    # 3. 检查PyInstaller
    print("\n[3/6] 检查PyInstaller...")
    try:
        subprocess.run(['python', '-c', 'import PyInstaller'], 
                      capture_output=True, check=True)
        print("✓ PyInstaller已安装")
    except:
        print("  正在安装PyInstaller...")
        subprocess.run(['pip', 'install', 'pyinstaller'])
        print("✓ PyInstaller安装完成")
    
    # 4. 清理旧文件
    print("\n[4/6] 清理旧文件...")
    for folder in ['dist', 'build', '独立分发包']:
        folder_path = current_dir / folder
        if folder_path.exists():
            shutil.rmtree(folder_path)
            print(f"  已删除: {folder}")
    
    # 5. 打包应用
    print("\n[5/6] 打包应用（这可能需要几分钟）...")
    cmd = [
        'pyinstaller',
        '--name=海南岛漂移预测系统',
        '--onefile',
        '--windowed',
        '--add-data=index.html;.',
        '--add-data=06_api_server.py;.',
        '--hidden-import=uvicorn',
        '--hidden-import=fastapi',
        '--hidden-import=starlette',
        '--hidden-import=pydantic',
        '--hidden-import=numpy',
        'app_launcher.py'
    ]
    
    result = subprocess.run(cmd, cwd=current_dir)
    if result.returncode != 0:
        print("✗ 打包失败")
        return
    
    print("✓ 打包完成")
    
    # 6. 创建独立分发包
    print("\n[6/6] 创建独立分发包...")
    package_dir = current_dir / "独立分发包"
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir()
    
    # 复制exe
    exe_source = current_dir / "dist" / "海南岛漂移预测系统.exe"
    if exe_source.exists():
        shutil.copy(exe_source, package_dir / "海南岛漂移预测系统.exe")
        print(f"  ✓ 已复制: 海南岛漂移预测系统.exe")
    
    # 复制必要文件
    for file_name in ['index.html', '06_api_server.py', 'manifest.json', 'service-worker.js']:
        source = current_dir / file_name
        if source.exists():
            shutil.copy(source, package_dir / file_name)
            print(f"  ✓ 已复制: {file_name}")
    
    print()
    print("=" * 60)
    print("  打包成功！")
    print("=" * 60)
    print()
    print(f"独立分发包位置:")
    print(f"  {package_dir}")
    print()
    print("使用方法:")
    print("  1. 进入 '独立分发包' 文件夹")
    print("  2. 双击 '海南岛漂移预测系统.exe' 运行")
    print("  3. 软件会自动打开浏览器访问")
    print()
    print("分发说明:")
    print("  - 直接复制整个 '独立分发包' 文件夹")
    print("  - 发送这个文件夹给其他人即可使用")
    print("  - 接收者无需安装 Python 或任何依赖")
    print()

if __name__ == '__main__':
    main()
