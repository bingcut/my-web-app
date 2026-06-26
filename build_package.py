"""
海南岛周围遇险人员漂移预测系统 - 打包配置
使用 PyInstaller 将应用打包为独立可执行文件
"""

import sys
import os
from pathlib import Path

# 获取当前目录
CURRENT_DIR = Path(__file__).parent

def get_packaging_spec():
    """生成 PyInstaller 打包规范"""
    
    # 收集所有依赖文件
    hidden_imports = [
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'starlette',
        'pydantic',
        'numpy',
        'random',
        'math',
        'datetime',
        'asyncio',
        'json',
        'argparse',
        'logging',
        'warnings',
    ]
    
    # 构建 hidden imports 参数
    hidden_imports_str = ','.join([f"'{imp}'" for imp in hidden_imports])
    
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

block_cipher = None

# 获取路径
base_path = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(SPEC_DIR)
app_path = Path(SPEC_DIR)

a = Analysis(
    ['app_launcher.py'],
    pathex=[str(app_path)],
    binaries=[],
    datas=[
        # 包含 index.html
        (str(app_path / 'index.html'), '.'),
    ],
    hiddenimports=[
        {hidden_imports_str}
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='海南岛漂移预测系统',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='海南岛漂移预测系统',
)
'''
    
    return spec_content


if __name__ == '__main__':
    spec = get_packaging_spec()
    spec_file = CURRENT_DIR / '海南岛漂移预测系统.spec'
    
    with open(spec_file, 'w', encoding='utf-8') as f:
        f.write(spec)
    
    print(f"✓ 打包规范文件已创建: {spec_file}")
    print("\n打包步骤:")
    print("1. 安装 PyInstaller: pip install pyinstaller")
    print(f"2. 运行打包: pyinstaller {spec_file.name}")
    print("3. 打包完成后，可执行文件在 dist/ 目录下")
