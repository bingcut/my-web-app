"""
创建独立分发包
将所有必要的文件和打包好的exe复制到独立文件夹
"""

import os
import shutil
from pathlib import Path

# 获取当前目录
current_dir = Path(__file__).parent
dist_dir = current_dir / "dist"
package_dir = current_dir / "独立分发包"

# 创建独立分发包目录
if package_dir.exists():
    shutil.rmtree(package_dir)
package_dir.mkdir()

# 复制exe文件
exe_source = dist_dir / "海南岛漂移预测系统.exe"
exe_dest = package_dir / "海南岛漂移预测系统.exe"
if exe_source.exists():
    shutil.copy(exe_source, exe_dest)
    print(f"✓ 已复制: {exe_source.name}")
else:
    print(f"✗ 未找到: {exe_source}")

# 复制必要文件
files_to_copy = [
    "index.html",
    "06_api_server.py",
]

for file_name in files_to_copy:
    source = current_dir / file_name
    dest = package_dir / file_name
    if source.exists():
        shutil.copy(source, dest)
        print(f"✓ 已复制: {source.name}")
    else:
        print(f"✗ 未找到: {source}")

# 复制其他必要文件
other_files = [
    "manifest.json",
    "service-worker.js",
]

for file_name in other_files:
    source = current_dir / file_name
    dest = package_dir / file_name
    if source.exists():
        shutil.copy(source, dest)
        print(f"✓ 已复制: {source.name}")

print()
print("=" * 60)
print("  独立分发包已创建！")
print("=" * 60)
print()
print(f"位置: {package_dir}")
print()
print("使用方法:")
print("1. 进入 '独立分发包' 文件夹")
print("2. 双击运行 '海南岛漂移预测系统.exe'")
print()
print("注意:")
print("- 首次运行需要网络下载地图瓦片")
print("- 如果杀毒软件拦截，请选择允许运行")
print()
