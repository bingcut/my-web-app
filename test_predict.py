#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试预测API
"""

import sys
import json

sys.path.insert(0, '.')

# 动态导入模块
import importlib.util
spec = importlib.util.spec_from_file_location("api_server", "06_api_server.py")
api_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api_module)

from fastapi.testclient import TestClient

client = TestClient(api_module.app)

print("=" * 60)
print("测试预测API")
print("=" * 60)

# 测试1: 正常预测
print("\n测试1: 正常预测（海南岛东部海域）")
response = client.post('/api/v1/predict', json={
    'initial_lon': 110.8,
    'initial_lat': 18.5,
    'duration_hours': 24,
    'has_lifejacket': True,
    'is_vertical': False
})
print(f"状态码: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"成功: {data['success']}")
    print(f"初始位置: {data['initial_position']['lon']}°E, {data['initial_position']['lat']}°N")
    print(f"预测位置: {data['predicted_position']['lon']}°E, {data['predicted_position']['lat']}°N")
    print(f"漂移距离: {data['drift_distance_km']} km")
    print(f"平均速度: {data['avg_speed_knots']} 节")
    print(f"轨迹点数: {len(data['trajectory'])}")
    print(f"消息: {data['message']}")
else:
    print(f"错误: {response.text}")

# 测试2: 初始位置在陆地上
print("\n" + "=" * 60)
print("测试2: 初始位置在陆地上（应自动调整到海域）")
response = client.post('/api/v1/predict', json={
    'initial_lon': 110.0,
    'initial_lat': 19.0,
    'duration_hours': 12,
    'has_lifejacket': True,
    'is_vertical': False
})
print(f"状态码: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"成功: {data['success']}")
    print(f"初始位置（调整后）: {data['initial_position']['lon']}°E, {data['initial_position']['lat']}°N")
    print(f"预测位置: {data['predicted_position']['lon']}°E, {data['predicted_position']['lat']}°N")
    print(f"漂移距离: {data['drift_distance_km']} km")
else:
    print(f"错误: {response.text}")

# 测试3: 健康检查
print("\n" + "=" * 60)
print("测试3: 健康检查")
response = client.get('/api/v1/health')
print(f"状态码: {response.status_code}")
print(f"结果: {response.json()}")

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
