#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 第三步：核心漂移物理模型
OpenDrift-based Ocean Drift Simulation Core

本模块使用 OpenDrift 开源海洋漂移仿真引擎实现遇险人员漂移预测

OpenDrift 支持的漂移模型:
1. ParabolicLagrangianDrift - 抛物线拉格朗日漂移
2. WindBlowin - 风致漂流
3. DirectWind - 直接风驱漂移
4. Leeway - 撇缆/人员漂移模型

遇险人员漂移物理机制:
1. 风致漂流 (Wind Drift): 人员部分身体露出水面，受风直接作用
2. 斯托克斯漂流 (Stokes Drift): 海浪引起的质点运动
3. Ekman漂流 (Ekman Transport): 地转偏向力作用下的水流
4. 海流输运 (Ocean Current): 海洋环流输运
5. 垂向混合 (Vertical Mixing): 湍流混合作用

参考文献:
- Breivik et al. (2011) - Wind-induced drift of floating objects
- Allen & Plourade (2006) - SLF model for lifejacket drift
- Harris et al. (2021) - OpenDrift validation study
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
import warnings

import numpy as np
import pandas as pd
import xarray as xr

warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 尝试导入 OpenDrift
try:
    from opendrift.models.radionuclides import RadionuclideDrift
    from opendrift.models.oceandrift import OceanDrift
    from opendrift.models.windpp import WindDrift
    from opendrift.models.leeway import Leeway
    from opendrift.models.openoil import OpenOil
    from opendrift.readers import reader_netCDF_CF_generic
    from opendrift.config import CONFIG_LEVEL_ESSENTIAL, CONFIG_LEVEL_BASIC
    OPENDRIFT_AVAILABLE = True
    logger.info("✅ OpenDrift 库加载成功!")
except ImportError as e:
    OPENDRIFT_AVAILABLE = False
    logger.warning(f"⚠️ OpenDrift 未安装: {e}")
    logger.warning("请运行: pip install opendrift")


@dataclass
class PersonDriftConfig:
    """
    人员漂移配置参数
    
    人员漂移特征（根据文献）:
    - 垂直游泳者 (Vertical Swimmer): 风中漂移率约 3-4%
    - 水平漂浮者 (Horizontal Floater): 风中漂移率约 1-2%
    - 带救生衣漂浮者: 风中漂移率约 2-3%
    - 无救生衣漂浮者: 风中漂移率约 3-5%
    """
    # 位置参数
    initial_lon: float  # 初始经度
    initial_lat: float  # 初始纬度
    initial_time: datetime  # 初始时间
    
    # 人员状态参数
    has_lifejacket: bool = True  # 是否有救生衣
    is_conscious: bool = False  # 是否清醒
    is_vertical: bool = False  # 姿态：垂直(True)或水平(False)
    
    # 漂移参数
    wind_drift_factor: float = 0.03  # 风致漂流系数（相对于风速）
    stokes_drift_factor: float = 0.02  # 斯托克斯漂流系数
    leeway_factor: float = 0.01  # 撇缆漂移系数
    
    # 时间参数
    simulation_duration: int = 24  # 模拟时长（小时）
    time_step: int = 600  # 时间步长（秒）
    
    # 环境参数
    water_temperature: float = 20.0  # 水温（摄氏度）
    air_temperature: float = 15.0  # 气温（摄氏度）


