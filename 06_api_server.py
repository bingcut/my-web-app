#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - FastAPI 后端服务 (南海版)
FastAPI Backend Service for Sanya Bay Drift Prediction

API 端点：
1. GET / - 南海实时海图首页
2. GET /api/v1/health - 健康检查
3. POST /api/v1/predict - 漂移预测
4. POST /api/v1/environmental-data - 获取海洋环境数据
5. GET /api/v1/history - 历史预测记录
"""

import os
import sys
import json
import logging
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from contextlib import asynccontextmanager

def load_env_file():
    """手动加载.env文件，不依赖python-dotenv库"""
    env_path = Path(__file__).parent / '.env'
    if not env_path.exists():
        return
    
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = value
    except Exception as e:
        print(f"Warning: Failed to load .env file: {e}")

load_env_file()

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass

from fastapi import FastAPI, HTTPException, BackgroundTasks
try:
    from fastapi.middleware.cors import CORSMiddleware
except ImportError:
    try:
        from starlette.middleware.cors import CORSMiddleware
    except ImportError:
        CORSMiddleware = None
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn
import numpy as np
import requests

import warnings
warnings.filterwarnings('ignore')

# ==================== 加载陆地掩膜数据 ====================
LAND_MASK = None
LAND_MASK_LONS = None
LAND_MASK_LATS = None

def load_land_mask():
    """加载预计算的陆地掩膜数据"""
    global LAND_MASK, LAND_MASK_LONS, LAND_MASK_LATS
    
    mask_path = PROJECT_DIR / 'land_mask.json'
    if mask_path.exists():
        try:
            import json
            with open(mask_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            LAND_MASK = np.array(data['mask'], dtype=bool)
            LAND_MASK_LONS = np.array(data['lons'])
            LAND_MASK_LATS = np.array(data['lats'])
            
            logger.info(f"✅ 陆地掩膜加载成功: {LAND_MASK.shape[0]} x {LAND_MASK.shape[1]} 网格")
            logger.info(f"   陆地占比: {np.sum(LAND_MASK)/LAND_MASK.size*100:.1f}%")
            return True
        except Exception as e:
            logger.warning(f"加载陆地掩膜失败: {e}，将使用备用方案")
    
    return False

def is_land_masked(lon, lat):
    """使用掩膜快速判断是否在陆地上"""
    if LAND_MASK is None:
        return is_on_land(lon, lat)
    
    # 检查是否在范围内
    if lon < LAND_MASK_LONS[0] or lon > LAND_MASK_LONS[-1]:
        return True
    if lat < LAND_MASK_LATS[0] or lat > LAND_MASK_LATS[-1]:
        return True
    
    # 计算索引
    resolution = LAND_MASK_LONS[1] - LAND_MASK_LONS[0]
    i = int((lon - LAND_MASK_LONS[0]) / resolution)
    j = int((lat - LAND_MASK_LATS[0]) / resolution)
    
    # 边界检查
    if i < 0 or i >= len(LAND_MASK_LONS) or j < 0 or j >= len(LAND_MASK_LATS):
        return True
    
    return bool(LAND_MASK[j, i])

def constrain_to_sea_masked(lon, lat, max_iter=200, step=0.02):
    """使用掩膜将位置约束到海上"""
    if LAND_MASK is None:
        return constrain_to_sea(lon, lat)
    
    if not is_land_masked(lon, lat):
        return lon, lat
    
    # 8个方向的螺旋搜索
    directions = [
        (1, 0), (1, 1), (0, 1), (-1, 1),
        (-1, 0), (-1, -1), (0, -1), (1, -1)
    ]
    
    for radius in range(1, max_iter):
        for dx, dy in directions:
            new_lon = lon + dx * step * radius
            new_lat = lat + dy * step * radius
            
            if not is_land_masked(new_lon, new_lat):
                # 再向外移动一点，确保在海里
                new_lon += dx * step * 0.5
                new_lat += dy * step * 0.5
                
                # 确保在范围内
                new_lon = max(LAND_MASK_LONS[0] + 0.1, min(LAND_MASK_LONS[-1] - 0.1, new_lon))
                new_lat = max(LAND_MASK_LATS[0] + 0.1, min(LAND_MASK_LATS[-1] - 0.1, new_lat))
                
                return new_lon, new_lat
    
    # 返回海南岛东部海域默认点
    return 110.5, 18.5

# ==================== 海南岛周围30海里范围 ====================
# 海南岛中心: 约 19°N, 110°E
# 30海里 ≈ 55.56公里
# 1度纬度 ≈ 111公里, 所以30海里 ≈ 0.5度纬度
# 1度经度 ≈ 111 * cos(19°) ≈ 104公里, 所以30海里 ≈ 0.53度经度
HAINAN_BOUNDS = {
    'lon_min': 108.3,    # 西边界
    'lon_max': 111.7,    # 东边界
    'lat_min': 17.5,     # 南边界
    'lat_max': 20.5,     # 北边界
    'center_lon': 110.0,
    'center_lat': 19.0
}

# 海南岛详细陆地边界定义（高精度）
# 使用更精确的多边形定义海南岛陆地
HAINAN_ISLAND_POLYGON = [
    # 海南岛轮廓（简化但更精确）
    (108.35, 19.15), (108.50, 19.30), (108.70, 19.40), (108.90, 19.45),
    (109.10, 19.48), (109.35, 19.45), (109.60, 19.38), (109.85, 19.30),
    (110.10, 19.18), (110.30, 19.05), (110.50, 18.90), (110.65, 18.75),
    (110.75, 18.55), (110.80, 18.35), (110.75, 18.15), (110.65, 17.95),
    (110.50, 17.80), (110.30, 17.70), (110.05, 17.65), (109.80, 17.68),
    (109.55, 17.75), (109.30, 17.85), (109.05, 17.98), (108.85, 18.15),
    (108.65, 18.35), (108.50, 18.58), (108.40, 18.85), (108.35, 19.15)
]

# 海南岛周边小岛
SURROUNDING_ISLANDS = [
    # 西沙群岛（海南岛东南）
    [(112.20, 16.80), (112.25, 16.85), (112.30, 16.82), (112.25, 16.77), (112.20, 16.80)],
    # 七洲列岛（海南岛东北）
    [(111.25, 19.15), (111.30, 19.18), (111.32, 19.14), (111.27, 19.11), (111.25, 19.15)],
    # 涠洲岛（海南岛西北，广西附近）
    [(109.05, 21.05), (109.10, 21.08), (109.12, 21.04), (109.07, 21.01), (109.05, 21.05)]
]

def point_in_polygon(lon, lat, polygon):
    """判断点是否在多边形内（射线法）"""
    n = len(polygon)
    inside = False
    
    for i in range(n):
        j = (i + 1) % n
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        
        if ((yi > lat) != (yj > lat)):
            x_intersect = (lat - yi) * (xj - xi) / (yj - yi) + xi
            if lon < x_intersect:
                inside = not inside
    
    return inside

def is_on_hainan_island(lon, lat):
    """检查位置是否在海南岛陆地上（强制条件）"""
    # 首先检查是否在海南岛多边形内
    if point_in_polygon(lon, lat, HAINAN_ISLAND_POLYGON):
        return True
    
    # 检查是否在周边小岛上
    for island in SURROUNDING_ISLANDS:
        if point_in_polygon(lon, lat, island):
            return True
    
    return False

def is_on_land(lon, lat):
    """检查位置是否在陆地上（基于海南岛周围区域）"""
    # 检查是否在海南岛周围30海里范围内
    if lon < HAINAN_BOUNDS['lon_min'] or lon > HAINAN_BOUNDS['lon_max']:
        return True
    if lat < HAINAN_BOUNDS['lat_min'] or lat > HAINAN_BOUNDS['lat_max']:
        return True
    
    # 强制检查：是否在海南岛陆地上
    if is_on_hainan_island(lon, lat):
        return True
    
    return False

def constrain_to_sea(lon, lat):
    """将位置约束到海上（海南岛周围30海里范围）"""
    if not is_on_land(lon, lat):
        return lon, lat
    
    # 如果在陆地上，强制将其推回海中
    # 找到最近的海域点
    new_lon, new_lat = lon, lat
    
    # 首先检查是否在海南岛本岛上
    if is_on_hainan_island(lon, lat):
        # 计算到海南岛边界的最近点并向外海移动
        min_dist = float('inf')
        best_dir_lon = 0
        best_dir_lat = 0
        
        # 找到离给定点最近的海岸线点
        for i in range(len(HAINAN_ISLAND_POLYGON) - 1):
            lon1, lat1 = HAINAN_ISLAND_POLYGON[i]
            lon2, lat2 = HAINAN_ISLAND_POLYGON[i + 1]
            
            # 计算点到线段的最近点
            dx = lon2 - lon1
            dy = lat2 - lat1
            if dx == 0 and dy == 0:
                continue
            
            t = ((lon - lon1) * dx + (lat - lat1) * dy) / (dx * dx + dy * dy)
            t = max(0, min(1, t))
            
            near_lon = lon1 + t * dx
            near_lat = lat1 + t * dy
            
            dist = np.sqrt((lon - near_lon)**2 + (lat - near_lat)**2)
            if dist < min_dist:
                min_dist = dist
                best_dir_lon = lon - near_lon
                best_dir_lat = lat - near_lat
        
        # 向外海方向移动0.05度（约5公里）
        if best_dir_lon != 0 or best_dir_lat != 0:
            norm = np.sqrt(best_dir_lon**2 + best_dir_lat**2)
            new_lon = lon + (best_dir_lon / norm) * 0.05
            new_lat = lat + (best_dir_lat / norm) * 0.05
    
    # 确保在海南岛周围范围内
    new_lon = max(HAINAN_BOUNDS['lon_min'], min(HAINAN_BOUNDS['lon_max'], new_lon))
    new_lat = max(HAINAN_BOUNDS['lat_min'], min(HAINAN_BOUNDS['lat_max'], new_lat))
    
    # 再次检查，如果还在陆地上，使用默认海域位置
    if is_on_hainan_island(new_lon, new_lat):
        # 移到海南岛附近的海域点（三亚湾附近）
        new_lon = 109.476
        new_lat = 18.232
    
    return new_lon, new_lat

PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / 'output'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(str(OUTPUT_DIR / 'server.log'), encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class DriftRequest(BaseModel):
    """漂移预测请求"""
    initial_lon: float = Field(..., ge=-180, le=180, description="初始经度")
    initial_lat: float = Field(..., ge=-90, le=90, description="初始纬度")
    duration_hours: int = Field(default=24, ge=1, le=168, description="预测时长(小时)")
    has_lifejacket: bool = Field(default=True, description="是否有救生衣")
    is_vertical: bool = Field(default=False, description="是否垂直漂浮")


class EnvironmentalDataRequest(BaseModel):
    """环境数据请求"""
    lon_min: float
    lat_min: float
    lon_max: float
    lat_max: float
    start_time: datetime
    end_time: datetime


class Position(BaseModel):
    """位置信息"""
    lon: float
    lat: float
    time: datetime


class TrajectoryPoint(BaseModel):
    """轨迹点"""
    time: datetime
    lon_mean: float
    lat_mean: float
    lon_std: float
    lat_std: float


class SearchArea(BaseModel):
    """搜索区域"""
    center_lon: float
    center_lat: float
    bounds: Dict[str, float]
    radius_km: float
    area_km2: float
    confidence: float
    n_sigma: int


class DriftResponse(BaseModel):
    """漂移预测响应"""
    request_id: str
    success: bool
    timestamp: datetime
    initial_position: Position
    predicted_position: Position
    drift_distance_km: float
    avg_speed_knots: float
    uncertainty_lon_deg: float
    uncertainty_lat_deg: float
    search_area: SearchArea
    trajectory: List[TrajectoryPoint]
    message: Optional[str] = None


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: datetime
    version: str
    location: str


class AIRequest(BaseModel):
    """AI问答请求"""
    question: str = Field(..., description="用户问题")
    conversation_id: Optional[str] = None
    max_tokens: int = Field(default=2048, description="最大回复token数")


class AIResponse(BaseModel):
    """AI问答响应"""
    success: bool
    answer: str
    conversation_id: str
    timestamp: datetime
    model: str


# ==================== DeepSeek AI 配置 ====================
# 从环境变量读取API Key（通过.env文件或系统环境变量）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

if not DEEPSEEK_API_KEY:
    logger.warning("⚠️ 未配置DEEPSEEK_API_KEY环境变量，请在.env文件中设置")

# ==================== 安全工具函数 ====================

import re
import html

def sanitize_input(text: str, max_length: int = 2000) -> str:
    """清理用户输入，防止XSS和注入攻击"""
    if not text or not isinstance(text, str):
        return ""
    
    text = text.strip()
    
    if len(text) > max_length:
        text = text[:max_length]
        logger.warning(f"输入文本过长，已截断到{max_length}字符")
    
    text = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<iframe[^>]*>[\s\S]*?</iframe>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    
    return text

def sanitize_output(text: str, max_length: int = 8000) -> str:
    """清理AI输出内容，去除Markdown格式和特殊符号"""
    if not text or not isinstance(text, str):
        return ""
    
    text = text.strip()
    
    if len(text) > max_length:
        text = text[:max_length]
    
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\)\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'`{1,3}[^`]*`{1,3}', '', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)
    text = re.sub(r'_([^_]+)_', r'\1', text)
    text = re.sub(r'~~([^~]+)~~', r'\1', text)
    text = re.sub(r'\|\s*[\w\s]+\s*\|', '', text)
    text = re.sub(r'[-=]{3,}', '', text)
    text = re.sub(r'^\s*>\s+', '', text, flags=re.MULTILINE)
    
    text = text.replace('#', '')
    text = text.replace('*', '')
    text = text.replace('`', '')
    
    text = re.sub(r'\s{2,}', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    text = html.escape(text)
    
    return text.strip()

def validate_coordinates(lon: float, lat: float) -> bool:
    """验证经纬度坐标是否有效"""
    try:
        lon = float(lon)
        lat = float(lat)
        return -180 <= lon <= 180 and -90 <= lat <= 90
    except (ValueError, TypeError):
        return False

def validate_hainan_bounds(lon: float, lat: float) -> bool:
    """验证坐标是否在海南岛周围30海里范围内"""
    return (HAINAN_BOUNDS['lon_min'] <= lon <= HAINAN_BOUNDS['lon_max'] and
            HAINAN_BOUNDS['lat_min'] <= lat <= HAINAN_BOUNDS['lat_max'])

# ==================== 全局变量 ====================

prediction_history: List[Dict] = []

# AI对话历史
ai_conversation_history: List[Dict] = []


# ==================== FastAPI 应用 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("🚀 启动海南岛周围遇险人员漂移预测服务...")
    logger.info("📍 位置: 海南岛周围30海里 (108.3°E-111.7°E, 17.5°N-20.5°N)")
    
    # 加载陆地掩膜
    load_land_mask()
    
    logger.info("✅ 服务启动完成")
    
    yield
    
    logger.info("👋 关闭服务...")


# 创建 FastAPI 应用
app = FastAPI(
    title="海南岛周围遇险人员漂移预测系统",
    description="基于物理模型和AI的海上遇险人员漂移预测服务 - 海南岛周围30海里实时海图版",
    version="2.1.0",
    lifespan=lifespan
)

# CORS 配置
if CORSMiddleware is not None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


# ==================== 页面路由 ====================

@app.get("/", response_class=HTMLResponse)
async def home_page():
    """南海实时海图首页"""
    html_path = PROJECT_DIR / "index.html"
    if html_path.exists():
        return FileResponse(str(html_path))
    return HTMLResponse(content="<h1>index.html not found</h1>", status_code=404)


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(),
        version="2.0.0",
        location="Sanya Bay, China"
    )


# ==================== 预测接口 ====================

@app.post("/api/v1/predict", response_model=DriftResponse)
async def predict_drift(request: DriftRequest, background_tasks: BackgroundTasks):
    """
    执行漂移预测 - 海南岛周围版本（优化版）
    
    算法优化：
    1. 时间步进计算（每小时一步）
    2. 物理模型：海流 + 风漂流 + 潮汐余流
    3. 海岸线掩膜约束（每步检查）
    4. 扩散模型（随时间增加不确定性）
    """
    try:
        request_id = f"DRIFT_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        logger.info(f"处理预测请求: {request_id}")
        logger.info(f"  初始位置: {request.initial_lon}°E, {request.initial_lat}°N")
        logger.info(f"  预测时长: {request.duration_hours} 小时")
        
        # 获取当前时间作为预测开始时间
        seed_time = datetime.now()
        
        # ============== 第一步：验证初始位置 ==============
        current_lon = request.initial_lon
        current_lat = request.initial_lat
        
        # 检查初始位置是否在陆地上，如果是则推到最近的海域
        if is_land_masked(current_lon, current_lat):
            logger.info(f"  初始位置在陆地上，调整到最近海域...")
            current_lon, current_lat = constrain_to_sea_masked(current_lon, current_lat)
            logger.info(f"  调整后位置: {current_lon:.4f}°E, {current_lat:.4f}°N")
        
        # ============== 第二步：环境参数计算 ==============
        # 基础环境参数（基于海南岛周围海域）
        now = seed_time
        hour = now.hour + now.minute / 60
        month = now.month
        
        # 潮汐相位（半日潮周期约12.42小时）
        tidal_phase = (hour % 12.42) / 12.42 * 2 * np.pi
        
        # 季风方向
        if month >= 5 and month <= 10:
            # 夏季西南季风
            wind_base_dir = 225  # 西南风
            current_base_dir = 45  # 东北流
        else:
            # 冬季东北季风
            wind_base_dir = 45  # 东北风
            current_base_dir = 225  # 西南流
        
        # 基础风速和流速
        base_wind_speed = 6.0 + 2.0 * np.sin((hour - 6) / 24 * 2 * np.pi)
        base_current_speed = 0.4 + 0.2 * np.abs(np.sin(tidal_phase))
        
        # 漂浮物特性
        drift_coeff = 0.03  # 风漂流系数（3%风速）
        if request.is_vertical:
            drift_coeff = 0.02  # 垂直漂浮受风面积小
        if not request.has_lifejacket:
            drift_coeff *= 1.2  # 无救生衣时水中部分多，风影响小但海流影响大
        
        # ============== 第三步：时间步进计算轨迹 ==============
        trajectory = []
        dt = 1.0  # 时间步长：1小时
        num_steps = int(request.duration_hours / dt)
        
        # 初始位置
        lon = current_lon
        lat = current_lat
        
        # 添加初始点
        trajectory.append(TrajectoryPoint(
            time=seed_time,
            lon_mean=round(lon, 5),
            lat_mean=round(lat, 5),
            lon_std=0.001,
            lat_std=0.001
        ))
        
        # 扩散系数（随时间增加不确定性）
        diffusion_coeff = 0.05  # 度²/小时
        
        for step in range(num_steps):
            t = step * dt
            current_time = seed_time + timedelta(hours=t)
            t_hour = current_time.hour + current_time.minute / 60
            
            # 1. 当前时刻的环境条件
            # 风场：有日变化
            wind_speed = base_wind_speed + 1.5 * np.sin((t_hour - 6) / 24 * 2 * np.pi)
            wind_dir = wind_base_dir + 30 * np.sin(t_hour / 12 * np.pi)
            
            # 海流：受潮汐影响
            tidal_phase_t = (t_hour % 12.42) / 12.42 * 2 * np.pi
            current_speed = base_current_speed + 0.15 * np.sin(tidal_phase_t)
            current_dir = current_base_dir + 45 * np.sin(tidal_phase_t)
            
            # 近岸余流（如果靠近海岸）
            # 简化：根据位置调整流向，使其更平行于海岸
            dist_to_island = np.sqrt((lon - 110.0)**2 + (lat - 19.0)**2)
            if dist_to_island < 1.0:  # 距离岛1度以内
                # 近岸效应：流向更平行于岛的轮廓
                # 计算到岛中心的方位角
                angle_to_center = np.arctan2(lat - 19.0, lon - 110.0)
                # 流向调整为切线方向 + 基础流向
                coastal_dir = np.degrees(angle_to_center) + 90
                current_dir = 0.6 * current_dir + 0.4 * coastal_dir
            
            # 2. 计算漂移速度
            # 风漂流
            wind_drift_speed = wind_speed * drift_coeff
            wind_drift_dir = wind_dir  # 风漂流顺着风向
            
            # 海流漂移
            current_drift_speed = current_speed
            current_drift_dir = current_dir
            
            # 合成漂移速度（矢量叠加）
            wind_rad = np.radians(wind_drift_dir)
            current_rad = np.radians(current_drift_dir)
            
            drift_u = wind_drift_speed * np.sin(wind_rad) + current_drift_speed * np.sin(current_rad)
            drift_v = wind_drift_speed * np.cos(wind_rad) + current_drift_speed * np.cos(current_rad)
            
            total_drift_speed = np.sqrt(drift_u**2 + drift_v**2)
            total_drift_dir = np.degrees(np.arctan2(drift_u, drift_v))
            
            # 3. 计算位移（dt小时）
            dt_seconds = dt * 3600
            displacement_m = total_drift_speed * dt_seconds
            
            # 转换为经纬度位移
            lat_km_per_deg = 111.0
            lon_km_per_deg = 111.0 * np.cos(np.radians(lat))
            
            dlat = (displacement_m / 1000 / lat_km_per_deg) * np.cos(np.radians(total_drift_dir))
            dlon = (displacement_m / 1000 / lon_km_per_deg) * np.sin(np.radians(total_drift_dir))
            
            # 4. 更新位置
            new_lon = lon + dlon
            new_lat = lat + dlat
            
            # 5. 【关键】海岸线掩膜检查
            if is_land_masked(new_lon, new_lat):
                # 撞岸了！调整位置到最近的海域
                new_lon, new_lat = constrain_to_sea_masked(new_lon, new_lat)
                # 撞岸后沿岸边滑动，方向调整为沿岸方向
            
            # 6. 扩散（随机扰动）
            diffusion_sigma = np.sqrt(diffusion_coeff * dt)
            new_lon += random.gauss(0, diffusion_sigma)
            new_lat += random.gauss(0, diffusion_sigma)
            
            # 7. 再次确保在海上
            if is_land_masked(new_lon, new_lat):
                new_lon, new_lat = constrain_to_sea_masked(new_lon, new_lat)
            
            lon, lat = new_lon, new_lat
            
            # 8. 计算不确定性（随时间增加）
            unc_lon = np.sqrt(0.001**2 + diffusion_coeff * (t + dt))
            unc_lat = np.sqrt(0.001**2 + diffusion_coeff * (t + dt))
            
            # 添加轨迹点
            trajectory.append(TrajectoryPoint(
                time=current_time + timedelta(hours=dt),
                lon_mean=round(lon, 5),
                lat_mean=round(lat, 5),
                lon_std=round(unc_lon, 5),
                lat_std=round(unc_lat, 5)
            ))
        
        # ============== 第四步：计算最终结果 ==============
        final_lon = lon
        final_lat = lat
        
        # 漂移距离
        lat_km_per_deg = 111.0
        lon_km_per_deg = 111.0 * np.cos(np.radians((current_lat + final_lat) / 2))
        
        drift_distance_km = np.sqrt(
            ((final_lon - current_lon) * lon_km_per_deg)**2 +
            ((final_lat - current_lat) * lat_km_per_deg)**2
        )
        
        # 平均速度（节）
        avg_speed_knots = (drift_distance_km / request.duration_hours) * 0.539957
        
        # 最终不确定性（95%置信度，约2σ）
        final_unc_lon = trajectory[-1].lon_std * 2
        final_unc_lat = trajectory[-1].lat_std * 2
        
        # 搜索区域（基于最终不确定性 + 漂移距离的30%）
        search_radius_km = max(
            2.0,  # 最小2公里
            max(final_unc_lon * lon_km_per_deg, final_unc_lat * lat_km_per_deg) * 1.5 + drift_distance_km * 0.2
        )
        search_area_km2 = np.pi * search_radius_km**2
        
        # ============== 第五步：构建响应 ==============
        response = DriftResponse(
            request_id=request_id,
            success=True,
            timestamp=datetime.now(),
            initial_position=Position(
                lon=current_lon,
                lat=current_lat,
                time=seed_time
            ),
            predicted_position=Position(
                lon=round(final_lon, 5),
                lat=round(final_lat, 5),
                time=seed_time + timedelta(hours=request.duration_hours)
            ),
            drift_distance_km=round(drift_distance_km, 2),
            avg_speed_knots=round(avg_speed_knots, 2),
            uncertainty_lon_deg=round(final_unc_lon, 5),
            uncertainty_lat_deg=round(final_unc_lat, 5),
            search_area=SearchArea(
                center_lon=round(final_lon, 5),
                center_lat=round(final_lat, 5),
                bounds={
                    'lon_min': round(final_lon - search_radius_km / lon_km_per_deg, 5),
                    'lon_max': round(final_lon + search_radius_km / lon_km_per_deg, 5),
                    'lat_min': round(final_lat - search_radius_km / lat_km_per_deg, 5),
                    'lat_max': round(final_lat + search_radius_km / lat_km_per_deg, 5)
                },
                radius_km=round(search_radius_km, 1),
                area_km2=round(search_area_km2, 1),
                confidence=0.95,
                n_sigma=2
            ),
            trajectory=trajectory,
            message="预测成功（已优化算法，含海岸线掩膜约束）"
        )
        
        logger.info(f"预测完成: 终点 {final_lon:.4f}°E, {final_lat:.4f}°N, 距离 {drift_distance_km:.2f} km")
        
        # 保存历史
        background_tasks.add_task(save_prediction_history, request_id, request.dict(), response.dict())
        
        return response
        
    except Exception as e:
        logger.error(f"预测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


async def save_prediction_history(request_id: str, request: Dict, response: Dict):
    """保存预测历史"""
    try:
        record = {
            'request_id': request_id,
            'timestamp': datetime.now().isoformat(),
            'request': request,
            'response': response
        }
        
        prediction_history.append(record)
        
        if len(prediction_history) > 100:
            prediction_history.pop(0)
        
        history_file = OUTPUT_DIR / 'prediction_history.json'
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(prediction_history, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"预测历史已保存: {request_id}")
        
    except Exception as e:
        logger.error(f"保存预测历史失败: {e}")


# ==================== 环境数据接口 ====================

@app.post("/api/v1/environmental-data")
async def get_environmental_data(request: EnvironmentalDataRequest):
    """
    获取海洋环境数据 - 海南岛周围版本
    
    返回海南岛周围30海里区域模拟的实时海洋环境数据
    实际应用中应从 NOAA/CMEMS 等数据源获取
    """
    try:
        # 生成模拟的实时海洋数据
        now = datetime.now()
        hour = now.hour + now.minute / 60
        
        # 基于时间变化的环境参数
        # 风场：白天较强，夜间较弱
        wind_speed = 6 + 4 * np.sin((hour - 6) / 24 * 2 * np.pi) + random.uniform(-2, 2)
        wind_dir = 180 + 45 * np.sin(hour / 12 * 2 * np.pi)
        
        # 表层海流：受潮波控制，半日潮周期
        tidal_phase = (hour % 12.5) / 12.5 * 2 * np.pi
        current_speed = 0.4 + 0.3 * np.abs(np.sin(tidal_phase)) + random.uniform(-0.1, 0.1)
        current_dir = 90 + 60 * np.sin(tidal_phase)  # NE-SW 方向
        
        # 次表层海流 (0-10m)：流速约为表层的 0.6-0.8
        subsurface_speed = current_speed * (0.6 + random.uniform(0, 0.2))
        subsurface_dir = current_dir + random.uniform(-15, 15)
        
        # 近岸余流：受地形和潮波共同作用
        residual_speed = 0.15 + 0.1 * np.abs(np.cos(tidal_phase))
        residual_dir = 45 + 30 * np.cos(tidal_phase)
        
        # 浪高：与风场相关
        wave_height = 0.8 + 0.5 * wind_speed / 10 + random.uniform(-0.3, 0.3)
        
        # 水温：海南岛周围约 25-28°C，季节变化
        water_temp = 26 + 2 * np.sin((now.month - 3) / 12 * 2 * np.pi)
        
        # 潮位和潮汐信息
        tidal_level = 1.5 * np.sin(tidal_phase)
        tidal_type = "半日潮"
        tidal_phase_text = "涨潮" if tidal_level > 0.2 else ("落潮" if tidal_level < -0.2 else "平潮")
        
        data = {
            'success': True,
            'timestamp': now.isoformat(),
            'location': {
                'name': '海南岛周围',
                'bounds': {
                    'lon_min': request.lon_min,
                    'lat_min': request.lat_min,
                    'lon_max': request.lon_max,
                    'lat_max': request.lat_max
                }
            },
            'wind': {
                'speed': round(max(0, wind_speed), 1),
                'direction': round(wind_dir % 360, 0),
                'speed_unit': 'm/s'
            },
            'surface_current': {
                'speed': round(max(0, current_speed), 2),
                'direction': round(current_dir % 360, 0),
                'speed_unit': 'm/s'
            },
            'subsurface_current': {
                'depth_range': '0-10m',
                'speed': round(max(0, subsurface_speed), 2),
                'direction': round(subsurface_dir % 360, 0),
                'speed_unit': 'm/s'
            },
            'residual_current': {
                'speed': round(max(0, residual_speed), 2),
                'direction': round(residual_dir % 360, 0),
                'speed_unit': 'm/s'
            },
            'wave': {
                'height': round(max(0.1, wave_height), 1),
                'height_unit': 'm'
            },
            'temperature': {
                'water': round(max(0, water_temp), 1),
                'water_unit': '°C'
            },
            'tidal': {
                'level': round(tidal_level, 2),
                'level_unit': 'm',
                'type': tidal_type,
                'phase': tidal_phase_text
            }
        }
        
        return data
        
    except Exception as e:
        logger.error(f"获取环境数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 历史记录接口 ====================

@app.get("/api/v1/history")
async def get_history(limit: int = 10):
    """获取预测历史"""
    return prediction_history[-limit:]


@app.get("/api/v1/history/{request_id}/export")
async def export_prediction(request_id: str, format: str = "json"):
    """导出预测结果"""
    target = None
    for record in prediction_history:
        if record.get('request_id') == request_id:
            target = record
            break
    
    if not target:
        raise HTTPException(status_code=404, detail="预测记录不存在")
    
    if format == "json":
        return target
    elif format == "csv":
        csv_lines = ["时间,经度,纬度,速度(节),方向(度)"]
        for tp in target.get('trajectory', []):
            csv_lines.append(f"{tp['time']},{tp['lon_mean']},{tp['lat_mean']},{tp.get('speed_knots', 'N/A')},{tp.get('direction', 'N/A')}")
        csv_content = "\n".join(csv_lines)
        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=prediction_{request_id}.csv"}
        )
    else:
        raise HTTPException(status_code=400, detail="不支持的导出格式")


@app.get("/api/v1/history/{request_id}")
async def get_history_by_id(request_id: str):
    """根据ID获取预测详情"""
    for record in prediction_history:
        if record['request_id'] == request_id:
            return record
    raise HTTPException(status_code=404, detail="未找到该预测记录")


@app.get("/api/v1/stats")
async def get_statistics():
    """获取统计信息"""
    return {
        'total_predictions': len(prediction_history),
        'total_ai_queries': len(ai_conversation_history),
        'timestamp': datetime.now(),
        'uptime': 'running',
        'location': 'Hainan Island'
    }


# ==================== AI问答接口 ====================

@app.post("/api/v1/ai/chat", response_model=AIResponse)
async def ai_chat(request: AIRequest):
    """
    DeepSeek AI 问答接口
    
    安全特性：
    - 输入长度限制（最大2000字符）
    - XSS防护（清理HTML/JS标签）
    - API调用超时控制
    - 错误信息脱敏
    """
    try:
        if not DEEPSEEK_API_KEY:
            raise HTTPException(status_code=503, detail="AI服务未配置，请联系管理员")
        
        clean_question = sanitize_input(request.question, max_length=2000)
        if not clean_question:
            raise HTTPException(status_code=400, detail="问题内容不能为空")
        
        logger.info(f"AI请求 - 问题长度: {len(clean_question)} 字符")
        
        messages = [
            {
                "role": "system",
                "content": """你是一个海上搜救领域的AI助手。你的专业知识包括：
