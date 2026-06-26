#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 第五步：可视化实现
Visualization Module: Trajectory + Heatmap + Nautical Chart

可视化功能：
1. 漂移轨迹可视化 - 展示粒子轨迹和不确定性
2. 概率热力图 - 展示搜救概率分布
3. 海图叠加 - 在海图上显示轨迹和概率
4. 多图层交互地图 - Folium 交互式地图
5. 统计图表 - 风场、潮流矢量图

地图服务：
- OpenStreetMap (免费)
- Stamen Terrain
- CartoDB Positron
- Google Maps (需API Key)
- 高德/百度地图 (中国区域)
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass

import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DriftVisualizer:
    """
    漂移预测可视化器
    
    支持：
    1. Matplotlib 静态图
    2. Plotly 交互图
    3. Folium 网页地图
    4. GeoPandas 海图
    """
    
    def __init__(self, output_dir: str = "./output"):
        """
        初始化可视化器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 尝试导入可视化库
        self._check_dependencies()
        
        logger.info("可视化器初始化完成")
    
    def _check_dependencies(self):
        """检查依赖库"""
        self.matplotlib_available = False
        self.plotly_available = False
        self.folium_available = False
        self.geopandas_available = False
        
        try:
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            from matplotlib.colors import LinearSegmentedColormap
            self.matplotlib = plt
            self.matplotlib.patches = mpatches
            self.matplotlib.colors = LinearSegmentedColormap
            self.matplotlib_available = True
            logger.info("✅ Matplotlib 可用")
        except ImportError:
            logger.warning("⚠️ Matplotlib 未安装")
        
        try:
            import plotly.express as px
            import plotly.graph_objects as go
            self.plotly_express = px
            self.plotly_graph = go
            self.plotly_available = True
            logger.info("✅ Plotly 可用")
        except ImportError:
            logger.warning("⚠️ Plotly 未安装")
        
        try:
            import folium
            from folium.plugins import HeatMap, AntPath
            self.folium = folium
            self.folium_plugins = {'HeatMap': HeatMap, 'AntPath': AntPath}
            self.folium_available = True
            logger.info("✅ Folium 可用")
        except ImportError:
            logger.warning("⚠️ Folium 未安装")
        
        try:
            import geopandas as gpd
            self.geopandas = gpd
            self.geopandas_available = True
            logger.info("✅ GeoPandas 可用")
        except ImportError:
            logger.warning("⚠️ GeoPandas 未安装")
    
    def plot_trajectory_matplotlib(
        self,
        drift_results: Dict,
        initial_position: Tuple[float, float],
        output_file: Optional[str] = None
    ) -> str:
        """
        使用 Matplotlib 绘制轨迹图
        
        Args:
            drift_results: 漂移仿真结果
            initial_position: 初始位置 (lon, lat)
            output_file: 输出文件路径
        
        Returns:
            str: 输出文件路径
        """
        if not self.matplotlib_available:
            logger.warning("Matplotlib 不可用，跳过此方法")
            return ""
        
        logger.info("绘制 Matplotlib 轨迹图...")
        
        fig, ax = self.matplotlib.pyplot.subplots(figsize=(12, 10))
        
        # 获取轨迹数据
        lons = drift_results['lon']
        lats = drift_results['lat']
        lon_mean = drift_results.get('lon_mean', np.mean(lons, axis=0))
        lat_mean = drift_results.get('lat_mean', np.mean(lats, axis=0))
        lon_std = drift_results.get('lon_std', np.std(lons, axis=0))
        lat_std = drift_results.get('lat_std', np.std(lats, axis=0))
        times = drift_results.get('time', None)
        
        # 绘制粒子轨迹（样本）
        n_sample = min(100, lons.shape[0])
        for i in range(0, lons.shape[0], lons.shape[0] // n_sample):
            ax.plot(lons[i, :], lats[i, :], 
                    alpha=0.2, linewidth=0.5, color='blue')
        
        # 绘制平均轨迹
        ax.plot(lon_mean, lat_mean, 
                linewidth=3, color='red', label='Mean Trajectory', zorder=10)
        
        # 绘制不确定性带
        ax.fill_between(
            lon_mean,
            lat_mean - lat_std * 2,
            lat_mean + lat_std * 2,
            alpha=0.3, color='orange', label='±2σ Uncertainty'
        )
        
        # 绘制初始位置
        ax.scatter(initial_position[0], initial_position[1],
                  s=200, c='green', marker='*', zorder=15,
                  label='Initial Position')
        
        # 绘制最终位置
        final_lon = drift_results.get('final_lon_mean', lon_mean[-1])
        final_lat = drift_results.get('final_lat_mean', lat_mean[-1])
        ax.scatter(final_lon, final_lat,
                  s=200, c='red', marker='X', zorder=15,
                  label='Predicted Final Position')
        
        # 添加置信椭圆
        from matplotlib.patches import Ellipse
        ellipse = Ellipse(
            (final_lon, final_lat),
            width=lon_std[-1] * 2 * 111 * np.cos(np.radians(final_lat)),
            height=lat_std[-1] * 2 * 111,
            angle=0,
            fill=False,
            edgecolor='red',
            linestyle='--',
            linewidth=2
        )
        ax.add_patch(ellipse)
        
        # 设置地图属性
        ax.set_xlabel('Longitude (°E)', fontsize=12)
        ax.set_ylabel('Latitude (°N)', fontsize=12)
        ax.set_title('Drift Prediction Trajectory\nDistressed Person Search Area', fontsize=14)
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)
        
        # 设置等比例
        ax.set_aspect('equal', adjustable='box')
        
        # 添加比例尺说明
        ax.text(0.02, 0.02, 
                f'Predicted distance: {drift_results.get("drift_distance_km", 0):.1f} km\n'
                f'Uncertainty (95%): {lon_std[-1]*111*2:.1f} km × {lat_std[-1]*111*2:.1f} km',
                transform=ax.transAxes, fontsize=10,
                verticalalignment='bottom',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        self.matplotlib.pyplot.tight_layout()
        
        # 保存
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = self.output_dir / f"trajectory_{timestamp}.png"
        
        fig.savefig(output_file, dpi=300, bbox_inches='tight')
        self.matplotlib.pyplot.close(fig)
        
        logger.info(f"轨迹图已保存: {output_file}")
        return str(output_file)
    
    def plot_heatmap_plotly(
        self,
        drift_results: Dict,
        probability_data: Tuple[np.ndarray, np.ndarray, np.ndarray],
        output_file: Optional[str] = None
    ) -> str:
        """
        使用 Plotly 绘制概率热力图
        
        Args:
            drift_results: 漂移仿真结果
            probability_data: 概率分布数据 (lons, lats, probs)
            output_file: 输出文件路径
        
        Returns:
            str: 输出文件路径
        """
        if not self.plotly_available:
            logger.warning("Plotly 不可用，跳过此方法")
            return ""
        
        logger.info("绘制 Plotly 热力图...")
        
        lons, lats, probs = probability_data
        
        # 创建图形
        fig = self.plotly_graph.Figure()
        
        # 概率热力图
        fig.add_trace(self.plotly_graph.Heatmap(
            x=lons,
            y=lats,
            z=probs,
            colorscale='Hot',
            opacity=0.7,
            colorbar=dict(title='Probability')
        ))
        
        # 添加轨迹
        lon_mean = drift_results.get('lon_mean', np.mean(drift_results['lon'], axis=0))
        lat_mean = drift_results.get('lat_mean', np.mean(drift_results['lat'], axis=0))
        
        fig.add_trace(self.plotly_graph.Scatter(
            x=lon_mean,
            y=lat_mean,
            mode='lines+markers',
            name='Mean Trajectory',
            line=dict(color='cyan', width=3),
            marker=dict(size=8, color='cyan')
        ))
        
        # 添加初始和最终位置
        initial_lon = drift_results.get('lon', np.array([[drift_results['lon'][0, 0]]]))[0, 0]
        initial_lat = drift_results.get('lat', np.array([[drift_results['lat'][0, 0]]]))[0, 0]
        
        fig.add_trace(self.plotly_graph.Scatter(
            x=[initial_lon, lon_mean[-1]],
            y=[initial_lat, lat_mean[-1]],
            mode='markers',
            name='Positions',
            marker=dict(
                size=[15, 15],
                color=['green', 'red'],
                symbol=['star', 'x']
            )
        ))
        
        # 设置布局
        fig.update_layout(
            title='Drift Prediction Probability Heatmap',
            xaxis_title='Longitude (°E)',
            yaxis_title='Latitude (°N)',
            width=1000,
            height=800
        )
        
        # 保存
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = self.output_dir / f"heatmap_{timestamp}.html"
        
        fig.write_html(output_file)
        
        logger.info(f"热力图已保存: {output_file}")
        return str(output_file)
    
    def create_folium_map(
        self,
        drift_results: Dict,
        initial_position: Tuple[float, float],
        search_area: Dict,
        probability_data: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None,
        output_file: Optional[str] = None
    ) -> str:
        """
        创建 Folium 交互式网页地图
        
        Args:
            drift_results: 漂移仿真结果
            initial_position: 初始位置 (lon, lat)
            search_area: 搜索区域数据
            probability_data: 概率分布数据
            output_file: 输出文件路径
        
        Returns:
            str: 输出文件路径
        """
        if not self.folium_available:
            logger.warning("Folium 不可用，跳过此方法")
            return ""
        
        logger.info("创建 Folium 交互地图...")
        
        # 计算中心点
        center_lon = (initial_position[0] + drift_results.get('final_lon_mean', initial_position[0])) / 2
        center_lat = (initial_position[1] + drift_results.get('final_lat_mean', initial_position[1])) / 2
        
        # 创建地图
        m = self.folium.Map(
            location=[center_lat, center_lon],
            zoom_start=8,
            tiles='OpenStreetMap'
        )
        
        # 添加可选底图
        self.folium.TileLayer('cartodbpositron', name='CartoDB Positron').add_to(m)
        self.folium.TileLayer('Stamen Terrain', name='Terrain').add_to(m)
        
        # 1. 添加热力图（如果可用）
        if probability_data is not None:
            lons, lats, probs = probability_data
            # 转换为 [lat, lon, weight] 格式
            heat_data = []
            for i in range(len(lats)):
                for j in range(len(lons)):
                    if probs[i, j] > 0.001:
                        heat_data.append([lats[i], lons[j], probs[i, j]])
            
            if heat_data:
                HeatMap = self.folium_plugins['HeatMap']
                HeatMap(heat_data, radius=15, blur=10, name='Probability Heatmap').add_to(m)
        
        # 2. 绘制轨迹
        lon_mean = drift_results.get('lon_mean', np.mean(drift_results['lon'], axis=0))
        lat_mean = drift_results.get('lat_mean', np.mean(drift_results['lat'], axis=0))
        
        # 使用 AntPath 显示动态轨迹
        AntPath = self.folium_plugins['AntPath']
        trajectory_points = [[lat, lon] for lon, lat in zip(lon_mean, lat_mean)]
        AntPath(
            locations=trajectory_points,
            color='blue',
            weight=4,
            opacity=0.8,
            dash_array=[10, 20],
            name='Mean Trajectory'
        ).add_to(m)
        
        # 普通轨迹线
        self.folium.PolyLine(
            locations=trajectory_points,
            color='blue',
            weight=3,
            opacity=0.7,
            name='Trajectory Line'
        ).add_to(m)
        
        # 3. 添加不确定性圆
        final_lon = drift_results.get('final_lon_mean', lon_mean[-1])
        final_lat = drift_results.get('final_lat_mean', lat_mean[-1])
        
        # 添加多个同心圆表示不确定性
        for sigma, color, alpha in [(1, 'green', 0.3), (2, 'orange', 0.2), (3, 'red', 0.1)]:
            radius_deg = drift_results.get('final_lon_std', 0.1) * sigma
            radius_m = radius_deg * 111000 * np.cos(np.radians(final_lat))
            
            self.folium.Circle(
                location=[final_lat, final_lon],
                radius=radius_m,
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=alpha,
                weight=2,
                popup=f'{sigma}σ radius: {radius_m/1000:.1f} km'
            ).add_to(m)
        
        # 4. 添加标记点
        # 初始位置
        self.folium.Marker(
            location=[initial_position[1], initial_position[0]],
            popup='<b>Initial Position</b><br>Time: Unknown',
            icon=self.folium.Icon(color='green', icon='play', prefix='fa')
        ).add_to(m)
        
        # 预测最终位置
        self.folium.Marker(
            location=[final_lat, final_lon],
            popup=f'<b>Predicted Position</b><br>Distance: {drift_results.get("drift_distance_km", 0):.1f} km',
            icon=self.folium.Icon(color='red', icon='crosshairs', prefix='fa')
        ).add_to(m)
        
        # 5. 添加图例
        legend_html = '''
        <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; 
                    background-color: white; padding: 10px; border-radius: 5px;
                    border: 2px solid gray; font-size: 12px;">
            <b>Legend</b><br>
            <i style="background: green; width: 12px; height: 12px; display: inline-block;"></i> Initial Position<br>
            <i style="background: red; width: 12px; height: 12px; display: inline-block;"></i> Predicted Position<br>
            <i style="background: blue; width: 20px; height: 3px; display: inline-block;"></i> Trajectory<br>
            <div style="background: linear-gradient(to right, orange, red); width: 40px; height: 12px; display: inline-block; vertical-align: middle;"></div> Probability
        </div>
        '''
        m.get_root().html.add_child(self.folium.Element(legend_html))
        
        # 6. 添加比例尺
        self.folium.plugins.MeasureControl(position='bottomleft').add_to(m)
        
        # 7. 添加全屏按钮
        self.folium.plugins.Fullscreen().add_to(m)
        
        # 8. 添加图层控制
        self.folium.LayerControl().add_to(m)
        
        # 保存
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = self.output_dir / f"map_{timestamp}.html"
        
        m.save(str(output_file))
        
        logger.info(f"Folium 地图已保存: {output_file}")
        return str(output_file)
    
    def create_search_report(
        self,
        drift_results: Dict,
        initial_position: Tuple[float, float],
        search_area: Dict,
        env_conditions: Dict,
        output_file: Optional[str] = None
    ) -> str:
        """
        生成搜救报告（包含所有可视化）
        
        Args:
            drift_results: 漂移仿真结果
            initial_position: 初始位置
            search_area: 搜索区域
            env_conditions: 环境条件
            output_file: 输出文件路径
        
        Returns:
            str: 输出文件路径
        """
        logger.info("生成搜救报告...")
        
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = self.output_dir / f"report_{timestamp}.html"
        
        # 生成HTML报告
        html_content = self._generate_html_report(
            drift_results, initial_position, search_area, env_conditions
        )
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"报告已保存: {output_file}")
        return str(output_file)
    
    def _generate_html_report(
        self,
        drift_results: Dict,
        initial_position: Tuple[float, float],
        search_area: Dict,
        env_conditions: Dict
    ) -> str:
        """生成HTML报告"""
        
        final_lon = drift_results.get('final_lon_mean', 0)
        final_lat = drift_results.get('final_lat_mean', 0)
        distance_km = drift_results.get('drift_distance_km', 0)
        speed_knots = drift_results.get('avg_speed_knots', 0)
        
        html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>遇险人员漂移预测报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        .alert {{ background: #e74c3c; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .info-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; margin: 20px 0; }}
        .info-box {{ background: #ecf0f1; padding: 15px; border-radius: 5px; }}
        .info-box h3 {{ margin-top: 0; color: #2980b9; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #3498db; color: white; }}
        .map-container {{ height: 500px; margin: 20px 0; border-radius: 10px; overflow: hidden; }}
        .footer {{ text-align: center; color: #7f8c8d; margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚢 遇险人员漂移预测报告</h1>
        <div class="alert">⚠️ 搜救行动建议 - 请立即行动</div>
        
        <div class="info-grid">
            <div class="info-box">
                <h3>📍 初始位置</h3>
                <p>经度: {initial_position[0]:.4f}°E</p>
                <p>纬度: {initial_position[1]:.4f}°N</p>
            </div>
            <div class="info-box">
                <h3>🎯 预测位置 (95%置信)</h3>
                <p>经度: {final_lon:.4f}°E</p>
                <p>纬度: {final_lat:.4f}°N</p>
            </div>
            <div class="info-box">
                <h3>📏 漂移距离</h3>
                <p>{distance_km:.2f} 公里</p>
                <p>速度: {speed_knots:.2f} 节</p>
            </div>
            <div class="info-box">
                <h3>🗺️ 搜索区域</h3>
                <p>面积: {search_area.get('area_km2', 0):.1f} 平方公里</p>
                <p>半径: {search_area.get('radius_km', 0):.1f} 公里</p>
            </div>
        </div>
        
        <h2>🌊 环境条件</h2>
        <table>
            <tr><th>参数</th><th>数值</th></tr>
            <tr><td>风速</td><td>{env_conditions.get('wind_speed', 'N/A')} m/s</td></tr>
            <tr><td>风向</td><td>{env_conditions.get('wind_dir', 'N/A')}°</td></tr>
            <tr><td>流速</td><td>{env_conditions.get('current_speed', 'N/A')} m/s</td></tr>
            <tr><td>流向</td><td>{env_conditions.get('current_dir', 'N/A')}°</td></tr>
            <tr><td>浪高</td><td>{env_conditions.get('wave_height', 'N/A')} m</td></tr>
            <tr><td>水温</td><td>{env_conditions.get('water_temp', 'N/A')} °C</td></tr>
        </table>
        
        <h2>🗺️ 轨迹地图</h2>
        <div class="map-container">
            <iframe src="map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html" width="100%" height="100%" frameborder="0"></iframe>
        </div>
        
        <div class="footer">
            <p>报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>漂移预测 AI 系统 | Drift Prediction AI System</p>
        </div>
    </div>
</body>
</html>
"""
        return html


