#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 依赖安装脚本
Environment Setup Script for Drift Prediction AI System

依赖库:
- opendrift: 开源海洋漂移物理仿真核心引擎
- numpy/pandas: 数据处理与数值计算
- xarray/netCDF4: 海洋气象数据处理
- scikit-learn/tensorflow/lgbm: AI模型
- folium/matplotlib/plotly: 可视化
- fastapi/uvicorn: 后端API
- requests: API调用
- geopandas: 地理空间数据
"""

import subprocess
import sys
import os

def run_command(cmd, description=""):
    """执行命令并显示进度"""
    print(f"\n{'='*60}")
    print(f"📦 {description}")
    print(f"{'='*60}")
    print(f"Command: {' '.join(cmd[:3])}...")
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ {description} 安装成功!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} 安装失败!")
        print(f"Error: {e.stderr}")
        return False

def install_package(package, pip_name=None):
    """安装单个包"""
    if pip_name is None:
        pip_name = package
    return run_command(
        [sys.executable, "-m", "pip", "install", pip_name, "-i", 
         "https://pypi.tuna.tsinghua.edu.cn/simple", "--quiet"],
        f"{package}"
    )

def main():
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🌊 遇险人员漂移预测 AI 软件 - 环境搭建                    ║
    ║     🌊 Distressed Person Drift Prediction AI System          ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 检查Python版本
    print(f"Python版本: {sys.version}")
    if sys.version_info < (3, 8):
        print("❌ Python版本需要 >= 3.8")
        return False
    
    # 基础依赖
    base_packages = [
        ("numpy", "numpy>=1.21.0"),
        ("pandas", "pandas>=1.3.0"),
        ("scipy", "scipy>=1.7.0"),
    ]
    
    # 核心仿真引擎
    core_packages = [
        ("opendrift", "opendrift"),
        ("netCDF4", "netCDF4>=1.6.0"),
        ("xarray", "xarray>=0.20.0"),
    ]
    
    # AI/ML依赖
    ml_packages = [
        ("scikit-learn", "scikit-learn>=1.0.0"),
        ("tensorflow", "tensorflow>=2.8.0"),
        ("lightgbm", "lightgbm>=3.3.0"),
        ("xgboost", "xgboost>=1.6.0"),
    ]
    
    # 可视化依赖
    viz_packages = [
        ("matplotlib", "matplotlib>=3.5.0"),
        ("plotly", "plotly>=5.10.0"),
        ("folium", "folium>=0.12.0"),
        ("geopandas", "geopandas>=0.10.0"),
        ("cartopy", "cartopy>=0.20.0"),
    ]
    
    # Web服务依赖
    web_packages = [
        ("fastapi", "fastapi>=0.80.0"),
        ("uvicorn", "uvicorn>=0.18.0"),
        ("requests", "requests>=2.28.0"),
        ("pydantic", "pydantic>=1.10.0"),
    ]
    
    # 数据处理
    data_packages = [
        ("Pillow", "Pillow>=9.0.0"),
        ("h5py", "h5py>=3.7.0"),
        ("pyyaml", "PyYAML>=6.0"),
    ]
    
    # 全部包列表
    all_packages = (
        base_packages + core_packages + ml_packages + 
        viz_packages + web_packages + data_packages
    )
    
    print("\n📋 将要安装的包:")
    for name, _ in all_packages:
        print(f"   • {name}")
    
    print(f"\n总共 {len(all_packages)} 个包")
    
    # 升级pip
    print("\n🔄 升级pip...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
    
    # 逐个安装
    failed = []
    for name, pip_name in all_packages:
        success = install_package(name, pip_name)
        if not success:
            failed.append(name)
    
    # 总结
    print("\n" + "="*60)
    print("📊 安装总结")
    print("="*60)
    print(f"✅ 成功: {len(all_packages) - len(failed)} 个")
    print(f"❌ 失败: {len(failed)} 个")
    
    if failed:
        print("\n失败列表:")
        for name in failed:
            print(f"   • {name}")
        print("\n💡 提示: 某些包可能需要手动安装")
    
    # 验证关键包
    print("\n🔍 验证关键包...")
    key_packages = ["opendrift", "numpy", "pandas", "xarray", "fastapi"]
    for pkg in key_packages:
        try:
            __import__(pkg.replace("-", "_"))
            print(f"   ✅ {pkg}")
        except ImportError:
            print(f"   ❌ {pkg}")
    
    print("\n" + "="*60)
    print("🎉 环境搭建完成!")
    print("="*60)
    print("\n下一步:")
    print("   python 02_ocean_data.py          # 获取海洋数据")
    print("   python 03_drift_model.py          # 运行漂移模型")
    print("   python 04_ai_correction.py        # AI误差校正")
    print("   python 05_visualization.py        # 可视化")
    print("   python 06_api_server.py           # 启动API服务")
    
    return len(failed) == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
