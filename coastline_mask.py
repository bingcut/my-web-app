#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
海南岛海岸线掩膜生成工具
生成高分辨率陆地掩膜矩阵用于漂移预测
"""

import numpy as np
import json
from pathlib import Path

# ==================== 海南岛高分辨率多边形 ====================
# 使用更精确的海南岛轮廓（基于OpenStreetMap数据简化）
HAINAN_ISLAND_HIGHRES = [
    # 北部 - 海口附近
    (110.10, 20.05), (110.20, 20.08), (110.32, 20.06), (110.45, 20.02),
    (110.55, 19.98), (110.62, 19.92), (110.68, 19.85), (110.72, 19.78),
    # 东北部 - 文昌附近
    (110.75, 19.70), (110.78, 19.62), (110.82, 19.55), (110.88, 19.48),
    (110.95, 19.42), (111.02, 19.38), (111.10, 19.35), (111.18, 19.32),
    (111.25, 19.30), (111.32, 19.28), (111.38, 19.25), (111.42, 19.22),
    # 东部 - 琼海/万宁附近
    (111.45, 19.18), (111.48, 19.12), (111.50, 19.05), (111.52, 18.98),
    (111.53, 18.90), (111.52, 18.82), (111.50, 18.75), (111.48, 18.68),
    (111.45, 18.62), (111.42, 18.55), (111.38, 18.48), (111.35, 18.42),
    # 东南部 - 陵水附近
    (111.32, 18.38), (111.28, 18.32), (111.25, 18.28), (111.22, 18.25),
    (111.18, 18.22), (111.15, 18.20), (111.12, 18.18), (111.08, 18.17),
    # 南部 - 三亚附近
    (111.05, 18.16), (111.00, 18.15), (110.95, 18.14), (110.90, 18.13),
    (110.85, 18.12), (110.80, 18.10), (110.75, 18.08), (110.70, 18.05),
    (110.65, 18.02), (110.60, 17.98), (110.55, 17.95), (110.50, 17.92),
    (110.45, 17.90), (110.40, 17.88), (110.35, 17.87), (110.30, 17.86),
    # 西南部 - 乐东附近
    (110.25, 17.85), (110.20, 17.84), (110.15, 17.83), (110.10, 17.82),
    (110.05, 17.82), (110.00, 17.83), (109.95, 17.85), (109.90, 17.88),
    (109.85, 17.92), (109.80, 17.98), (109.75, 18.05), (109.72, 18.12),
    # 西部 - 东方附近
    (109.70, 18.20), (109.68, 18.28), (109.67, 18.35), (109.66, 18.42),
    (109.65, 18.50), (109.66, 18.58), (109.68, 18.65), (109.70, 18.72),
    (109.72, 18.78), (109.75, 18.85), (109.78, 18.92), (109.82, 18.98),
    # 西北部 - 儋州附近
    (109.85, 19.05), (109.88, 19.12), (109.92, 19.18), (109.95, 19.25),
    (109.98, 19.32), (110.00, 19.38), (110.02, 19.45), (110.03, 19.52),
    (110.04, 19.58), (110.05, 19.65), (110.05, 19.72), (110.05, 19.78),
    (110.06, 19.85), (110.07, 19.92), (110.08, 19.98), (110.10, 20.05)
]

# 周边小岛
SURROUNDING_ISLANDS_HIGHRES = [
    # 七洲列岛（文昌东部）
    [(111.15, 19.85), (111.18, 19.88), (111.22, 19.86), (111.20, 19.82), (111.15, 19.85)],
    # 大洲岛（万宁东部）
    [(110.50, 18.65), (110.53, 18.68), (110.55, 18.65), (110.52, 18.62), (110.50, 18.65)],
    # 西沙群岛主岛（永兴岛）
    [(112.28, 16.83), (112.30, 16.85), (112.33, 16.83), (112.31, 16.81), (112.28, 16.83)],
    # 涠洲岛（广西北海）
    [(109.07, 21.05), (109.12, 21.07), (109.15, 21.04), (109.10, 21.01), (109.07, 21.05)],
    # 东海岛（湛江）
    [(110.30, 21.05), (110.45, 21.08), (110.55, 21.02), (110.40, 20.95), (110.30, 21.05)],
    # 雷州半岛南部
    [(109.80, 20.80), (110.00, 20.90), (110.20, 20.85), (110.10, 20.70), (109.90, 20.65), (109.80, 20.80)]
]

# 广东省/雷州半岛陆地（海南岛以北）
LEIZHOU_PENINSULA = [
    (109.50, 21.50), (110.00, 21.60), (110.50, 21.50), (110.80, 21.20),
    (110.70, 20.80), (110.50, 20.50), (110.30, 20.30), (110.00, 20.20),
    (109.70, 20.30), (109.50, 20.50), (109.40, 20.80), (109.45, 21.20), (109.50, 21.50)
]

# 越南陆地（海南岛以西）
VIETNAM_COAST = [
    (107.00, 20.00), (107.50, 20.20), (108.00, 19.80), (108.20, 19.50),
    (108.20, 19.00), (108.00, 18.50), (107.80, 18.00), (107.50, 17.50),
    (107.00, 17.20), (106.50, 17.00), (106.00, 17.20), (105.80, 18.00),
    (106.00, 19.00), (106.50, 20.00), (107.00, 20.00)
]


def point_in_polygon(lon, lat, polygon):
    """
    判断点是否在多边形内（射线法）
    优化版本，支持大量点的快速判断
    """
    n = len(polygon)
    inside = False
    
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        
        if ((yi > lat) != (yj > lat)):
            x_intersect = (lat - yi) * (xj - xi) / (yj - yi) + xi
            if lon < x_intersect:
                inside = not inside
        
        j = i
    
    return inside


def generate_land_mask(lon_min, lon_max, lat_min, lat_max, resolution=0.01):
    """
    生成陆地掩膜矩阵
    
    参数:
        lon_min, lon_max: 经度范围
        lat_min, lat_max: 纬度范围
        resolution: 分辨率（度），0.01度约等于1公里
    
    返回:
        mask: 布尔矩阵，True=陆地，False=海洋
        lons: 经度数组
        lats: 纬度数组
    """
    print(f"生成陆地掩膜: 经度 {lon_min}-{lon_max}, 纬度 {lat_min}-{lat_max}")
    print(f"分辨率: {resolution}度 (约 {resolution * 111:.1f} 公里)")
    
    # 生成经纬度网格
    lons = np.arange(lon_min, lon_max + resolution, resolution)
    lats = np.arange(lat_min, lat_max + resolution, resolution)
    
    n_lon = len(lons)
    n_lat = len(lats)
    
    print(f"网格大小: {n_lon} x {n_lat} = {n_lon * n_lat} 个点")
    
    # 初始化掩膜（全部为海洋）
    mask = np.zeros((n_lat, n_lon), dtype=bool)
    
    # 收集所有陆地多边形
    all_land_polygons = [
        HAINAN_ISLAND_HIGHRES,
        LEIZHOU_PENINSULA,
        VIETNAM_COAST
    ] + SURROUNDING_ISLANDS_HIGHRES
    
    # 为每个多边形标记陆地
    for poly_idx, polygon in enumerate(all_land_polygons):
        print(f"处理多边形 {poly_idx + 1}/{len(all_land_polygons)}...")
        
        # 计算多边形边界以优化
        poly_lons = [p[0] for p in polygon]
        poly_lats = [p[1] for p in polygon]
        p_lon_min, p_lon_max = min(poly_lons), max(poly_lons)
        p_lat_min, p_lat_max = min(poly_lats), max(poly_lats)
        
        # 只在多边形边界内进行判断
        i_min = max(0, int((p_lon_min - lon_min) / resolution) - 1)
        i_max = min(n_lon - 1, int((p_lon_max - lon_min) / resolution) + 1)
        j_min = max(0, int((p_lat_min - lat_min) / resolution) - 1)
        j_max = min(n_lat - 1, int((p_lat_max - lat_min) / resolution) + 1)
        
        for j in range(j_min, j_max + 1):
            for i in range(i_min, i_max + 1):
                if point_in_polygon(lons[i], lats[j], polygon):
                    mask[j, i] = True
    
    land_count = np.sum(mask)
    sea_count = mask.size - land_count
    print(f"陆地点: {land_count} ({land_count/mask.size*100:.1f}%)")
    print(f"海洋点: {sea_count} ({sea_count/mask.size*100:.1f}%)")
    
    return mask, lons, lats


def save_mask_data(mask, lons, lats, output_path):
    """保存掩膜数据为JSON格式"""
    data = {
        'mask': mask.tolist(),
        'lons': lons.tolist(),
        'lats': lats.tolist(),
        'resolution': float(lons[1] - lons[0]),
        'bounds': {
            'lon_min': float(lons[0]),
            'lon_max': float(lons[-1]),
            'lat_min': float(lats[0]),
            'lat_max': float(lats[-1])
        }
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    
    print(f"掩膜数据已保存到: {output_path}")


def load_mask_data(input_path):
    """加载掩膜数据"""
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    mask = np.array(data['mask'], dtype=bool)
    lons = np.array(data['lons'])
    lats = np.array(data['lats'])
    
    return mask, lons, lats


def is_land_fast(lon, lat, mask, lons, lats):
    """
    快速判断点是否在陆地上（基于预计算的掩膜矩阵）
    
    参数:
        lon, lat: 经纬度
        mask: 陆地掩膜矩阵
        lons, lats: 经纬度数组
    
    返回:
        True=陆地，False=海洋
    """
    # 检查是否在范围内
    if lon < lons[0] or lon > lons[-1] or lat < lats[0] or lat > lats[-1]:
        return True  # 范围外视为陆地
    
    # 计算索引
    resolution = lons[1] - lons[0]
    i = int((lon - lons[0]) / resolution)
    j = int((lat - lats[0]) / resolution)
    
    # 边界检查
    if i < 0 or i >= len(lons) or j < 0 or j >= len(lats):
        return True
    
    return mask[j, i]


def constrain_to_sea_fast(lon, lat, mask, lons, lats, max_iter=100, step=0.01):
    """
    将位置快速约束到海上（基于掩膜矩阵）
    
    参数:
        lon, lat: 初始位置
        mask, lons, lats: 掩膜数据
        max_iter: 最大迭代次数
        step: 步长（度）
    
    返回:
        new_lon, new_lat: 海上位置
    """
    if not is_land_fast(lon, lat, mask, lons, lats):
        return lon, lat
    
    # 从初始位置向外搜索最近的海洋点
    # 使用8个方向的螺旋搜索
    directions = [
        (1, 0), (1, 1), (0, 1), (-1, 1),
        (-1, 0), (-1, -1), (0, -1), (1, -1)
    ]
    
    for radius in range(1, max_iter):
        for dx, dy in directions:
            new_lon = lon + dx * step * radius
            new_lat = lat + dy * step * radius
            
            if not is_land_fast(new_lon, new_lat, mask, lons, lats):
                # 找到海洋点，再微调一下确保在海里
                new_lon += dx * step * 0.5
                new_lat += dy * step * 0.5
                return new_lon, new_lat
    
    # 如果找不到，返回范围中心
    center_lon = (lons[0] + lons[-1]) / 2
    center_lat = (lats[0] + lats[-1]) / 2
    return center_lon, center_lat + 0.5  # 海南岛东部海域


if __name__ == '__main__':
    # 生成海南岛周围30海里范围的陆地掩膜
    HAINAN_BOUNDS = {
        'lon_min': 108.0,
        'lon_max': 112.0,
        'lat_min': 17.0,
        'lat_max': 21.0
    }
    
    # 生成高分辨率掩膜（0.02度约2公里）
    print("=" * 60)
    print("正在生成海南岛高分辨率陆地掩膜...")
    print("=" * 60)
    
    mask, lons, lats = generate_land_mask(
        HAINAN_BOUNDS['lon_min'],
        HAINAN_BOUNDS['lon_max'],
        HAINAN_BOUNDS['lat_min'],
        HAINAN_BOUNDS['lat_max'],
        resolution=0.02
    )
    
    # 保存数据
    output_path = Path(__file__).parent / 'land_mask.json'
    save_mask_data(mask, lons, lats, str(output_path))
    
    # 测试几个点
    print("\n" + "=" * 60)
    print("测试点验证:")
    print("=" * 60)
    
    test_points = [
        (110.0, 19.0, "海南岛中部（应是陆地）"),
        (110.5, 19.0, "海南岛东部海域（应是海洋）"),
        (109.5, 18.5, "海南岛西南部海域（应是海洋）"),
        (110.3, 20.0, "琼州海峡（应是海洋）"),
        (112.3, 16.8, "西沙群岛（应是陆地）"),
    ]
    
    for lon, lat, desc in test_points:
        result = is_land_fast(lon, lat, mask, lons, lats)
        status = "陆地" if result else "海洋"
        print(f"  {desc}: {lon}°E, {lat}°N → {status}")
    
    print("\n" + "=" * 60)
    print("掩膜生成完成！")
    print("=" * 60)