def create_demo_visualization():
    """创建演示可视化"""
    print("\n" + "="*60)
    print("创建演示可视化")
    print("="*60)
    
    # 模拟数据
    num_particles = 500
    num_steps = 24
    
    np.random.seed(42)
    
    # 初始位置
    initial_lon, initial_lat = 122.5, 28.0
    
    # 生成轨迹
    lons = np.zeros((num_particles, num_steps + 1))
    lats = np.zeros((num_particles, num_steps + 1))
    lons[:, 0] = initial_lon
    lats[:, 0] = initial_lat
    
    # 漂移参数
    drift_u = 0.02  # 经度方向
    drift_v = -0.01  # 纬度方向
    diffusion = 0.005
    
    for t in range(num_steps):
        lons[:, t+1] = lons[:, t] + drift_u + np.random.normal(0, diffusion, num_particles)
        lats[:, t+1] = lats[:, t] + drift_v + np.random.normal(0, diffusion, num_particles)
    
    # 结果
    results = {
        'lon': lons,
        'lat': lats,
        'lon_mean': np.mean(lons, axis=0),
        'lat_mean': np.mean(lats, axis=0),
        'lon_std': np.std(lons, axis=0),
        'lat_std': np.std(lats, axis=0),
        'final_lon_mean': np.mean(lons[:, -1]),
        'final_lat_mean': np.mean(lats[:, -1]),
        'final_lon_std': np.std(lons[:, -1]),
        'final_lat_std': np.std(lats[:, -1]),
        'drift_distance_km': 50.0,
        'avg_speed_knots': 2.0,
        'time': [datetime.now() + timedelta(hours=i) for i in range(num_steps + 1)]
    }
    
    # 搜索区域
    search_area = {
        'center': (results['final_lon_mean'], results['final_lat_mean']),
        'radius_km': 30.0,
        'area_km2': np.pi * 30**2,
        'confidence': 0.95
    }
    
    # 环境条件
    env_conditions = {
        'wind_speed': 8.5,
        'wind_dir': 225,
        'current_speed': 0.7,
        'current_dir': 180,
        'wave_height': 2.5,
        'water_temp': 22
    }
    
    # 创建可视化器
    visualizer = DriftVisualizer(output_dir="./output")
    
    # 生成各种可视化
    output_files = []
    
    # 1. Matplotlib 轨迹图
    if visualizer.matplotlib_available:
        output = visualizer.plot_trajectory_matplotlib(
            results, (initial_lon, initial_lat)
        )
        if output:
            output_files.append(output)
    
    # 2. Plotly 热力图
    if visualizer.plotly_available:
        # 生成概率数据
        lons_prob = np.linspace(initial_lon - 1, results['final_lon_mean'] + 1, 50)
        lats_prob = np.linspace(initial_lat - 1, results['final_lat_mean'] + 1, 50)
        probs = np.zeros((50, 50))
        for i in range(50):
            for j in range(50):
                dist = np.sqrt(
                    ((lons_prob[j] - results['final_lon_mean']) / results['final_lon_std'])**2 +
                    ((lats_prob[i] - results['final_lat_mean']) / results['final_lat_std'])**2
                )
                probs[i, j] = np.exp(-dist**2 / 2)
        probs = probs / np.sum(probs)
        
        output = visualizer.plot_heatmap_plotly(
            results, (lons_prob, lats_prob, probs)
        )
        if output:
            output_files.append(output)
    
    # 3. Folium 交互地图
    if visualizer.folium_available:
        output = visualizer.create_folium_map(
            results, (initial_lon, initial_lat), search_area,
            (lons_prob, lats_prob, probs) if visualizer.plotly_available else None
        )
        if output:
            output_files.append(output)
    
    # 4. 生成报告
    output = visualizer.create_search_report(
        results, (initial_lon, initial_lat), search_area, env_conditions
    )
    output_files.append(output)
    
    print("\n生成的可视化文件:")
    for f in output_files:
        print(f"  📄 {f}")
    
    return output_files


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🗺️ 漂移预测可视化模块 - 测试                              ║
    ║     Drift Visualization Module - Test                        ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    files = create_demo_visualization()
    
    print("\n" + "="*60)
    print("✅ 可视化模块测试完成!")
    print("="*60)
    print(f"\n已生成 {len(files)} 个可视化文件")