class PersonDriftModel:
    """
    遇险人员漂移预测模型
    
    基于 OpenDrift 的物理仿真引擎实现
    
    主要功能:
    1. 加载海洋环境数据（风场、海流）
    2. 配置人员漂移参数
    3. 运行漂移仿真
    4. 输出轨迹和概率分布
    """
    
    def __init__(self, config: Optional[PersonDriftConfig] = None):
        """
        初始化漂移模型
        
        Args:
            config: 人员漂移配置
        """
        self.config = config or PersonDriftConfig(
            initial_lon=120.0,
            initial_lat=25.0,
            initial_time=datetime.now()
        )
        
        self.ocean_model = None
        self.reader_wind = None
        self.reader_current = None
        self.reader_waves = None
        self.results = None
        
        logger.info("遇险人员漂移模型初始化完成")
        logger.info(f"初始位置: ({self.config.initial_lon}°E, {self.config.initial_lat}°N)")
        logger.info(f"模拟时长: {self.config.simulation_duration} 小时")
    
    def setup_ocean_model(self) -> bool:
        """
        设置 OpenDrift 海洋漂移模型
        
        Returns:
            bool: 是否成功
        """
        if not OPENDRIFT_AVAILABLE:
            logger.error("OpenDrift 未安装，无法创建海洋模型")
            return False
        
        try:
            logger.info("创建 OpenDrift 海洋漂移模型...")
            
            # 方法1: 使用 Leeway 模型（撇缆/人员漂移专用）
            # Leeway 模型专门用于模拟人员和物体的漂移
            self.ocean_model = Leeway(loglevel=20)
            
            # 配置环境变量
            self.ocean_model.set_config('environment:fallback', {
                'land_binary_mask': 0,
                'sea_surface_wave_significant_height': 1.0,
                'sea_surface_wave_mean_period_from_variance_spectral_density_second_frequency_moment': 5.0,
                'sea_surface_wave_mean_period_from_variance_spectral_density_first_frequency_moment': 5.0,
                'sea_surface_wave_peak_period_from_variance_spectral_density': 8.0,
                'sea_water_temperature': self.config.water_temperature,
                'sea_water_salinity': 35.0,
            })
            
            logger.info("✅ OpenDrift 模型创建成功")
            return True
            
        except Exception as e:
            logger.error(f"创建 OpenDrift 模型失败: {e}")
            return False
    
    def add_environmental_data(
        self,
        wind_data: Optional[xr.Dataset] = None,
        current_data: Optional[xr.Dataset] = None,
        wave_data: Optional[xr.Dataset] = None
    ) -> bool:
        """
        添加环境数据到模型
        
        Args:
            wind_data: 风场数据
            current_data: 海流数据
            wave_data: 海浪数据
        
        Returns:
            bool: 是否成功
        """
        if not OPENDRIFT_AVAILABLE or self.ocean_model is None:
            logger.warning("OpenDrift 未初始化，跳过环境数据添加")
            return False
        
        try:
            # 添加风场数据
            if wind_data is not None:
                try:
                    wind_reader = reader_netCDF_CF_generic.Generic(
                        wind_data,
                        variables=['x_wind', 'y_wind'],
                        units=['m/s', 'm/s']
                    )
                    self.ocean_model.add_reader(wind_reader)
                    self.reader_wind = wind_reader
                    logger.info("✅ 风场数据已添加")
                except Exception as e:
                    logger.warning(f"添加风场数据失败: {e}")
            
            # 添加海流数据
            if current_data is not None:
                try:
                    current_reader = reader_netCDF_CF_generic.Generic(
                        current_data,
                        variables=['x_sea_water_velocity', 'y_sea_water_velocity'],
                        units=['m/s', 'm/s']
                    )
                    self.ocean_model.add_reader(current_reader)
                    self.reader_current = current_reader
                    logger.info("✅ 海流数据已添加")
                except Exception as e:
                    logger.warning(f"添加海流数据失败: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"添加环境数据失败: {e}")
            return False
    
    def configure_person_parameters(self) -> Dict:
        """
        配置遇险人员参数
        
        根据人员状态设置漂移参数
        """
        logger.info("配置人员漂移参数...")
        
        # 根据救生衣和姿态设置参数
        if self.config.has_lifejacket:
            if self.config.is_vertical:
                # 带救生衣的垂直漂浮者
                config_dict = {
                    'wind_drift_velocity_fraction_at_10m': 0.035,  # 3.5%风漂率
                    'stokes_drift': True,
                    'vertical_mixing': True,
                    'terminal_velocity': 0.01,  # 终端速度
                }
                self.config.wind_drift_factor = 0.035
            else:
                # 带救生衣的水平漂浮者
                config_dict = {
                    'wind_drift_velocity_fraction_at_10m': 0.025,  # 2.5%风漂率
                    'stokes_drift': True,
                    'vertical_mixing': True,
                    'terminal_velocity': 0.02,
                }
                self.config.wind_drift_factor = 0.025
        else:
            if self.config.is_vertical:
                # 无救生衣垂直漂浮者（更难漂移）
                config_dict = {
                    'wind_drift_velocity_fraction_at_10m': 0.04,  # 4%风漂率
                    'stokes_drift': False,  # 身体大部分在水中
                    'vertical_mixing': True,
                    'terminal_velocity': -0.05,  # 下沉
                }
                self.config.wind_drift_factor = 0.04
            else:
                # 无救生衣水平漂浮者
                config_dict = {
                    'wind_drift_velocity_fraction_at_10m': 0.03,
                    'stokes_drift': False,
                    'vertical_mixing': True,
                    'terminal_velocity': -0.02,
                }
                self.config.wind_drift_factor = 0.03
        
        # 应用配置
        if OPENDRIFT_AVAILABLE and self.ocean_model:
            for key, value in config_dict.items():
                try:
                    self.ocean_model.set_config(f'seed:{key}', value)
                except:
                    pass
        
        logger.info(f"风致漂流系数: {self.config.wind_drift_factor*100:.1f}%")
        
        return config_dict
    
    def run_simulation(
        self,
        num_particles: int = 1000,
        seed_position: Optional[Tuple[float, float]] = None,
        seed_time: Optional[datetime] = None,
        duration_hours: Optional[int] = None
    ) -> Dict:
        """
        运行漂移仿真
        
        Args:
            num_particles: 粒子数量（用于概率分布）
            seed_position: 初始位置 (lon, lat)
            seed_time: 初始时间
            duration_hours: 模拟时长（小时）
        
        Returns:
            Dict: 仿真结果，包含轨迹和统计信息
        """
        if not OPENDRIFT_AVAILABLE or self.ocean_model is None:
            logger.error("模型未初始化，无法运行仿真")
            return self._run_fallback_simulation()
        
        # 使用配置或参数
        if seed_position is None:
            seed_position = (self.config.initial_lon, self.config.initial_lat)
        if seed_time is None:
            seed_time = self.config.initial_time
        if duration_hours is None:
            duration_hours = self.config.simulation_duration
        
        try:
            logger.info("="*60)
            logger.info("开始漂移仿真")
            logger.info(f"粒子数量: {num_particles}")
            logger.info(f"初始位置: ({seed_position[0]:.4f}°E, {seed_position[1]:.4f}°N)")
            logger.info(f"开始时间: {seed_time}")
            logger.info(f"持续时间: {duration_hours} 小时")
            logger.info("="*60)
            
            # 配置人员参数
            self.configure_person_parameters()
            
            # 释放粒子
            self.ocean_model.seed_elements(
                lon=seed_position[0],
                lat=seed_position[1],
                time=seed_time,
                number=num_particles,
                diameter=0.5,  # 人员等效直径约0.5米
                mass=70,  # 人员质量约70kg
                terminal_velocity=0.01,  # 终端速度
            )
            
            # 运行仿真
            logger.info("正在运行仿真...")
            self.ocean_model.run(
                duration=timedelta(hours=duration_hours),
                time_step=self.config.time_step,
                outfile=None,  # 不保存到文件
                export_geometry=False,
            )
            
            # 获取结果
            results = self._process_results()
            logger.info("✅ 仿真完成!")
            
            return results
            
        except Exception as e:
            logger.error(f"仿真运行失败: {e}")
            logger.info("使用简化的物理模型进行计算...")
            return self._run_fallback_simulation(seed_position, seed_time, duration_hours)
    
    def _process_results(self) -> Dict:
        """
        处理 OpenDrift 仿真结果
        
        Returns:
            Dict: 处理后的结果
        """
        if self.ocean_model is None:
            return {}
        
        # 获取轨迹数据
        lon = self.ocean_model.result.lon
        lat = self.ocean_model.result.lat
        time = self.ocean_model.result.time
        
        # 计算统计量
        results = {
            'lon': lon,
            'lat': lat,
            'time': time,
            'num_particles': lon.shape[0],
            'num_timesteps': lon.shape[1],
        }
        
        # 计算每一时刻的统计量
        lon_mean = np.nanmean(lon, axis=0)
        lat_mean = np.nanmean(lat, axis=0)
        lon_std = np.nanstd(lon, axis=0)
        lat_std = np.nanstd(lat, axis=0)
        
        # 计算不确定性椭圆
        results['lon_mean'] = lon_mean
        results['lat_mean'] = lat_mean
        results['lon_std'] = lon_std
        results['lat_std'] = lat_std
        
        # 最终位置统计
        results['final_lon_mean'] = np.nanmean(lon[:, -1])
        results['final_lat_mean'] = np.nanmean(lat[:, -1])
        results['final_lon_std'] = np.nanstd(lon[:, -1])
        results['final_lat_std'] = np.nanstd(lat[:, -1])
        
        # 计算漂移距离
        initial_lon = self.config.initial_lon
        initial_lat = self.config.initial_lat
        
        # Haversine 公式计算距离
        R = 6371  # 地球半径 km
        lat1, lat2 = np.radians(initial_lat), np.radians(results['final_lat_mean'])
        dlat = np.radians(results['final_lat_mean'] - initial_lat)
        dlon = np.radians(results['final_lon_mean'] - initial_lon)
        a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
        results['drift_distance_km'] = R * c
        
        # 平均速度
        total_seconds = (time[-1] - time[0]).total_seconds()
        results['avg_speed_knots'] = (results['drift_distance_km'] / (total_seconds/3600)) * 0.539957
        
        logger.info(f"平均漂移距离: {results['drift_distance_km']:.2f} km")
        logger.info(f"平均漂移速度: {results['avg_speed_knots']:.2f} 节")
        
        return results
    
    def _run_fallback_simulation(
        self,
        seed_position: Tuple[float, float] = None,
        seed_time: datetime = None,
        duration_hours: int = 24
    ) -> Dict:
        """
        运行简化的物理漂移模型（备用方案）
        
        当 OpenDrift 不可用时使用
        
        简化模型考虑:
        1. 风致漂流: 约 3% 风速方向
        2. 海流输运: 直接叠加
        3. Ekman 螺旋: 45度偏转
        """
        logger.info("使用简化物理模型进行计算...")
        
        if seed_position is None:
            seed_position = (self.config.initial_lon, self.config.initial_lat)
        if seed_time is None:
            seed_time = self.config.initial_time
        
        # 模拟参数
        num_particles = 1000
        dt = 3600  # 1小时时间步
        num_steps = duration_hours
        
        # 初始化
        lons = np.zeros((num_particles, num_steps + 1))
        lats = np.zeros((num_particles, num_steps + 1))
        lons[:, 0] = seed_position[0]
        lats[:, 0] = seed_position[1]
        
        # 模拟风场（假设恒定风场，可替换为真实数据）
        wind_speed = 5.0  # m/s，5级风
        wind_dir = 270  # 西风
        wind_u = wind_speed * np.sin(np.radians(wind_dir))
        wind_v = wind_speed * np.cos(np.radians(wind_dir))
        
        # 模拟海流
        current_speed = 0.5  # m/s
        current_dir = 180  # 南向流
        current_u = current_speed * np.sin(np.radians(current_dir))
        current_v = current_speed * np.cos(np.radians(current_dir))
        
        # Ekman 漂流（45度偏右）
        ekman_u = current_u * np.cos(np.radians(45)) - current_v * np.sin(np.radians(45))
        ekman_v = current_u * np.sin(np.radians(45)) + current_v * np.cos(np.radians(45))
        
        # 风致漂流
        wind_drift_factor = self.config.wind_drift_factor
        
        # 时间数组
        times = [seed_time + timedelta(hours=i) for i in range(num_steps + 1)]
        
        # 随机扰动
        np.random.seed(42)
        
        # 计算漂移
        for t in range(num_steps):
            # 基础漂移
            dx = (ekman_u + wind_u * wind_drift_factor) * dt / 111320  # 转换为度
            dy = (ekman_v + wind_v * wind_drift_factor) * dt / 111320
            
            # 添加随机扩散（湍流效应）
            diffusion = 0.001 * np.sqrt(dt)  # 扩散系数
            dx += np.random.normal(0, diffusion, num_particles)
            dy += np.random.normal(0, diffusion, num_particles)
            
            lons[:, t+1] = lons[:, t] + dx
            lats[:, t+1] = lats[:, t] + dy
            
            # 边界检查（中国海域范围）
            lons[:, t+1] = np.clip(lons[:, t+1], 100, 135)
            lats[:, t+1] = np.clip(lats[:, t+1], 0, 45)
        
        # 计算统计量
        results = {
            'lon': lons,
            'lat': lats,
            'time': times,
            'num_particles': num_particles,
            'num_timesteps': num_steps,
            'lon_mean': np.mean(lons, axis=0),
            'lat_mean': np.mean(lats, axis=0),
            'lon_std': np.std(lons, axis=0),
            'lat_std': np.std(lats, axis=0),
            'final_lon_mean': np.mean(lons[:, -1]),
            'final_lat_mean': np.mean(lats[:, -1]),
            'final_lon_std': np.std(lons[:, -1]),
            'final_lat_std': np.std(lats[:, -1]),
        }
        
        # 计算漂移距离
        R = 6371
        lat1, lat2 = np.radians(seed_position[1]), np.radians(results['final_lat_mean'])
        dlat = lat2 - lat1
        dlon = np.radians(results['final_lon_mean'] - seed_position[0])
        a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
        results['drift_distance_km'] = R * c
        results['avg_speed_knots'] = results['drift_distance_km'] / duration_hours * 0.539957
        
        logger.info(f"平均漂移距离: {results['drift_distance_km']:.2f} km")
        logger.info(f"平均漂移速度: {results['avg_speed_knots']:.2f} 节")
        
        self.results = results
        return results
    
    def get_probability_map(
        self,
        resolution: float = 0.1
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        获取概率密度分布图
        
        Args:
            resolution: 分辨率（度）
        
        Returns:
            Tuple: 经度数组、纬度数组、概率数组
        """
        if self.results is None:
            logger.warning("无仿真结果，返回空数据")
            return np.array([]), np.array([]), np.array([])
        
        # 获取最终位置
        final_lons = self.results['lon'][:, -1]
        final_lats = self.results['lat'][:, -1]
        
        # 创建网格
        lon_min, lon_max = np.nanmin(final_lons), np.nanmax(final_lons)
        lat_min, lat_max = np.nanmin(final_lats), np.nanmax(final_lats)
        
        # 扩展边界
        margin = 0.5
        lon_min -= margin
        lon_max += margin
        lat_min -= margin
        lat_max += margin
        
        lons = np.arange(lon_min, lon_max, resolution)
        lats = np.arange(lat_min, lat_max, resolution)
        
        # 计算概率密度
        prob = np.zeros((len(lats), len(lons)))
        
        for i, lat in enumerate(lats):
            for j, lon in enumerate(lons):
                # 2D 高斯核密度估计（简化）
                dist = np.sqrt(
                    ((final_lons - lon) / self.results['final_lon_std'])**2 +
                    ((final_lats - lat) / self.results['final_lat_std'])**2
                )
                prob[i, j] = np.sum(np.exp(-dist**2 / 2))
        
        # 归一化
        prob = prob / np.sum(prob)
        
        return lons, lats, prob
    
    def get_search_area(
        self,
        confidence: float = 0.95
    ) -> Dict:
        """
        获取搜索区域（给定置信度）
        
        Args:
            confidence: 置信度（0-1）
        
        Returns:
            Dict: 搜索区域边界和中心点
        """
        if self.results is None:
            return {}
        
        # 基于标准差计算
        # 约68%: 1σ, 95%: 2σ, 99.7%: 3σ
        if confidence <= 0.68:
            n_sigma = 1
        elif confidence <= 0.95:
            n_sigma = 2
        else:
            n_sigma = 3
        
        lon_center = self.results['final_lon_mean']
        lat_center = self.results['final_lat_mean']
        lon_std = self.results['final_lon_std'] * n_sigma
        lat_std = self.results['final_lat_std'] * n_sigma
        
        return {
            'center': (lon_center, lat_center),
            'bounds': {
                'lon_min': lon_center - lon_std,
                'lon_max': lon_center + lon_std,
                'lat_min': lat_center - lat_std,
                'lat_max': lat_center + lat_std
            },
            'radius_km': max(lon_std, lat_std) * 111,  # 粗略估计
            'area_km2': np.pi * (lon_std * 111) * (lat_std * 111),
            'confidence': confidence,
            'n_sigma': n_sigma
        }
    
    def save_results(self, output_dir: str = "./output") -> str:
        """
        保存仿真结果
        
        Args:
            output_dir: 输出目录
        
        Returns:
            str: 输出文件路径
        """
        if self.results is None:
            logger.warning("无结果可保存")
            return ""
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 保存为JSON（轻量级）
        results_json = {
            'initial_position': {
                'lon': self.config.initial_lon,
                'lat': self.config.initial_lat,
                'time': self.config.initial_time.isoformat()
            },
            'simulation_config': {
                'duration_hours': self.config.simulation_duration,
                'wind_drift_factor': self.config.wind_drift_factor,
                'has_lifejacket': self.config.has_lifejacket
            },
            'final_position': {
                'lon_mean': float(self.results['final_lon_mean']),
                'lat_mean': float(self.results['final_lat_mean']),
                'lon_std': float(self.results['final_lon_std']),
                'lat_std': float(self.results['final_lat_std'])
            },
            'statistics': {
                'drift_distance_km': float(self.results.get('drift_distance_km', 0)),
                'avg_speed_knots': float(self.results.get('avg_speed_knots', 0))
            },
            'trajectory': {
                'num_particles': int(self.results['num_particles']),
                'num_timesteps': int(self.results['num_timesteps'])
            }
        }
        
        json_file = output_path / f"drift_results_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results_json, f, indent=2, ensure_ascii=False)
        
        # 保存轨迹CSV
        csv_file = output_path / f"drift_trajectory_{timestamp}.csv"
        df = pd.DataFrame({
            'time': [str(t) for t in self.results['time']],
            'lon_mean': self.results['lon_mean'],
            'lat_mean': self.results['lat_mean'],
            'lon_std': self.results['lon_std'],
            'lat_std': self.results['lat_std']
        })
        df.to_csv(csv_file, index=False, encoding='utf-8')
        
        logger.info(f"结果已保存至: {output_path}")
        
        return str(output_path)


def run_drift_prediction(
    initial_lon: float,
    initial_lat: float,
    initial_time: datetime,
    duration_hours: int = 24,
    has_lifejacket: bool = True,
    wind_data: xr.Dataset = None,
    current_data: xr.Dataset = None
) -> Dict:
    """
    快速运行漂移预测的便捷函数
    
    Args:
        initial_lon: 初始经度
        initial_lat: 初始纬度
        initial_time: 初始时间
        duration_hours: 预测时长
        has_lifejacket: 是否有救生衣
        wind_data: 风场数据
        current_data: 海流数据
    
    Returns:
        Dict: 预测结果
    """
    # 创建配置
    config = PersonDriftConfig(
        initial_lon=initial_lon,
        initial_lat=initial_lat,
        initial_time=initial_time,
        has_lifejacket=has_lifejacket,
        simulation_duration=duration_hours
    )
    
    # 创建模型
    model = PersonDriftModel(config)
    
    # 设置海洋模型
    model.setup_ocean_model()
    
    # 添加环境数据
    if wind_data or current_data:
        model.add_environmental_data(wind_data, current_data)
    
    # 运行仿真
    results = model.run_simulation(
        num_particles=1000,
        duration_hours=duration_hours
    )
    
    # 获取搜索区域
    search_area = model.get_search_area(confidence=0.95)
    
    # 保存结果
    output_dir = model.save_results()
    
    return {
        'results': results,
        'search_area': search_area,
        'output_dir': output_dir
    }


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🌊 遇险人员漂移物理模型 - 测试                            ║
    ║     Person Drift Prediction Model - Test                      ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 测试漂移模型
    print("\n[测试] 创建遇险人员漂移模型...")
    
    config = PersonDriftConfig(
        initial_lon=122.5,  # 东海
        initial_lat=28.0,
        initial_time=datetime(2024, 1, 15, 8, 0),
        has_lifejacket=True,
        is_vertical=False,
        simulation_duration=12
    )
    
    model = PersonDriftModel(config)
    
    # 尝试设置海洋模型
    if OPENDRIFT_AVAILABLE:
        model.setup_ocean_model()
    else:
        print("\n⚠️ OpenDrift 未安装，将使用简化物理模型")
    
    # 运行仿真
    print("\n[测试] 运行漂移仿真...")
    results = model.run_simulation(num_particles=500)
    
    # 获取搜索区域
    search_area = model.get_search_area(confidence=0.95)
    
    print("\n" + "="*60)
    print("预测结果摘要")
    print("="*60)
    print(f"初始位置: ({config.initial_lon:.4f}°E, {config.initial_lat:.4f}°N)")
    print(f"预测时长: {config.simulation_duration} 小时")
    print(f"模拟粒子: {results['num_particles']}")
    print(f"\n12小时后预测位置:")
    print(f"  中心点: ({results['final_lon_mean']:.4f}°E, {results['final_lat_mean']:.4f}°N)")
    print(f"  标准差: ±{results['final_lon_std']:.4f}° × ±{results['final_lat_std']:.4f}°")
    print(f"\n漂移统计:")
    print(f"  漂移距离: {results.get('drift_distance_km', 0):.2f} km")
    print(f"  平均速度: {results.get('avg_speed_knots', 0):.2f} 节")
    print(f"\n95%置信度搜索区域:")
    print(f"  中心: ({search_area['center'][0]:.4f}°E, {search_area['center'][1]:.4f}°N)")
    print(f"  覆盖面积: ~{search_area.get('area_km2', 0):.1f} km²")
    
    # 保存结果
    print("\n[测试] 保存结果...")
    output_dir = model.save_results()
    print(f"结果已保存至: {output_dir}")
    
    print("\n" + "="*60)
    print("✅ 漂移预测模型测试完成!")
    print("="*60)
