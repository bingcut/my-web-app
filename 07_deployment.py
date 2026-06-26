#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 第七步：打包与部署
Packaging and Deployment Script

支持：
1. Docker 容器化部署
2. PyInstaller 打包为可执行文件
3. Shell 脚本快速部署
4. Kubernetes 配置
5. 环境变量配置

使用方式：
    python 07_deployment.py --mode docker    # Docker 部署
    python 07_deployment.py --mode package   # 打包为 exe
    python 07_deployment.py --mode script    # 生成部署脚本
"""

import os
import sys
import json
import shutil
import zipfile
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeploymentManager:
    """部署管理器"""
    
    def __init__(self, project_dir: str = "."):
        """
        初始化部署管理器
        
        Args:
            project_dir: 项目根目录
        """
        self.project_dir = Path(project_dir)
        self.deploy_dir = self.project_dir / "deploy"
        self.deploy_dir.mkdir(exist_ok=True)
        
        logger.info(f"项目目录: {self.project_dir}")
        logger.info(f"部署目录: {self.deploy_dir}")
    
    def create_dockerfile(self, output_dir: Optional[Path] = None) -> str:
        """
        创建 Dockerfile
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: Dockerfile 路径
        """
        if output_dir is None:
            output_dir = self.deploy_dir
        
        dockerfile_content = '''# Dockerfile for Drift Prediction AI System
# 基于 Python 3.10 + Ubuntu 22.04

FROM python:3.10-slim

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai

# 安装系统依赖
RUN apt-get update && apt-get install -y \\
    build-essential \\
    libgdal-dev \\
    libproj-dev \\
    libgeos-dev \\
    libudunits2-dev \\
    gfortran \\
    libopenblas-dev \\
    liblapack-dev \\
    curl \\
    git \\
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建输出目录
RUN mkdir -p /app/output

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8000/ || exit 1

# 启动命令
CMD ["python", "06_api_server.py", "--host", "0.0.0.0", "--port", "8000"]
'''

        dockerfile_path = output_dir / "Dockerfile"
        with open(dockerfile_path, 'w', encoding='utf-8') as f:
            f.write(dockerfile_content)
        
        logger.info(f"✅ Dockerfile 已创建: {dockerfile_path}")
        return str(dockerfile_path)
    
    def create_docker_compose(self, output_dir: Optional[Path] = None) -> str:
        """
        创建 docker-compose.yml
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: docker-compose.yml 路径
        """
        if output_dir is None:
            output_dir = self.deploy_dir
        
        compose_content = '''version: '3.8'

services:
  drift-api:
    build:
      context: ..
      dockerfile: deploy/Dockerfile
    container_name: drift-prediction-api
    ports:
      - "8000:8000"
    environment:
      - TZ=Asia/Shanghai
      - COPERNICUS_USERNAME=${COPERNICUS_USERNAME}
      - COPERNICUS_PASSWORD=${COPERNICUS_PASSWORD}
      - NOAA_API_KEY=${NOAA_API_KEY}
    volumes:
      - ../output:/app/output
      - ../data:/app/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s

  # 可选：Redis 缓存
  redis:
    image: redis:7-alpine
    container_name: drift-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
'''

        compose_path = output_dir / "docker-compose.yml"
        with open(compose_path, 'w', encoding='utf-8') as f:
            f.write(compose_content)
        
        logger.info(f"✅ docker-compose.yml 已创建: {compose_path}")
        return str(compose_path)
    
    def create_requirements(self, output_dir: Optional[Path] = None) -> str:
        """
        创建 requirements.txt
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: requirements.txt 路径
        """
        if output_dir is None:
            output_dir = self.deploy_dir
        
        requirements = {
            'core': [
                'numpy>=1.21.0',
                'pandas>=1.3.0',
                'scipy>=1.7.0',
            ],
            'ocean_data': [
                'xarray>=0.20.0',
                'netCDF4>=1.5.8',
                'siphon>=0.9',
                'erddapy>=0.8.0',
            ],
            'drift_model': [
                'opendrift>=2.0.0',
            ],
            'ai_ml': [
                'scikit-learn>=1.0.0',
                'lightgbm>=3.3.0',
                'xgboost>=1.5.0',
                'joblib>=1.1.0',
            ],
            'visualization': [
                'matplotlib>=3.5.0',
                'plotly>=5.5.0',
                'folium>=0.12.0',
                'geopandas>=0.10.0',
            ],
            'web_service': [
                'fastapi>=0.100.0',
                'uvicorn[standard]>=0.23.0',
                'pydantic>=2.0.0',
                'python-multipart>=0.0.6',
            ],
            'utils': [
                'requests>=2.28.0',
                'python-dotenv>=0.19.0',
                'loguru>=0.6.0',
            ]
        }
        
        all_reqs = []
        for category, pkgs in requirements.items():
            all_reqs.append(f"\n# {category.upper()}")
            all_reqs.extend(pkgs)
        
        req_path = output_dir / "requirements.txt"
        with open(req_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(all_reqs))
        
        logger.info(f"✅ requirements.txt 已创建: {req_path}")
        return str(req_path)
    
    def create_pyinstaller_spec(self, output_dir: Optional[Path] = None) -> str:
        """
        创建 PyInstaller 打包配置
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: spec 文件路径
        """
        if output_dir is None:
            output_dir = self.deploy_dir
        
        spec_content = '''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['06_api_server.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('../haiyang/*.py', 'haiyang'),
    ],
    hiddenimports=[
        'opendrift',
        'xarray',
        'netCDF4',
        'lightgbm',
        'xgboost',
        'sklearn',
        'fastapi',
        'uvicorn',
        'folium',
        'geopandas',
        'plotly',
    ],
    hookspath=[],
    hooksconfig={},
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
    name='DriftPrediction',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='DriftPrediction',
)
'''

        spec_path = output_dir / "drift_prediction.spec"
        with open(spec_path, 'w', encoding='utf-8') as f:
            f.write(spec_content)
        
        logger.info(f"✅ PyInstaller spec 已创建: {spec_path}")
        return str(spec_path)
    
    def create_deployment_script(self, output_dir: Optional[Path] = None) -> str:
        """
        创建部署脚本
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: 脚本路径
        """
        if output_dir is None:
            output_dir = self.deploy_dir
        
        script_content = '''#!/bin/bash
# 遇险人员漂移预测系统 - 快速部署脚本

set -e

echo "=========================================="
echo "  遇险人员漂移预测系统 - 部署脚本"
echo "=========================================="

# 颜色定义
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
NC='\\033[0m' # No Color

# 检查 Python 版本
check_python() {
    echo -e "\\n${YELLOW}检查 Python 版本...${NC}"
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
        echo -e "${GREEN}✓ Python $PYTHON_VERSION 已安装${NC}"
    else
        echo -e "${RED}✗ Python 3 未安装${NC}"
        exit 1
    fi
}

# 创建虚拟环境
create_venv() {
    echo -e "\\n${YELLOW}创建虚拟环境...${NC}"
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        echo -e "${GREEN}✓ 虚拟环境已创建${NC}"
    else
        echo -e "${GREEN}✓ 虚拟环境已存在${NC}"
    fi
    source venv/bin/activate
}

# 安装依赖
install_deps() {
    echo -e "\\n${YELLOW}安装依赖...${NC}"
    pip install --upgrade pip
    pip install -r requirements.txt
    echo -e "${GREEN}✓ 依赖安装完成${NC}"
}

# 创建输出目录
create_dirs() {
    echo -e "\\n${YELLOW}创建目录...${NC}"
    mkdir -p output
    mkdir -p data
    mkdir -p models
    echo -e "${GREEN}✓ 目录创建完成${NC}"
}

# 配置环境变量
setup_env() {
    echo -e "\\n${YELLOW}配置环境变量...${NC}"
    if [ ! -f ".env" ]; then
        cat > .env << EOF
# 环境变量配置
TZ=Asia/Shanghai

# Copernicus Marine Service (可选)
# COPERNICUS_USERNAME=your_username
# COPERNICUS_PASSWORD=your_password

# NOAA API (可选)
# NOAA_API_KEY=your_api_key
EOF
        echo -e "${GREEN}✓ .env 文件已创建，请编辑配置${NC}"
    else
        echo -e "${GREEN}✓ .env 文件已存在${NC}"
    fi
}

# 运行测试
run_tests() {
    echo -e "\\n${YELLOW}运行测试...${NC}"
    python3 -c "
import sys
sys.path.insert(0, '.')
from haiyang.ocean_data import OceanDataFetcher
from haiyang.drift_model import PersonDriftModel
from haiyang.ai_correction import DriftCorrectionModel
from haiyang.visualization import DriftVisualizer
print('✓ 所有模块导入成功')
"
    echo -e "${GREEN}✓ 测试通过${NC}"
}

# 启动服务
start_service() {
    echo -e "\\n${YELLOW}启动服务...${NC}"
    export PYTHONPATH="${PWD}"
    uvicorn haiyang.api_server:app --host 0.0.0.0 --port 8000 --reload
}

# Docker 部署
deploy_docker() {
    echo -e "\\n${YELLOW}Docker 部署...${NC}"
    docker build -t drift-prediction -f deploy/Dockerfile .
    docker run -d -p 8000:8000 --name drift-prediction drift-prediction
    echo -e "${GREEN}✓ Docker 容器已启动${NC}"
    echo -e "访问地址: http://localhost:8000"
}

# 显示帮助
show_help() {
    echo """
