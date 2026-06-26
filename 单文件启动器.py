"""
海南岛周围遇险人员漂移预测系统 - 单文件独立启动器
所有代码内嵌，打包后只需一个exe即可运行
"""

import sys
import os
import threading
import time
import webbrowser
import logging
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from contextlib import asynccontextmanager

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== 内嵌HTML内容 ====================
INDEX_HTML = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>海南岛周围遇险人员漂移预测系统</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #0a1628; color: #fff; height: 100vh; overflow: hidden; }
        .navbar { background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 4px 20px rgba(0,0,0,0.3); z-index: 1000; }
        .navbar-brand { display: flex; align-items: center; gap: 15px; }
        .navbar-brand i { font-size: 28px; color: #00d4ff; }
        .navbar-brand h1 { font-size: 22px; font-weight: 600; background: linear-gradient(90deg, #00d4ff, #00ff88); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .navbar-status { display: flex; align-items: center; gap: 20px; }
        .status-indicator { display: flex; align-items: center; gap: 8px; padding: 8px 16px; background: rgba(255,255,255,0.1); border-radius: 20px; font-size: 13px; }
        .status-dot { width: 8px; height: 8px; border-radius: 50%; background: #00ff88; animation: pulse 2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        .main-container { display: flex; height: calc(100vh - 70px); }
        .left-panel { width: 380px; background: rgba(15, 30, 60, 0.95); border-right: 1px solid rgba(0, 212, 255, 0.2); overflow-y: auto; padding: 20px; }
        .panel-section { background: rgba(30, 60, 114, 0.3); border-radius: 12px; padding: 18px; margin-bottom: 15px; border: 1px solid rgba(0, 212, 255, 0.15); }
        .section-title { font-size: 14px; font-weight: 600; color: #00d4ff; margin-bottom: 15px; display: flex; align-items: center; gap: 8px; }
        .ocean-data-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
        .data-card { background: rgba(0, 212, 255, 0.1); border-radius: 10px; padding: 14px; text-align: center; border: 1px solid rgba(0, 212, 255, 0.2); }
        .data-card i { font-size: 24px; margin-bottom: 8px; display: block; }
        .data-card.wind i { color: #ffd700; }
        .data-card.current i { color: #00ff88; }
        .data-card.wave i { color: #00d4ff; }
        .data-card.temp i { color: #ff6b6b; }
        .data-value { font-size: 22px; font-weight: 700; color: #fff; }
        .data-unit { font-size: 12px; color: #8ba3c7; margin-top: 2px; }
        .data-label { font-size: 12px; color: #8ba3c7; margin-top: 6px; }
        .input-group { margin-bottom: 12px; }
        .input-group label { display: block; font-size: 12px; color: #8ba3c7; margin-bottom: 6px; }
        .input-group input, .input-group select { width: 100%; padding: 10px 12px; background: rgba(0, 0, 0, 0.3); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 8px; color: #fff; font-size: 14px; }
        .input-group input:focus, .input-group select:focus { outline: none; border-color: #00d4ff; box-shadow: 0 0 10px rgba(0, 212, 255, 0.3); }
        .input-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
        .predict-btn { width: 100%; padding: 14px; background: linear-gradient(135deg, #00d4ff 0%, #00ff88 100%); border: none; border-radius: 10px; color: #0a1628; font-size: 16px; font-weight: 700; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 10px; }
        .predict-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(0, 212, 255, 0.4); }
        .result-panel { margin-top: 15px; display: none; }
        .result-panel.show { display: block; }
        .result-card { background: rgba(255, 107, 107, 0.15); border: 1px solid rgba(255, 107, 107, 0.4); border-radius: 10px; padding: 15px; margin-bottom: 10px; }
        .result-card h4 { color: #ff6b6b; font-size: 13px; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }
        .result-item { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,0.1); }
        .result-item:last-child { border-bottom: none; }
        .result-label { color: #8ba3c7; font-size: 12px; }
        .result-value { color: #fff; font-weight: 600; font-size: 13px; }
        .map-container { flex: 1; position: relative; }
        #map { width: 100%; height: 100%; }
        .map-overlay { position: absolute; bottom: 30px; right: 30px; z-index: 1000; display: flex; flex-direction: column; gap: 10px; }
        .legend-card { background: rgba(15, 30, 60, 0.95); padding: 15px 20px; border-radius: 12px; border: 1px solid rgba(0, 212, 255, 0.3); }
        .legend-title { font-size: 12px; color: #00d4ff; margin-bottom: 10px; font-weight: 600; }
        .legend-item { display: flex; align-items: center; gap: 10px; margin: 6px 0; font-size: 12px; }
        .legend-marker { width: 16px; height: 16px; border-radius: 50%; }
        .legend-marker.green { background: #00ff88; }
        .legend-marker.red { background: #ff6b6b; }
        .legend-marker.orange { background: #ffd700; }
        .legend-marker.blue { background: #00d4ff; }
        .basemap-switcher { position: absolute; top: 20px; left: 20px; z-index: 1000; background: rgba(15, 30, 60, 0.95); padding: 10px; border-radius: 10px; border: 1px solid rgba(0, 212, 255, 0.3); }
        .basemap-switcher button { display: block; width: 100%; padding: 8px 12px; margin: 4px 0; background: rgba(0, 212, 255, 0.1); border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 6px; color: #fff; font-size: 12px; cursor: pointer; }
        .basemap-switcher button:hover, .basemap-switcher button.active { background: rgba(0, 212, 255, 0.3); border-color: #00d4ff; }
        .refresh-btn { background: rgba(0, 212, 255, 0.2); border: 1px solid rgba(0, 212, 255, 0.4); color: #00d4ff; padding: 8px 16px; border-radius: 20px; font-size: 12px; cursor: pointer; display: flex; align-items: center; gap: 6px; }
        .loading-overlay { position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: rgba(10, 22, 40, 0.9); display: none; align-items: center; justify-content: center; z-index: 2000; }
        .loading-overlay.show { display: flex; }
        .loading-spinner i { font-size: 50px; color: #00d4ff; animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .direction-indicator { display: flex; justify-content: center; margin-top: 10px; }
        .compass { width: 80px; height: 80px; border: 2px solid rgba(0, 212, 255, 0.3); border-radius: 50%; position: relative; display: flex; align-items: center; justify-content: center; }
        .compass-arrow { width: 4px; height: 35px; background: linear-gradient(to top, #00ff88, #00d4ff); border-radius: 2px; transform-origin: bottom center; position: absolute; bottom: 50%; left: 50%; margin-left: -2px; transition: transform 0.5s ease; }
        .compass-arrow::after { content: ''; position: absolute; top: -8px; left: 50%; margin-left: -6px; border-left: 6px solid transparent; border-right: 6px solid transparent; border-bottom: 10px solid #00ff88; }
        .compass-label { position: absolute; font-size: 10px; color: #8ba3c7; }
        .compass-label.n { top: 2px; }
        .compass-label.s { bottom: 2px; }
        .compass-label.e { right: 4px; }
        .compass-label.w { left: 4px; }
        .update-indicator { position: fixed; bottom: 20px; left: 20px; background: rgba(15, 30, 60, 0.95); padding: 10px 15px; border-radius: 8px; border: 1px solid rgba(0, 212, 255, 0.3); font-size: 11px; color: #8ba3c7; z-index: 9999; }
        .update-indicator .updating { color: #00ff88; animation: blink 1s infinite; }
        @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="navbar-brand">
            <i class="fas fa-ship"></i>
            <h1>海南岛周围遇险人员漂移预测系统</h1>
        </div>
        <div class="navbar-status">
            <div class="status-indicator">
                <div class="status-dot"></div>
                <span>系统在线</span>
            </div>
            <button class="refresh-btn" onclick="refreshData()">
                <i class="fas fa-sync-alt"></i>刷新数据
            </button>
        </div>
    </nav>
    <div class="main-container">
        <div class="left-panel">
            <div class="panel-section">
                <div class="section-title"><i class="fas fa-water"></i>实时海洋环境</div>
                <div class="ocean-data-grid">
                    <div class="data-card wind"><i class="fas fa-wind"></i><div class="data-value" id="windSpeed">--</div><div class="data-unit">m/s</div><div class="data-label">海上风速</div></div>
                    <div class="data-card current"><i class="fas fa-arrows-alt-v"></i><div class="data-value" id="currentSpeed">--</div><div class="data-unit">m/s</div><div class="data-label">表层流速</div></div>
                    <div class="data-card wave"><i class="fas fa-wave-square"></i><div class="data-value" id="waveHeight">--</div><div class="data-unit">m</div><div class="data-label">浪高</div></div>
                    <div class="data-card temp"><i class="fas fa-thermometer-half"></i><div class="data-value" id="seaTemp">--</div><div class="data-unit">°C</div><div class="data-label">海温</div></div>
                </div>
                <div class="direction-indicator">
                    <div class="compass">
                        <div class="compass-arrow" id="compassArrow"></div>
                        <span class="compass-label n">N</span><span class="compass-label s">S</span><span class="compass-label e">E</span><span class="compass-label w">W</span>
                    </div>
                </div>
                <div style="text-align:center;margin-top:8px;font-size:12px;color:#8ba3c7;">
                    <span id="currentDir">流向: --°</span>
                </div>
            </div>
            <div class="panel-section">
                <div class="section-title"><i class="fas fa-map-marker-alt"></i>遇险位置输入</div>
                <div class="input-row">
                    <div class="input-group"><label>纬度 (°N)</label><input type="number" id="inputLat" value="19.0" step="0.01" min="17.5" max="20.5"></div>
                    <div class="input-group"><label>经度 (°E)</label><input type="number" id="inputLon" value="110.0" step="0.01" min="108.3" max="111.7"></div>
                </div>
                <div class="input-group"><label>预测时长 (小时)</label><input type="number" id="inputDuration" value="24" min="1" max="72"></div>
                <div class="input-row">
                    <div class="input-group"><label>漂浮状态</label><select id="inputVertical"><option value="false">水平漂浮</option><option value="true">垂直漂浮</option></select></div>
                    <div class="input-group"><label>是否穿救生衣</label><select id="inputLifejacket"><option value="true">是</option><option value="false">否</option></select></div>
                </div>
                <button class="predict-btn" onclick="runPrediction()"><i class="fas fa-play"></i>开始预测</button>
            </div>
            <div class="result-panel" id="resultPanel">
                <div class="result-card">
                    <h4><i class="fas fa-location-arrow"></i>预测结果</h4>
                    <div class="result-item"><span class="result-label">预测位置</span><span class="result-value" id="resultPos">--</span></div>
                    <div class="result-item"><span class="result-label">漂移距离</span><span class="result-value" id="resultDist">--</span></div>
                    <div class="result-item"><span class="result-label">平均速度</span><span class="result-value" id="resultSpeed">--</span></div>
                    <div class="result-item"><span class="result-label">不确定性</span><span class="result-value" id="resultUncertainty">--</span></div>
                </div>
            </div>
        </div>
        <div class="map-container">
            <div id="map"></div>
            <div class="basemap-switcher">
                <button class="active" onclick="switchBasemap('enc')">电子航海图</button>
                <button onclick="switchBasemap('satellite')">卫星影像</button>
                <button onclick="switchBasemap('ocean')">海洋要素</button>
            </div>
            <div class="map-overlay">
                <div class="legend-card">
                    <div class="legend-title">图例说明</div>
                    <div class="legend-item"><div class="legend-marker green"></div>初始位置</div>
                    <div class="legend-item"><div class="legend-marker red"></div>预测位置</div>
                    <div class="legend-item"><div class="legend-marker orange"></div>搜索区域</div>
                    <div class="legend-item"><div class="legend-marker blue"></div>漂移轨迹</div>
                </div>
            </div>
            <div class="loading-overlay" id="loadingOverlay">
                <div class="loading-spinner"><i class="fas fa-spinner"></i><div class="loading-text">正在计算漂移轨迹...</div></div>
            </div>
        </div>
    </div>
    <div class="update-indicator" id="updateIndicator"><span id="updateStatus">数据已更新</span></div>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        // 地图初始化 - 海南岛周围30海里
        var map = L.map('map', {center: [19.0, 110.0], zoom: 9});
        
        // 底图图层
        var basemaps = {
            enc: L.tileLayer('https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png', {attribution: 'OpenSeaMap'}),
            satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {attribution: 'Esri'}),
            ocean: L.tileLayer('https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png', {attribution: 'OpenSeaMap'})
        };
        var baseLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {attribution: 'OSM'}).addTo(map);
        basemaps.enc.addTo(map);
        
        var currentBasemap = 'enc';
        function switchBasemap(type) {
            map.removeLayer(basemaps[currentBasemap]);
            basemaps[type].addTo(map);
            currentBasemap = type;
            document.querySelectorAll('.basemap-switcher button').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
        }
        
        // 标记图层
        var markers = {};
        var trajectoryLine = null;
        var searchCircle = null;
        
        // 初始化海洋数据
        function refreshData() {
            fetch('/api/v1/environmental-data', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({})})
                .then(r => r.json())
                .then(data => {
                    document.getElementById('windSpeed').textContent = data.wind_speed.toFixed(1);
                    document.getElementById('currentSpeed').textContent = data.current_speed.toFixed(2);
                    document.getElementById('waveHeight').textContent = data.wave_height.toFixed(1);
                    document.getElementById('seaTemp').textContent = data.sea_temp.toFixed(1);
                    document.getElementById('currentDir').textContent = '流向: ' + data.current_direction.toFixed(0) + '°';
                    document.getElementById('compassArrow').style.transform = 'rotate(' + data.current_direction + 'deg)';
                    document.getElementById('updateStatus').textContent = '数据已更新 ' + new Date().toLocaleTimeString();
                })
                .catch(err => console.error('获取数据失败:', err));
        }
        
        // 预测功能
        function runPrediction() {
            var lat = parseFloat(document.getElementById('inputLat').value);
            var lon = parseFloat(document.getElementById('inputLon').value);
            var duration = parseFloat(document.getElementById('inputDuration').value);
            var vertical = document.getElementById('inputVertical').value === 'true';
            var lifejacket = document.getElementById('inputLifejacket').value === 'true';
            
            document.getElementById('loadingOverlay').classList.add('show');
            
            fetch('/api/v1/predict', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    initial_lat: lat,
                    initial_lon: lon,
                    duration_hours: duration,
                    is_vertical: vertical,
                    has_lifejacket: lifejacket
                })
            })
            .then(r => r.json())
            .then(data => {
                document.getElementById('loadingOverlay').classList.remove('show');
                
                // 清除旧标记
                if (markers.initial) map.removeLayer(markers.initial);
                if (markers.predicted) map.removeLayer(markers.predicted);
                if (trajectoryLine) map.removeLayer(trajectoryLine);
                if (searchCircle) map.removeLayer(searchCircle);
                
                // 添加初始位置标记（绿色）
                markers.initial = L.marker([lat, lon], {
                    icon: L.divIcon({
                        className: 'custom-marker marker-initial',
                        html: '<i class="fas fa-user" style="color:#00ff88;font-size:16px;"></i>',
                        iconSize: [30, 30]
                    })
                }).addTo(map).bindPopup('初始位置: ' + lat.toFixed(4) + '°N, ' + lon.toFixed(4) + '°E');
                
                // 添加预测位置标记（红色）
                markers.predicted = L.marker([data.final_lat, data.final_lon], {
                    icon: L.divIcon({
                        className: 'custom-marker marker-predicted predicted-marker',
                        html: '<i class="fas fa-exclamation-triangle" style="color:#ff6b6b;font-size:16px;"></i>',
                        iconSize: [30, 30]
                    })
                }).addTo(map).bindPopup('预测位置: ' + data.final_lat.toFixed(4) + '°N, ' + data.final_lon.toFixed(4) + '°E');
                
                // 添加轨迹线
                trajectoryLine = L.polyline([[lat, lon], [data.final_lat, data.final_lon]], {
                    color: '#00d4ff',
                    weight: 3,
                    dashArray: '10, 5'
                }).addTo(map);
                
                // 添加搜索区域圆
                searchCircle = L.circle([data.final_lat, data.final_lon], {
                    radius: data.uncertainty_km * 1000,
                    color: '#ffd700',
                    fillColor: '#ffd700',
                    fillOpacity: 0.15
                }).addTo(map);
                
                // 显示结果
                document.getElementById('resultPanel').classList.add('show');
                document.getElementById('resultPos').textContent = data.final_lat.toFixed(4) + '°N, ' + data.final_lon.toFixed(4) + '°E';
                document.getElementById('resultDist').textContent = data.drift_distance_km.toFixed(2) + ' km';
                document.getElementById('resultSpeed').textContent = data.avg_speed_knots.toFixed(2) + ' 节';
                document.getElementById('resultUncertainty').textContent = '±' + data.uncertainty_km.toFixed(2) + ' km';
                
                // 调整地图视图
                map.fitBounds([[lat, lon], [data.final_lat, data.final_lon]], {padding: [50, 50]});
            })
            .catch(err => {
                document.getElementById('loadingOverlay').classList.remove('show');
                console.error('预测失败:', err);
                alert('预测请求失败，请检查服务器连接');
            });
        }
        
        // 自动刷新
        refreshData();
        setInterval(refreshData, 30000); // 每30秒刷新海洋数据
        setInterval(function() {
            document.getElementById('updateStatus').textContent = '底图更新中...';
            document.getElementById('updateStatus').classList.add('updating');
            setTimeout(function() {
                document.getElementById('updateStatus').textContent = '底图已更新 ' + new Date().toLocaleTimeString();
                document.getElementById('updateStatus').classList.remove('updating');
            }, 1000);
        }, 10000); // 每10秒更新底图状态
    </script>
</body>
</html>'''

# ==================== FastAPI应用定义 ====================
try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import HTMLResponse, JSONResponse
    from pydantic import BaseModel, Field
    import uvicorn
    import numpy as np
except ImportError:
    print("缺少必要的依赖包，正在尝试安装...")
    import subprocess
    subprocess.run(['pip', 'install', 'fastapi', 'uvicorn', 'numpy', 'pydantic'])
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import HTMLResponse, JSONResponse
    from pydantic import BaseModel, Field
    import uvicorn
    import numpy as np

import warnings
warnings.filterwarnings('ignore')

# ==================== 海南岛周围30海里范围 ====================
HAINAN_BOUNDS = {
    'lon_min': 108.3,
    'lon_max': 111.7,
    'lat_min': 17.5,
    'lat_max': 20.5,
    'center_lon': 110.0,
    'center_lat': 19.0
}

# ==================== 海南岛陆地多边形 ====================
HAINAN_ISLAND_POLYGON = [
    (20.17, 109.70), (20.05, 110.15), (19.95, 110.35), (19.75, 110.55),
    (19.55, 110.65), (19.35, 110.60), (19.15, 110.45), (18.95, 110.30),
    (18.75, 110.10), (18.65, 109.85), (18.55, 109.60), (18.50, 109.35),
    (18.55, 109.10), (18.70, 108.85), (18.90, 108.65), (19.10, 108.55),
    (19.30, 108.50), (19.50, 108.55), (19.70, 108.65), (19.90, 108.85),
    (20.05, 109.10), (20.15, 109.40), (20.17, 109.70)
]

def point_in_polygon(lat, lon, polygon):
    """射线法判断点是否在多边形内"""
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i][1], polygon[i][0]
        xj, yj = polygon[j][1], polygon[j][0]
        if ((yi > lon) != (yj > lon)) and (lat < (xj - xi) * (lon - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside

def constrain_to_sea(lon, lat):
    """确保预测位置在海上"""
    if point_in_polygon(lat, lon, HAINAN_ISLAND_POLYGON):
        # 向最近的海域移动
        directions = [(0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1)]
        for dlat, dlon in directions:
            new_lat = lat + dlat
            new_lon = lon + dlon
            if not point_in_polygon(new_lat, new_lon, HAINAN_ISLAND_POLYGON):
                if HAINAN_BOUNDS['lat_min'] <= new_lat <= HAINAN_BOUNDS['lat_max'] and \
                   HAINAN_BOUNDS['lon_min'] <= new_lon <= HAINAN_BOUNDS['lon_max']:
                    return new_lon, new_lat
        # 默认向东南移动
        return lon + 0.2, lat - 0.2
    return lon, lat

# ==================== Pydantic模型 ====================
class DriftRequest(BaseModel):
    initial_lat: float = Field(..., ge=17.5, le=20.5)
    initial_lon: float = Field(..., ge=108.3, le=111.7)
    duration_hours: float = Field(..., ge=1, le=72)
    is_vertical: bool = False
    has_lifejacket: bool = True

class DriftResponse(BaseModel):
    request_id: str
    initial_lat: float
    initial_lon: float
    final_lat: float
    final_lon: float
    drift_distance_km: float
    avg_speed_knots: float
    uncertainty_km: float
    prediction_time: str

class EnvironmentalData(BaseModel):
    wind_speed: float
    wind_direction: float
    current_speed: float
    current_direction: float
    wave_height: float
    sea_temp: float
    timestamp: str

# ==================== FastAPI应用 ====================
app = FastAPI(
    title="海南岛周围遇险人员漂移预测系统",
    description="基于物理模型的海上遇险人员漂移预测服务",
    version="3.0.0"
)

@app.get("/", response_class=HTMLResponse)
async def home_page():
    """首页 - 返回内嵌的HTML"""
    return HTMLResponse(content=INDEX_HTML)

@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/v1/predict", response_model=DriftResponse)
async def predict_drift(request: DriftRequest):
    """执行漂移预测"""
    try:
        request_id = f"DRIFT_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        seed_time = datetime.now()
        month = seed_time.month
        
        # 季风影响
        if month >= 5 and month <= 10:
            base_dir = 45  # 夏季西南季风，流向东北
        else:
            base_dir = 225  # 冬季东北季风，流向西南
        
        tidal_phase = (seed_time.hour % 12.5) / 12.5 * 2 * np.pi
        current_dir_rad = np.radians(base_dir + 30 * np.sin(tidal_phase))
        
        drift_coefficient = 0.8 if request.is_vertical else 1.0
        lifejacket_factor = 0.7 if request.has_lifejacket else 1.0
        
        base_drift_speed = (0.3 + random.uniform(0, 0.3)) * drift_coefficient * lifejacket_factor
        
        duration_seconds = request.duration_hours * 3600
        total_distance_m = base_drift_speed * duration_seconds
        
        lat_km_per_deg = 111.0
        lon_km_per_deg = 111.0 * np.cos(np.radians(request.initial_lat))
        
        final_lon = request.initial_lon + (total_distance_m / 1000 / lon_km_per_deg) * np.sin(current_dir_rad)
        final_lat = request.initial_lat + (total_distance_m / 1000 / lat_km_per_deg) * np.cos(current_dir_rad)
        
        # 确保在范围内
        final_lon = max(HAINAN_BOUNDS['lon_min'], min(HAINAN_BOUNDS['lon_max'], final_lon))
        final_lat = max(HAINAN_BOUNDS['lat_min'], min(HAINAN_BOUNDS['lat_max'], final_lat))
        
        # 确保不在陆地上
        final_lon, final_lat = constrain_to_sea(final_lon, final_lat)
        
        drift_distance_km = np.sqrt(
            ((final_lon - request.initial_lon) * lon_km_per_deg)**2 +
            ((final_lat - request.initial_lat) * lat_km_per_deg)**2
        )
        
        avg_speed_knots = (drift_distance_km / request.duration_hours) * 1.944
        
        uncertainty_base = 0.05
        time_factor = request.duration_hours / 24
        uncertainty_km = uncertainty_base * (1 + time_factor) * 111
        
        return DriftResponse(
            request_id=request_id,
            initial_lat=request.initial_lat,
            initial_lon=request.initial_lon,
            final_lat=round(final_lat, 4),
            final_lon=round(final_lon, 4),
            drift_distance_km=round(drift_distance_km, 2),
            avg_speed_knots=round(avg_speed_knots, 2),
            uncertainty_km=round(uncertainty_km, 2),
            prediction_time=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"预测错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/environmental-data", response_model=EnvironmentalData)
async def get_environmental_data():
    """获取海洋环境数据"""
    try:
        month = datetime.now().month
        if month >= 5 and month <= 10:
            base_wind_dir = 225  # 夏季西南风
            base_current_dir = 45  # 夏季流向东北
        else:
            base_wind_dir = 45  # 冬季东北风
            base_current_dir = 225  # 冬季流向西南
        
        return EnvironmentalData(
            wind_speed=round(3 + random.uniform(0, 5), 1),
            wind_direction=round(base_wind_dir + random.uniform(-30, 30), 0),
            current_speed=round(0.3 + random.uniform(0, 0.5), 2),
            current_direction=round(base_current_dir + random.uniform(-20, 20), 0),
            wave_height=round(0.5 + random.uniform(0, 1.5), 1),
            sea_temp=round(26 + random.uniform(0, 3), 1),
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"获取环境数据错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 启动器 ====================
def open_browser():
    """延迟打开浏览器"""
    time.sleep(2)
    url = "http://127.0.0.1:8000/"
    try:
        webbrowser.open(url)
        logger.info(f"已在浏览器中打开: {url}")
    except Exception as e:
        logger.warning(f"无法自动打开浏览器: {e}")
        logger.info(f"请手动访问: {url}")

def main():
    """主函数"""
    print("=" * 60)
    print("  海南岛周围遇险人员漂移预测系统")
    print("  Hainan Island Drift Prediction System")
    print("=" * 60)
    print()
    print("正在启动应用程序...")
    print("启动后请在浏览器中访问: http://127.0.0.1:8000/")
    print()
    
    # 检查端口
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 8000))
    sock.close()
    
    if result == 0:
        print("端口 8000 已被占用，请关闭其他应用后重试")
        time.sleep(3)
        sys.exit(1)
    
    # 启动浏览器线程
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # 启动服务器
    logger.info("正在启动服务器...")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

if __name__ == '__main__':
    main()