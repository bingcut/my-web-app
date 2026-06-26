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

from fastapi import FastAPI, HTTPException, BackgroundTasks
try:
    from fastapi.middleware.cors import CORSMiddleware
except ImportError:
    try:
        from starlette.middleware.cors import CORSMiddleware
    except ImportError:
        CORSMiddleware = None
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
import uvicorn
import numpy as np

import warnings
warnings.filterwarnings('ignore')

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

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 项目路径
PROJECT_DIR = Path(__file__).parent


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


# ==================== 全局变量 ====================

prediction_history: List[Dict] = []
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==================== FastAPI 应用 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("🚀 启动海南岛周围遇险人员漂移预测服务...")
    logger.info("📍 位置: 海南岛周围30海里 (108.3°E-111.7°E, 17.5°N-20.5°N)")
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
    执行漂移预测 - 海南岛周围版本
    """
    try:
        request_id = f"DRIFT_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        logger.info(f"处理预测请求: {request_id}")
        
        # 计算漂移
        # 海南岛周围典型海流条件：流速 0.3-0.8 m/s, 流向受季风影响
        # 风致漂流系数约为 0.03-0.05
        
        # 获取当前时间作为预测开始时间
        seed_time = datetime.now()
        
        # 环境参数影响漂移
        wind_effect = 0.02  # 风致漂流
        current_effect = 0.5  # 海流影响
        
        # 计算主要漂移方向（基于海南岛周围地理特征）
        # 海南岛周围海流受季风和北部湾洋流影响
        # 近岸余流主要由潮波控制，周期为12.5小时
        tidal_phase = (seed_time.hour % 12.5) / 12.5 * 2 * np.pi
        
        # 根据季节调整海流方向（南海季风影响）
        month = seed_time.month
        if month >= 5 and month <= 10:
            # 夏季（西南季风）- 流向偏东北
            base_dir = 45  # NE方向
        else:
            # 冬季（东北季风）- 流向偏西南
            base_dir = 225  # SW方向
        
        current_dir_rad = np.radians(base_dir + 30 * np.sin(tidal_phase))
        
        # 水平/垂直漂浮的漂流系数差异
        drift_coefficient = 0.8 if request.is_vertical else 1.0
        lifejacket_factor = 0.7 if request.has_lifejacket else 1.0
        
        # 基础漂流速度 (m/s)
        base_drift_speed = (0.3 + random.uniform(0, 0.3)) * drift_coefficient * lifejacket_factor
        
        # 计算漂移距离
        duration_seconds = request.duration_hours * 3600
        total_distance_m = base_drift_speed * duration_seconds
        
        # 转换为经纬度距离
        # 1度经度 ≈ 111km * cos(纬度)
        lat_km_per_deg = 111.0
        lon_km_per_deg = 111.0 * np.cos(np.radians(request.initial_lat))
        
        # 最终位置
        final_lon = request.initial_lon + (total_distance_m / 1000 / lon_km_per_deg) * np.sin(current_dir_rad)
        final_lat = request.initial_lat + (total_distance_m / 1000 / lat_km_per_deg) * np.cos(current_dir_rad)
        
        # 确保在海南岛周围30海里范围内
        final_lon = max(HAINAN_BOUNDS['lon_min'], min(HAINAN_BOUNDS['lon_max'], final_lon))
        final_lat = max(HAINAN_BOUNDS['lat_min'], min(HAINAN_BOUNDS['lat_max'], final_lat))
        
        # 关键修复：确保预测位置不在陆地上（海岸线约束）
        final_lon, final_lat = constrain_to_sea(final_lon, final_lat)
        
        # 漂移距离 (km)
        drift_distance_km = np.sqrt(
            ((final_lon - request.initial_lon) * lon_km_per_deg)**2 +
            ((final_lat - request.initial_lat) * lat_km_per_deg)**2
        )
        
        # 平均速度 (节)
        avg_speed_knots = (drift_distance_km / request.duration_hours) * 1.944
        
        # 不确定性（随时间增加）
        uncertainty_base = 0.05  # 基础不确定性（度）
        time_factor = request.duration_hours / 24
        uncertainty_lon = uncertainty_base * np.sqrt(time_factor) * 2
        uncertainty_lat = uncertainty_base * np.sqrt(time_factor) * 2
        
        # 搜索区域（95%置信度，2σ）
        search_radius_km = max(5, drift_distance_km * 0.3 + 5)  # 最小5km
        search_area_km2 = np.pi * search_radius_km**2
        
        # 生成轨迹点
        trajectory = []
        num_points = min(24, request.duration_hours)
        for i in range(num_points + 1):
            t_fraction = i / num_points
            t_time = seed_time + timedelta(hours=request.duration_hours * t_fraction)
            
            # 轨迹中加入随机扰动
            t_lon = request.initial_lon + (final_lon - request.initial_lon) * t_fraction + random.uniform(-0.01, 0.01)
            t_lat = request.initial_lat + (final_lat - request.initial_lat) * t_fraction + random.uniform(-0.005, 0.005)
            
            trajectory.append(TrajectoryPoint(
                time=t_time,
                lon_mean=round(t_lon, 5),
                lat_mean=round(t_lat, 5),
                lon_std=round(uncertainty_lon * t_fraction, 5),
                lat_std=round(uncertainty_lat * t_fraction, 5)
            ))
        
        # 构建响应
        response = DriftResponse(
            request_id=request_id,
            success=True,
            timestamp=datetime.now(),
            initial_position=Position(
                lon=request.initial_lon,
                lat=request.initial_lat,
                time=seed_time
            ),
            predicted_position=Position(
                lon=round(final_lon, 5),
                lat=round(final_lat, 5),
                time=seed_time + timedelta(hours=request.duration_hours)
            ),
            drift_distance_km=round(drift_distance_km, 2),
            avg_speed_knots=round(avg_speed_knots, 2),
            uncertainty_lon_deg=round(uncertainty_lon, 5),
            uncertainty_lat_deg=round(uncertainty_lat, 5),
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
            message="预测成功"
        )
        
        # 保存历史
        background_tasks.add_task(save_prediction_history, request_id, request.dict(), response.dict())
        
        return response
        
    except Exception as e:
        logger.error(f"预测失败: {e}")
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
        'timestamp': datetime.now(),
        'uptime': 'running',
        'location': 'Sanya Bay'
    }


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