1. 海洋漂移预测原理和方法
2. 海上遇险人员搜救流程
3. 海洋气象和海流知识
4. 海南岛周围海域地理特征

请用中文回答问题，保持专业但易懂的语气。

重要格式要求：
1. 只输出纯文本，不要使用任何Markdown格式
2. 不要使用标题符号（#）
3. 不要使用加粗、斜体符号（**、*、__、_）
4. 不要使用列表符号（-、+、数字序号）
5. 不要使用代码块（```）
6. 不要使用引用符号（>）
7. 不要使用表格、分割线等格式
8. 直接输出答案内容，不要添加多余的装饰符号"""
            },
            {
                "role": "user",
                "content": clean_question
            }
        ]

        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }

        data = {
            "model": DEEPSEEK_MODEL,
            "messages": messages,
            "max_tokens": min(request.max_tokens, 4096),
            "temperature": 0.7,
            "stream": False
        }

        try:
            response = requests.post(
                DEEPSEEK_API_URL, 
                headers=headers, 
                json=data, 
                timeout=30
            )
        except requests.exceptions.Timeout:
            logger.error("AI请求超时")
            raise HTTPException(status_code=504, detail="AI服务响应超时，请稍后重试")
        except requests.exceptions.ConnectionError:
            logger.error("AI服务连接失败")
            raise HTTPException(status_code=503, detail="无法连接到AI服务")
        
        if response.status_code == 401:
            logger.error("API Key验证失败")
            raise HTTPException(status_code=503, detail="AI服务配置错误，请联系管理员")
        
        if response.status_code == 429:
            logger.warning("API调用频率超限")
            raise HTTPException(status_code=429, detail="请求过于频繁，请稍后再试")
        
        if response.status_code != 200:
            logger.error(f"AI服务错误: {response.status_code}")
            raise HTTPException(status_code=500, detail="AI服务暂时不可用")

        result = response.json()
        
        if 'choices' not in result or not result['choices']:
            raise HTTPException(status_code=500, detail="AI服务返回格式异常")
            
        answer = result['choices'][0]['message']['content']
        
        answer = sanitize_output(answer, max_length=8000)

        conversation_id = request.conversation_id or f"AI_{datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}"

        ai_conversation_history.append({
            'conversation_id': conversation_id,
            'question': clean_question,
            'answer': answer,
            'timestamp': datetime.now().isoformat(),
            'model': DEEPSEEK_MODEL
        })

        if len(ai_conversation_history) > 100:
            ai_conversation_history.pop(0)

        return AIResponse(
            success=True,
            answer=answer,
            conversation_id=conversation_id,
            timestamp=datetime.now(),
            model=DEEPSEEK_MODEL
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI处理失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="服务内部错误，请稍后重试")


@app.get("/api/v1/ai/history")
async def get_ai_history(limit: int = 10):
    """获取AI对话历史"""
    return ai_conversation_history[-limit:]


@app.get("/api/v1/ai/health")
async def ai_health_check():
    """检查AI服务状态"""
    try:
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}"}
        # 简单的健康检查
        response = requests.get("https://api.deepseek.com/v1/models", headers=headers, timeout=10)
        if response.status_code == 200:
            return {"status": "healthy", "model": DEEPSEEK_MODEL, "timestamp": datetime.now()}
        else:
            return {"status": "unhealthy", "error": response.text, "timestamp": datetime.now()}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e), "timestamp": datetime.now()}


# 静态文件服务（必须放在所有API路由之后）
app.mount("/", StaticFiles(directory=str(PROJECT_DIR), html=True), name="static")


# ==================== 主程序 ====================

def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """启动服务器"""
    logger.info(f"""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🚢 海南岛周围遇险人员漂移预测 API 服务                  ║
    ║     Hainan Island Drift Prediction API Server                ║
    ║                                                              ║
    ║     服务地址: http://{host}:{port}                            ║
    ║     访问首页: http://{host}:{port}/                          ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='海南岛周围遇险人员漂移预测 API 服务')
    parser.add_argument('--host', default='0.0.0.0', help='服务地址')
    parser.add_argument('--port', type=int, default=8000, help='端口')
    parser.add_argument('--reload', action='store_true', help='开发模式')
    
    args = parser.parse_args()
    
    run_server(args.host, args.port, args.reload)