用法: $0 [选项]

选项:
    install     安装依赖
    start       启动服务
    docker      Docker 部署
    test        运行测试
    help        显示帮助

示例:
    $0 install    # 安装依赖
    $0 start      # 启动服务
    $0 docker     # Docker 部署
"""
}

# 主程序
main() {
    check_python
    
    case "${1:-install}" in
        install)
            create_venv
            install_deps
            create_dirs
            setup_env
            run_tests
            echo -e "\\n${GREEN}=========================================="
            echo "  安装完成！"
            echo "  运行 '$0 start' 启动服务"
            echo "==========================================${NC}"
            ;;
        start)
            source venv/bin/activate
            export PYTHONPATH="${PWD}"
            start_service
            ;;
        docker)
            deploy_docker
            ;;
        test)
            run_tests
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            echo -e "${RED}未知选项: $1${NC}"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
'''

        script_path = output_dir / "deploy.sh"
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
        
        # 添加执行权限
        os.chmod(script_path, 0o755)
        
        logger.info(f"✅ 部署脚本已创建: {script_path}")
        return str(script_path)
    
    def create_kubernetes_config(self, output_dir: Optional[Path] = None) -> List[str]:
        """
        创建 Kubernetes 配置文件
        
        Args:
            output_dir: 输出目录
        
        Returns:
            List[str]: 创建的文件列表
        """
        if output_dir is None:
            output_dir = self.deploy_dir / "k8s"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        files = []
        
        # Deployment
        deployment_content = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: drift-prediction
  labels:
    app: drift-prediction
spec:
  replicas: 2
  selector:
    matchLabels:
      app: drift-prediction
  template:
    metadata:
      labels:
        app: drift-prediction
    spec:
      containers:
      - name: drift-api
        image: drift-prediction:latest
        ports:
        - containerPort: 8000
        env:
        - name: TZ
          value: "Asia/Shanghai"
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
        volumeMounts:
        - name: output
          mountPath: /app/output
      volumes:
      - name: output
        persistentVolumeClaim:
          claimName: drift-prediction-data
---
apiVersion: v1
kind: Service
metadata:
  name: drift-prediction-svc
spec:
  selector:
    app: drift-prediction
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: drift-prediction-data
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
'''
        
        deployment_path = output_dir / "deployment.yaml"
        with open(deployment_path, 'w', encoding='utf-8') as f:
            f.write(deployment_content)
        files.append(str(deployment_path))
        
        logger.info(f"✅ Kubernetes 配置已创建: {deployment_path}")
        
        # Ingress
        ingress_content = '''apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: drift-prediction-ingress
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  rules:
  - host: drift.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: drift-prediction-svc
            port:
              number: 80
'''
        
        ingress_path = output_dir / "ingress.yaml"
        with open(ingress_path, 'w', encoding='utf-8') as f:
            f.write(ingress_content)
        files.append(str(ingress_path))
        
        logger.info(f"✅ Ingress 配置已创建: {ingress_path}")
        
        return files
    
    def create_init_script(self) -> str:
        """创建项目初始化脚本"""
        init_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测系统 - 项目初始化脚本

使用方法:
    python init_project.py
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🚢 遇险人员漂移预测 AI 系统 - 初始化                     ║
    ║     Drift Prediction AI System - Initialization             ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 检查 Python 版本
    if sys.version_info < (3, 8):
        print("❌ 需要 Python 3.8 或更高版本")
        sys.exit(1)
    
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} 版本检查通过")
    
    # 创建目录
    dirs = ['output', 'data', 'models', 'logs']
    for d in dirs:
        Path(d).mkdir(exist_ok=True)
        print(f"✓ 目录 {d}/ 已创建")
    
    # 安装依赖
    print("\\n📦 安装依赖...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-U", "pip"],
            check=True
        )
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True
        )
        print("✓ 依赖安装完成")
    except subprocess.CalledProcessError as e:
        print(f"⚠️ 依赖安装失败: {e}")
        print("请手动运行: pip install -r requirements.txt")
    
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     ✅ 初始化完成！                                          ║
    ║                                                              ║
    ║     启动服务:                                                 ║
    ║       Windows: python haiyang\\\\06_api_server.py              ║
    ║       Linux/Mac: python haiyang/06_api_server.py             ║
    ║                                                              ║
    ║     访问 API 文档:                                            ║
    ║       http://localhost:8000/docs                             ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)

if __name__ == "__main__":
    main()
'''
        
        init_path = self.project_dir / "init_project.py"
        with open(init_path, 'w', encoding='utf-8') as f:
            f.write(init_content)
        
        logger.info(f"✅ 初始化脚本已创建: {init_path}")
        return str(init_path)
    
    def build_package(self) -> str:
        """
        构建完整部署包
        
        Returns:
            str: 部署包路径
        """
        logger.info("开始构建部署包...")
        
        # 创建部署目录结构
        package_dir = self.deploy_dir / f"drift_prediction_{datetime.now().strftime('%Y%m%d')}"
        package_dir.mkdir(exist_ok=True)
        
        # 复制 Dockerfile 和配置
        self.create_dockerfile(package_dir)
        self.create_docker_compose(package_dir)
        self.create_requirements(package_dir)
        self.create_pyinstaller_spec(package_dir)
        self.create_deployment_script(package_dir)
        self.create_kubernetes_config(package_dir)
        
        # 复制源代码
        src_dir = package_dir / "haiyang"
        src_dir.mkdir(exist_ok=True)
        
        haiyang_src = self.project_dir / "haiyang"
        if haiyang_src.exists():
            for py_file in haiyang_src.glob("*.py"):
                shutil.copy2(py_file, src_dir)
        
        # 复制初始化脚本
        shutil.copy2(self.create_init_script(), package_dir)
        
        # 创建 zip 包
        zip_path = self.deploy_dir / f"drift_prediction_{datetime.now().strftime('%Y%m%d')}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(package_dir):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(self.deploy_dir)
                    zipf.write(file_path, arcname)
        
        logger.info(f"✅ 部署包已创建: {zip_path}")
        
        return str(zip_path)


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='遇险人员漂移预测系统 - 打包与部署')
    parser.add_argument('--mode', choices=['docker', 'k8s', 'package', 'script', 'all'],
                       default='all', help='部署模式')
    parser.add_argument('--output', default='./deploy', help='输出目录')
    
    args = parser.parse_args()
    
    manager = DeploymentManager()
    
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     📦 遇险人员漂移预测系统 - 打包与部署                      ║
    ║     Drift Prediction System - Packaging & Deployment          ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    if args.mode in ['docker', 'all']:
        print("\\n[1] 创建 Docker 配置...")
        manager.create_dockerfile()
        manager.create_docker_compose()
        print("✓ Docker 配置完成")
    
    if args.mode in ['k8s', 'all']:
        print("\\n[2] 创建 Kubernetes 配置...")
        manager.create_kubernetes_config()
        print("✓ Kubernetes 配置完成")
    
    if args.mode in ['script', 'all']:
        print("\\n[3] 创建部署脚本...")
        manager.create_deployment_script()
        manager.create_init_script()
        print("✓ 部署脚本完成")
    
    if args.mode in ['package', 'all']:
        print("\\n[4] 创建 requirements.txt...")
        manager.create_requirements()
        print("✓ requirements.txt 完成")
        
        print("\\n[5] 构建部署包...")
        package_path = manager.build_package()
        print(f"✓ 部署包: {package_path}")
    
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     ✅ 打包完成！                                             ║
    ║                                                              ║
    ║     部署方式:                                                  ║
    ║                                                              ║
    ║     1. Docker 部署:                                           ║
    ║        cd deploy && docker-compose up -d                      ║
    ║                                                              ║
    ║     2. Kubernetes 部署:                                      ║
    ║        kubectl apply -f deploy/k8s/deployment.yaml            ║
    ║                                                              ║
    ║     3. 直接运行:                                              ║
    ║        pip install -r deploy/requirements.txt                 ║
    ║        python haiyang/06_api_server.py                        ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)


if __name__ == "__main__":
    main()
