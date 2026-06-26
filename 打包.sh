#!/bin/bash

# ========================================
#   海南岛周围遇险人员漂移预测系统
#   打包脚本 - macOS / Linux 版本
# ========================================

echo "========================================"
echo "  海南岛周围遇险人员漂移预测系统"
echo "  打包脚本 - macOS / Linux 版本"
echo "========================================"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到 Python 3，请先安装"
    echo "下载地址: https://www.python.org/downloads/"
    exit 1
fi

echo "[1/5] 检查依赖包..."
python3 -c "import fastapi, uvicorn, numpy" &> /dev/null
if [ $? -ne 0 ]; then
    echo "[提示] 正在安装必要依赖..."
    pip3 install fastapi uvicorn numpy pydantic starlette python-multipart
fi

echo ""
echo "[2/5] 检查 PyInstaller..."
python3 -c "import PyInstaller" &> /dev/null
if [ $? -ne 0 ]; then
    echo "[提示] 正在安装 PyInstaller..."
    pip3 install pyinstaller
fi

echo ""
echo "[3/5] 生成打包规范文件..."
python3 build_package.py

echo ""
echo "[4/5] 开始打包（这可能需要几分钟）..."
pyinstaller "海南岛漂移预测系统.spec" --clean

echo ""
echo "[5/5] 打包完成！"
echo ""
echo "========================================"
echo "  打包成功！"
echo "========================================"
echo ""
echo "可执行文件位置:"
echo "  dist/海南岛漂移预测系统.app (macOS)"
echo "  dist/海南岛漂移预测系统/海南岛漂移预测系统 (Linux)"
echo ""
echo "使用方法:"
echo "  1. 进入 dist/海南岛漂移预测系统 目录"
echo "  2. 双击应用或运行可执行文件"
echo "  3. 软件会自动打开浏览器访问"
echo ""
