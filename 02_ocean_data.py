#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 第二步：海洋环境数据获取
Ocean Environmental Data Acquisition Module

数据来源:
1. COPERNICUS Marine Service - 欧洲哥白尼海洋服务 (免费)
   https://marine.copernicus.eu/
2. NOAA GFS - 美国国家海洋和大气管理局
   https://www.ncdc.noaa.gov/data-access/model-data/model-datasets/global-forcast-system-gfs
3. CMEMS Global Analysis/Forecast - 全球海洋分析和预报
4. HYCOM - 混合坐标海洋模型
   https://www.hycom.org/

支持的海洋变量:
- 海表温度 (SST)
- 海表盐度 (SSS)
- 海流 (u, v)
- 海浪 (波高、周期、方向)
- 风场 (u, v)
- 海洋深度/地形
"""

import os
import json
import warnings
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List, Tuple, Union

import numpy as np
import pandas as pd
import xarray as xr
import requests
from urllib.parse import urlencode
import time

warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OceanDataFetcher:
    """
    海洋环境数据获取器
    支持从多个数据源获取真实海洋气象数据
    """
    
    def __init__(self, data_dir: str = "./data/ocean"):
        """
        初始化数据获取器
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 数据源配置
        self.data_sources = {
            'copernicus': {
                'name': 'COPERNICUS Marine Service',
                'url': 'https://mercator-ocean.eu/api quantitative/',
                'description': '欧洲哥白尼海洋服务',
                'requires_auth': True,
                'free': True
            },
            'noaa_gfs': {
                'name': 'NOAA GFS',
                'url': 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl',
                'description': '美国国家海洋大气管理局风场数据',
                'requires_auth': False,
                'free': True
            },
            'hycom': {
                'name': 'HYCOM',
                'url': 'https://www.hycom.org/data/gofs_9pt3/expt_93pt0',
                'description': '混合坐标海洋模型',
                'requires_auth': False,
                'free': True
            },
            'cmems': {
                'name': 'CMEMS Global Analysis',
                'url': 'https://nrt.cmems-du.eu/thredds/dodsC/',
                'description': '哥白尼全球海洋分析和预报',
                'requires_auth': True,
                'free': True
            }
        }
        
        logger.info(f"海洋数据获取器初始化完成")
        logger.info(f"数据存储目录: {self.data_dir}")
    
    def get_copernicus_credentials(self) -> Tuple[str, str]:
        """
        获取COPERNICUS认证信息
        用户需要前往 https://marine.copernicus.eu/ 注册获取
        
        Returns:
            Tuple[str, str]: 用户名和密码
        """
        # 从环境变量或配置文件读取
        username = os.environ.get('COPERNICUS_USERNAME', '')
        password = os.environ.get('COPERNICUS_PASSWORD', '')
        
        if not username or not password:
            logger.warning("未配置COPERNICUS认证信息，将使用公开数据源")
        
        return username, password
    
    def fetch_noaa_gfs_wind(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        forecast_time: datetime,
        hours_ahead: int = 0,
        data_dir: Optional[str] = None
    ) -> Optional[xr.Dataset]:
        """
        从NOAA GFS获取风场数据
        
        Args:
            lon_min, lat_min: 研究区域西南角
            lon_max, lat_max: 研究区域东北角
            forecast_time: 预报时间
            hours_ahead: 预报时效（0, 6, 12, 18等）
            data_dir: 数据存储目录
        
        Returns:
            xarray.Dataset: 风场数据
        """
        logger.info(f"正在获取NOAA GFS风场数据...")
        logger.info(f"区域: ({lon_min:.2f}, {lat_min:.2f}) - ({lon_max:.2f}, {lat_max:.2f})")
        logger.info(f"时间: {forecast_time}")
        
        try:
            # NOAA GFS 0.25度分辨率数据
            base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
            
            # 构建请求参数
            date_str = forecast_time.strftime('%Y%m%d')
            hour = (forecast_time.hour // 6) * 6  # GFS每6小时一个预报
            
            params = {
                'file': f'gfs.t{hour:02d}z.pgrb2.0p25.f{hours_ahead:03d}',
                'all_lev': '.26',  # 气压层次
                'subregion': '',
                'toplat': lat_max,
                'bottomlat': lat_min,
                'leftlon': lon_min,
                'rightlon': lon_max,
            }
            
            full_url = f"{base_url}?{urlencode(params)}"
            logger.info(f"数据URL: {full_url[:100]}...")
            
            # 尝试下载
            response = requests.get(full_url, timeout=60)
            
            if response.status_code == 200:
                # 保存原始数据
                output_file = self.data_dir / f"gfs_wind_{date_str}_{hour:02d}_f{hours_ahead:03d}.grb2"
                with open(output_file, 'wb') as f:
                    f.write(response.content)
                
                # 尝试解析GRIB2数据
                try:
                    import pygrib
                    grbs = pygrib.open(str(output_file))
                    
                    # 提取风场数据
                    ugrd_data = []
                    vgrd_data = []
                    times = []
                    lats = None
                    lons = None
                    
                    for grb in grbs:
                        if 'UGRD' in str(grb) and '10 m' in str(grb):
                            ugrd_data.append(grb.values)
                            if lats is None:
                                lats, lons = grb.latlons()
                            times.append(grb.validDate)
                        elif 'VGRD' in str(grb) and '10 m' in str(grb):
                            vgrd_data.append(grb.values)
                    
                    if ugrd_data and vgrd_data:
                        ds = xr.Dataset({
                            'u10': (['time', 'y', 'x'], np.array(ugrd_data)),
                            'v10': (['time', 'y', 'x'], np.array(vgrd_data))
                        })
                        
                        ds['time'] = times[:len(ugrd_data)]
                        ds['lat'] = (['y', 'x'], lats)
                        ds['lon'] = (['y', 'x'], lons)
                        
                        logger.info(f"✅ NOAA GFS风场数据获取成功!")
                        logger.info(f"数据形状: {ds['u10'].shape}")
                        return ds
                        
                except ImportError:
                    logger.warning("pygrib未安装，无法解析GRIB2格式")
                    # 返回原始文件路径
                    return output_file
            else:
                logger.error(f"下载失败，状态码: {response.status_code}")
                
        except Exception as e:
            logger.error(f"获取NOAA GFS数据失败: {e}")
        
        return None
    
    def fetch_hycom_current(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        forecast_time: datetime,
        depth: int = 0
    ) -> Optional[xr.Dataset]:
        """
        从HYCOM获取海流数据
        
        Args:
            lon_min, lat_min: 研究区域西南角
            lon_max, lat_max: 研究区域东北角
            forecast_time: 预报时间
            depth: 水深层次（0=海表）
        
        Returns:
            xarray.Dataset: 海流数据
        """
        logger.info(f"正在获取HYCOM海流数据...")
        
        try:
            # HYCOM GOFS 9.0 实时数据
            date_str = forecast_time.strftime('%Y%m%d')
            hour = forecast_time.hour
            
            # 构建THREDDS URL
            base_url = f"https://www.hycom.org/data/gofs_9pt3/expt_93pt0/fosis/hindcasts"
            
            # 尝试直接访问OPeNDAP
            opendap_url = (
                f"https://tds.hycom.org/thredds/dodsC/GLBy0.08/expt_93.0/"
                f"{date_str[:4]}/{date_str[4:6]}/hycom_glby_930_{date_str}_"
                f"{hour:02d}00.nc"
            )
            
            logger.info(f"尝试HYCOM OPeNDAP: {opendap_url[:80]}...")
            
            try:
                ds = xr.open_dataset(opendap_url)
                
                # 裁剪到研究区域
                ds_cropped = ds.sel(
                    lon=slice(lon_min, lon_max),
                    lat=slice(lat_min, lat_max)
                )
                
                # 提取表层数据
                if 'water_temp' in ds_cropped:
                    ds_cropped = ds_cropped.isel(depth=0)
                
                logger.info(f"✅ HYCOM海流数据获取成功!")
                return ds_cropped
                
            except Exception as e:
                logger.warning(f"HYCOM OPeNDAP访问失败: {e}")
        
        except Exception as e:
            logger.error(f"获取HYCOM数据失败: {e}")
        
        return None
    
    def fetch_cmems_ocean_current(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        start_time: datetime,
        end_time: datetime,
        variables: List[str] = None
    ) -> Optional[xr.Dataset]:
        """
        从CMEMS获取海洋数据分析/预报数据
        
        Args:
            lon_min, lat_min: 研究区域西南角
            lon_max, lat_max: 研究区域东北角
            start_time: 开始时间
            end_time: 结束时间
            variables: 需要获取的变量列表
        
        Returns:
            xarray.Dataset: 海洋数据
        """
        if variables is None:
            variables = ['uo', 'vo', 'sst', 'sla']  # 海流、SST、海面高度
        
        logger.info(f"正在获取CMEMS海洋数据...")
        logger.info(f"变量: {variables}")
        
        username, password = self.get_copernicus_credentials()
        
        if not username:
            logger.warning("未配置CMEMS认证信息，跳过CMEMS数据获取")
            return None
        
        try:
            # CMEMS MOTU API
            motu_url = "https://nrt.cmems-du.eu/motu-web/Motu"
            
            # Global Ocean 1/12度分析产品
            service_id = "GLOBAL_ANALYSIS_FORECAST_PHY_001_024"
            product_id = "cmems_mod_glo_phy_anfc_0.083deg_P1D-m"
            
            # 构建MOTU请求
            params = {
                'service': service_id,
                'product': product_id,
                'longitudeMin': lon_min,
                'longitudeMax': lon_max,
                'latitudeMin': lat_min,
                'latitudeMax': lat_max,
                'dateMin': start_time.isoformat(),
                'dateMax': end_time.isoformat(),
                'variables': variables
            }
            
            # 实际需要使用cmemsapi库
            logger.info("请使用 cmemsapi 库访问CMEMS数据")
            logger.info("pip install cmemsapi")
            
        except Exception as e:
            logger.error(f"获取CMEMS数据失败: {e}")
        
        return None
    
    def fetch_era5_wind(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        start_time: datetime,
        end_time: datetime
    ) -> Optional[xr.Dataset]:
        """
        从ECMWF ERA5获取风场再分析数据
        
        Args:
            lon_min, lat_min: 研究区域西南角
            lon_max, lat_max: 研究区域东北角
            start_time: 开始时间
            end_time: 结束时间
        
        Returns:
            xarray.Dataset: ERA5风场数据
        """
        logger.info(f"正在获取ERA5风场数据...")
        
        try:
            # 尝试使用cdsapi访问ERA5
            try:
                import cdsapi
                
                cds = cdsapi.Client()
                
                # 创建临时文件
                output_file = self.data_dir / f"era5_wind_{start_time.strftime('%Y%m%d')}.nc"
                
                cds.retrieve(
                    'reanalysis-era5-single-levels',
                    {
                        'product_type': 'reanalysis',
                        'variable': [
                            '10m_u_component_of_wind',
                            '10m_v_component_of_wind',
                        ],
                        'date': f"{start_time.strftime('%Y-%m-%d')}/{end_time.strftime('%Y-%m-%d')}",
                        'time': [
                            '00:00', '06:00', '12:00', '18:00',
                        ],
                        'area': [lat_max, lon_min, lat_min, lon_max],
                        'format': 'netcdf'
                    },
                    str(output_file)
                )
                
                ds = xr.open_dataset(str(output_file))
                logger.info(f"✅ ERA5风场数据获取成功!")
                return ds
                
            except ImportError:
                logger.warning("cdsapi未安装，无法获取ERA5数据")
                logger.info("请安装: pip install cdsapi")
                logger.info("并前往 https://cds.climate.copernicus.eu/ 注册获取API密钥")
                
        except Exception as e:
            logger.error(f"获取ERA5数据失败: {e}")
        
        return None
    
    def get_ocean_data(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        start_time: datetime,
        duration_hours: int = 24,
        data_dir: Optional[str] = None
    ) -> Dict[str, xr.Dataset]:
        """
        综合获取多源海洋环境数据
        
        Args:
            lon_min, lat_min: 研究区域西南角
            lon_max, lat_max: 研究区域东北角
            start_time: 开始时间（通常为发现人员的时间）
            duration_hours: 预测时长
            data_dir: 数据存储目录
        
        Returns:
            Dict[str, xr.Dataset]: 包含风场、海流等数据的数据集字典
        """
        if data_dir is None:
            data_dir = self.data_dir
        
        end_time = start_time + timedelta(hours=duration_hours)
        
        results = {
            'wind': None,
            'current': None,
            'waves': None,
            'sst': None
        }
        
        logger.info("="*60)
        logger.info("开始获取海洋环境数据")
        logger.info(f"研究区域: ({lon_min:.2f}°E, {lat_min:.2f}°N) - ({lon_max:.2f}°E, {lat_max:.2f}°N)")
        logger.info(f"时间范围: {start_time} 至 {end_time}")
        logger.info("="*60)
        
        # 1. 获取风场数据
        logger.info("\n[1/4] 获取风场数据...")
        
        # 尝试NOAA GFS
        gfs_data = self.fetch_noaa_gfs_wind(
            lon_min, lat_min, lon_max, lat_max,
            start_time, hours_ahead=0
        )
        
        if gfs_data is not None:
            results['wind'] = gfs_data
        
        # 尝试ERA5
        if results['wind'] is None:
            era5_data = self.fetch_era5_wind(
                lon_min, lat_min, lon_max, lat_max,
                start_time, end_time
            )
            if era5_data is not None:
                results['wind'] = era5_data
        
        # 2. 获取海流数据
        logger.info("\n[2/4] 获取海流数据...")
        
        hycom_data = self.fetch_hycom_current(
            lon_min, lat_min, lon_max, lat_max,
            start_time
        )
        
        if hycom_data is not None:
            results['current'] = hycom_data
        
        # 3. 获取海浪数据（如果可用）
        logger.info("\n[3/4] 获取海浪数据...")
        # 海浪数据获取类似...
        
        # 4. 获取海温数据
        logger.info("\n[4/4] 获取海表温度...")
        # SST数据获取...
        
        # 保存元数据
        metadata = {
            'lon_min': lon_min, 'lat_min': lat_min,
            'lon_max': lon_max, 'lat_max': lat_max,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_hours': duration_hours,
            'data_sources': {}
        }
        
        for key, ds in results.items():
            if ds is not None:
                metadata['data_sources'][key] = {
                    'available': True,
                    'shape': str(ds.dims) if hasattr(ds, 'dims') else 'N/A'
                }
            else:
                metadata['data_sources'][key] = {'available': False}
        
        # 保存元数据
        meta_file = self.data_dir / 'ocean_data_metadata.json'
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info("\n" + "="*60)
        logger.info("数据获取完成!")
        logger.info("="*60)
        for key, ds in results.items():
            status = "✅" if ds is not None else "❌"
            logger.info(f"{status} {key}: {'已获取' if ds else '未获取'}")
        
        return results


class OceanDataInterpolator:
    """
    海洋数据插值器
    将不同分辨率、不同网格的数据插值到统一网格
    """
    
    def __init__(self):
        self.grid_resolution = 0.1  # 默认0.1度（约10km）
    
    def create_regular_grid(
        self,
        lon_min: float, lat_min: float,
        lon_max: float, lat_max: float,
        resolution: float = 0.1
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        创建规则经纬度网格
        
        Args:
            lon_min, lat_min: 西南角
            lon_max, lat_max: 东北角
            resolution: 分辨率（度）
        
        Returns:
            Tuple[lons, lats]: 经度数组和纬度数组
        """
        lons = np.arange(lon_min, lon_max + resolution, resolution)
        lats = np.arange(lat_min, lat_max + resolution, resolution)
        
        return lons, lats
    
    def interpolate_to_grid(
        self,
        data: xr.Dataset,
        target_lons: np.ndarray,
        target_lats: np.ndarray,
        method: str = 'bilinear'
    ) -> xr.Dataset:
        """
        将数据插值到目标网格
        
        Args:
            data: 源数据
            target_lons: 目标经度数组
            target_lats: 目标纬度数组
            method: 插值方法
        
        Returns:
            xr.Dataset: 插值后的数据
        """
        logger.info(f"正在进行{method}插值...")
        
        # 使用xarray的内置插值
        try:
            # 确保坐标名称一致
            if 'longitude' in data.coords:
                data = data.rename({'longitude': 'lon', 'latitude': 'lat'})
            
            # 创建目标网格
            target_ds = xr.Dataset({
                'lat': (['y', 'x'], target_lats),
                'lon': (['y', 'x'], np.meshgrid(target_lons, target_lats)[0])
            })
            
            # 双线性插值
            interpolated = data.interp(
                lon=xr.DataArray(target_lons, dims=['x']),
                lat=xr.DataArray(target_lats, dims=['y']),
                method=method,
                kwargs={'fill_value': np.nan}
            )
            
            return interpolated
            
        except Exception as e:
            logger.error(f"插值失败: {e}")
            return data


def test_data_fetch():
    """测试数据获取功能"""
    print("\n" + "="*60)
    print("测试海洋数据获取功能")
    print("="*60)
    
    # 创建数据获取器
    data_dir = Path(__file__).parent / "data" / "ocean"
    fetcher = OceanDataFetcher(str(data_dir))
    
    # 测试区域：中国南海
    test_cases = [
        {
            'name': '南海区域',
            'lon_min': 105, 'lat_min': 5,
            'lon_max': 125, 'lat_max': 25,
            'start_time': datetime.now()
        },
        {
            'name': '东海区域',
            'lon_min': 118, 'lat_min': 22,
            'lon_max': 130, 'lat_max': 35,
            'start_time': datetime.now()
        },
        {
            'name': '渤海区域',
            'lon_min': 117, 'lat_min': 37,
            'lon_max': 122, 'lat_max': 40,
            'start_time': datetime.now()
        }
    ]
    
    for case in test_cases:
        print(f"\n测试区域: {case['name']}")
        print(f"坐标范围: ({case['lon_min']}°E, {case['lat_min']}°N) - ({case['lon_max']}°E, {case['lat_max']}°N)")
        
        # 尝试获取数据
        data = fetcher.fetch_noaa_gfs_wind(
            case['lon_min'], case['lat_min'],
            case['lon_max'], case['lat_max'],
            case['start_time']
        )
        
        if data is not None:
            print(f"✅ {case['name']} 数据获取成功!")
        else:
            print(f"⚠️ {case['name']} 数据获取失败（可能需要配置认证信息）")


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🌊 海洋环境数据获取模块测试                                ║
    ║     Ocean Environmental Data Acquisition                     ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    test_data_fetch()
    
    print("\n" + "="*60)
    print("使用说明:")
    print("="*60)
    print("""
1. 配置数据源认证（可选）:
   - COPERNICUS: https://marine.copernicus.eu/
   - CMEMS: https://resources.marine.copernicus.eu/
   - ERA5: https://cds.climate.copernicus.eu/
   
2. 环境变量设置:
   export COPERNICUS_USERNAME="your_username"
   export COPERNICUS_PASSWORD="your_password"
   
3. 安装额外依赖:
   pip install pygrib cdsapi cmemsapi
   
4. 代码调用示例:
   
   from ocean_data import OceanDataFetcher
   
   fetcher = OceanDataFetcher("./data")
   
   # 获取南海区域数据
   data = fetcher.get_ocean_data(
       lon_min=105, lat_min=5,
       lon_max=125, lat_max=25,
       start_time=datetime(2024, 1, 1, 12, 0),
       duration_hours=48
   )
    """)
