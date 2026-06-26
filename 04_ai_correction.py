#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遇险人员漂移预测 AI 软件 - 第四步：AI 误差校正模型
AI Error Correction Model for Drift Prediction

本模块实现基于机器学习的误差校正模型，用于修正物理模型的预测偏差

核心思想：
1. 物理模型（如 OpenDrift）给出基于力学原理的预测
2. 但由于：
   - 初始位置不确定性
   - 环境数据分辨率不足
   - 模型参数不准确
   - 人员个体差异
   
   导致预测存在系统性误差

3. AI 校正模型：
   - 学习历史预测与实际位置的偏差模式
   - 考虑风场、海流、水温等因素的影响
   - 输出校正后的概率分布

算法选择：
1. LightGBM - 轻量级梯度提升，速度快，可解释性好
2. XGBoost - 高精度梯度提升
3. Random Forest - 随机森林，稳定可靠
4. LSTM/GRU - 序列预测（如果有多时刻数据）
5. Physics-Informed Neural Network - 物理约束神经网络

参考文献：
- Guo et al. (2022) - Data-driven correction of ocean model bias
- Dalmartello et al. (2022) - Machine learning for trajectory prediction
- Berre et al. (2021) - Learning systematic model errors
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DriftCorrectionModel:
    """
    漂移预测误差校正模型
    
    用于：
    1. 训练阶段：学习历史预测-实际偏差
    2. 预测阶段：校正新预测的误差
    """
    
    def __init__(self, model_dir: str = "./models"):
        """
        初始化校正模型
        
        Args:
            model_dir: 模型存储目录
        """
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        self.models = {}
        self.feature_importance = {}
        self.is_trained = False
        
        logger.info("AI误差校正模型初始化完成")
    
    def _prepare_features(
        self,
        wind_speed: float,
        wind_dir: float,
        current_speed: float,
        current_dir: float,
        wave_height: float,
        water_temp: float,
        duration: int,
        has_lifejacket: bool,
        is_vertical: bool
    ) -> pd.DataFrame:
        """
        准备特征向量
        
        Args:
            wind_speed: 风速 (m/s)
            wind_dir: 风向 (度)
            current_speed: 流速 (m/s)
            current_dir: 流向 (度)
            wave_height: 浪高 (m)
            water_temp: 水温 (°C)
            duration: 漂移时长 (小时)
            has_lifejacket: 是否有救生衣
            is_vertical: 是否垂直漂浮
        
        Returns:
            pd.DataFrame: 特征数据框
        """
        features = pd.DataFrame({
            'wind_speed': [wind_speed],
            'wind_dir': [wind_dir],
            'wind_dir_sin': [np.sin(np.radians(wind_dir))],
            'wind_dir_cos': [np.cos(np.radians(wind_dir))],
            'current_speed': [current_speed],
            'current_dir': [current_dir],
            'current_dir_sin': [np.sin(np.radians(current_dir))],
            'current_dir_cos': [np.cos(np.radians(current_dir))],
            'wave_height': [wave_height],
            'water_temp': [water_temp],
            'duration': [duration],
            'has_lifejacket': [1 if has_lifejacket else 0],
            'is_vertical': [1 if is_vertical else 0],
            # 交互特征
            'wind_current_interaction': [wind_speed * current_speed],
            'total_velocity': [np.sqrt(wind_speed**2 + current_speed**2)],
            'wind_direction_diff': [abs(wind_dir - current_dir)],
        })
        
        return features
    
    def prepare_training_data(
        self,
        drift_data: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        准备训练数据
        
        Args:
            drift_data: 漂移数据，包含：
                - predicted_lon, predicted_lat: 物理模型预测
                - actual_lon, actual_lat: 实际位置
                - wind_speed, wind_dir, current_speed, current_dir, etc.
        
        Returns:
            Tuple: 特征和目标变量
        """
        logger.info(f"准备训练数据，共 {len(drift_data)} 条记录...")
        
        # 计算预测误差
        drift_data['error_lon'] = drift_data['actual_lon'] - drift_data['predicted_lon']
        drift_data['error_lat'] = drift_data['actual_lat'] - drift_data['predicted_lat']
        drift_data['error_distance_km'] = np.sqrt(
            (drift_data['error_lon'] * 111 * np.cos(np.radians(drift_data['predicted_lat'])))**2 +
            (drift_data['error_lat'] * 111)**2
        )
        
        # 准备特征
        features = self._prepare_features(
            drift_data['wind_speed'],
            drift_data['wind_dir'],
            drift_data['current_speed'],
            drift_data['current_dir'],
            drift_data.get('wave_height', 1.0),
            drift_data.get('water_temp', 20.0),
            drift_data.get('duration', 24),
            drift_data.get('has_lifejacket', True),
            drift_data.get('is_vertical', False)
        )
        
        # 目标变量：经纬度误差
        targets = drift_data[['error_lon', 'error_lat', 'error_distance_km']]
        
        logger.info(f"特征维度: {features.shape}")
        logger.info(f"平均误差距离: {targets['error_distance_km'].mean():.2f} km")
        
        return features, targets
    
    def train(
        self,
        drift_data: pd.DataFrame,
        test_size: float = 0.2,
        model_type: str = 'lgbm'
    ) -> Dict:
        """
        训练误差校正模型
        
        Args:
            drift_data: 训练数据
            test_size: 测试集比例
            model_type: 模型类型 ('lgbm', 'xgb', 'rf')
        
        Returns:
            Dict: 训练结果和评估指标
        """
        logger.info("="*60)
        logger.info(f"开始训练 {model_type.upper()} 误差校正模型")
        logger.info("="*60)
        
        # 准备数据
        X, y = self.prepare_training_data(drift_data)
        
        # 分割数据
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )
        
        results = {}
        
        if model_type == 'lgbm':
            results = self._train_lightgbm(X_train, X_test, y_train, y_test)
        elif model_type == 'xgb':
            results = self._train_xgboost(X_train, X_test, y_train, y_test)
        elif model_type == 'rf':
            results = self._train_random_forest(X_train, X_test, y_train, y_test)
        else:
            logger.error(f"不支持的模型类型: {model_type}")
            return {}
        
        self.is_trained = True
        
        # 保存模型
        self._save_models()
        
        return results
    
    def _train_lightgbm(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.DataFrame,
        y_test: pd.DataFrame
    ) -> Dict:
        """训练 LightGBM 模型"""
        try:
            import lightgbm as lgb
            from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
            
            logger.info("使用 LightGBM 训练...")
            
            # 模型参灵敏
            params = {
                'objective': 'regression',
                'metric': 'rmse',
                'boosting_type': 'gbdt',
                'num_leaves': 31,
                'learning_rate': 0.05,
                'feature_fraction': 0.9,
                'bagging_fraction': 0.8,
                'bagging_freq': 5,
                'verbose': -1,
                'n_estimators': 100,
                'random_state': 42
            }
            
            # 训练经度误差模型
            model_lon = lgb.LGBMRegressor(**params)
            model_lon.fit(X_train, y_train['error_lon'])
            
            # 训练纬度误差模型
            model_lat = lgb.LGBMRegressor(**params)
            model_lat.fit(X_train, y_train['error_lat'])
            
            # 训练距离误差模型
            model_dist = lgb.LGBMRegressor(**params)
            model_dist.fit(X_train, y_train['error_distance_km'])
            
            # 保存模型
            self.models['lgbm_lon'] = model_lon
            self.models['lgbm_lat'] = model_lat
            self.models['lgbm_dist'] = model_dist
            
            # 预测和评估
            y_pred_lon = model_lon.predict(X_test)
            y_pred_lat = model_lat.predict(X_test)
            y_pred_dist = model_dist.predict(X_test)
            
            results = {
                'model_type': 'lightgbm',
                'lon_error': {
                    'mse': mean_squared_error(y_test['error_lon'], y_pred_lon),
                    'mae': mean_absolute_error(y_test['error_lon'], y_pred_lon),
                    'r2': r2_score(y_test['error_lon'], y_pred_lon)
                },
                'lat_error': {
                    'mse': mean_squared_error(y_test['error_lat'], y_pred_lat),
                    'mae': mean_absolute_error(y_test['error_lat'], y_pred_lat),
                    'r2': r2_score(y_test['error_lat'], y_pred_lat)
                },
                'distance_error': {
                    'mse': mean_squared_error(y_test['error_distance_km'], y_pred_dist),
                    'mae': mean_absolute_error(y_test['error_distance_km'], y_pred_dist),
                    'r2': r2_score(y_test['error_distance_km'], y_pred_dist)
                }
            }
            
            # 特征重要性
            self.feature_importance['lon'] = pd.DataFrame({
                'feature': X_train.columns,
                'importance': model_lon.feature_importances_
            }).sort_values('importance', ascending=False)
            
            self.feature_importance['lat'] = pd.DataFrame({
                'feature': X_train.columns,
                'importance': model_lat.feature_importances_
            }).sort_values('importance', ascending=False)
            
            logger.info("✅ LightGBM 模型训练完成")
            logger.info(f"距离误差 MAE: {results['distance_error']['mae']:.3f} km")
            logger.info(f"距离误差 R²: {results['distance_error']['r2']:.3f}")
            
            return results
            
        except ImportError:
            logger.warning("LightGBM 未安装，使用备选方案")
            return self._train_simple_model(X_train, X_test, y_train, y_test)
    
    def _train_xgboost(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.DataFrame,
        y_test: pd.DataFrame
    ) -> Dict:
        """训练 XGBoost 模型"""
        try:
            import xgboost as xgb
            from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
            
            logger.info("使用 XGBoost 训练...")
            
            params = {
                'objective': 'reg:squarederror',
                'max_depth': 6,
                'learning_rate': 0.1,
                'n_estimators': 100,
                'random_state': 42
            }
            
            # 训练模型
            model_lon = xgb.XGBRegressor(**params)
            model_lon.fit(X_train, y_train['error_lon'])
            
            model_lat = xgb.XGBRegressor(**params)
            model_lat.fit(X_train, y_train['error_lat'])
            
            model_dist = xgb.XGBRegressor(**params)
            model_dist.fit(X_train, y_train['error_distance_km'])
            
            # 保存模型
            self.models['xgb_lon'] = model_lon
            self.models['xgb_lat'] = model_lat
            self.models['xgb_dist'] = model_dist
            
            # 预测
            y_pred_lon = model_lon.predict(X_test)
            y_pred_lat = model_lat.predict(X_test)
            y_pred_dist = model_dist.predict(X_test)
            
            results = {
                'model_type': 'xgboost',
                'lon_error': {
                    'mse': mean_squared_error(y_test['error_lon'], y_pred_lon),
                    'mae': mean_absolute_error(y_test['error_lon'], y_pred_lon)
                },
                'lat_error': {
                    'mse': mean_squared_error(y_test['error_lat'], y_pred_lat),
                    'mae': mean_absolute_error(y_test['error_lat'], y_pred_lat)
                },
                'distance_error': {
                    'mse': mean_squared_error(y_test['error_distance_km'], y_pred_dist),
                    'mae': mean_absolute_error(y_test['error_distance_km'], y_pred_dist)
                }
            }
            
            logger.info("✅ XGBoost 模型训练完成")
            return results
            
        except ImportError:
            logger.warning("XGBoost 未安装")
            return {}
    
    def _train_random_forest(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.DataFrame,
        y_test: pd.DataFrame
    ) -> Dict:
        """训练随机森林模型"""
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.metrics import mean_squared_error, mean_absolute_error
            
            logger.info("使用 Random Forest 训练...")
            
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            # 训练
            model.fit(X_train, y_train[['error_lon', 'error_lat']])
            
            # 保存
            self.models['rf'] = model
            
            # 预测
            y_pred = model.predict(X_test)
            
            results = {
                'model_type': 'random_forest',
                'mae_lon': mean_absolute_error(y_test['error_lon'], y_pred[:, 0]),
                'mae_lat': mean_absolute_error(y_test['error_lat'], y_pred[:, 1])
            }
            
            logger.info("✅ Random Forest 模型训练完成")
            return results
            
        except ImportError:
            logger.warning("Random Forest 训练失败")
            return {}
    
    def _train_simple_model(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        y_train: pd.DataFrame,
        y_test: pd.DataFrame
    ) -> Dict:
        """简单的线性回归模型作为备选"""
        from sklearn.linear_model import LinearRegression
        from sklearn.preprocessing import StandardScaler
        from sklearn.metrics import mean_absolute_error
        
        logger.info("使用线性回归作为备选模型...")
        
        # 标准化
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # 训练
        model = LinearRegression()
        model.fit(X_train_scaled, y_train[['error_lon', 'error_lat']])
        
        self.models['linear'] = model
        self.models['scaler'] = scaler
        
        # 预测
        y_pred = model.predict(X_test_scaled)
        
        results = {
            'model_type': 'linear_regression',
            'mae_lon': mean_absolute_error(y_test['error_lon'], y_pred[:, 0]),
            'mae_lat': mean_absolute_error(y_test['error_lat'], y_pred[:, 1])
        }
        
        logger.info("✅ 线性回归模型训练完成")
        return results
    
    def correct(
        self,
        predicted_lon: float,
        predicted_lat: float,
        env_conditions: Dict,
        model_type: str = 'lgbm'
    ) -> Dict:
        """
        校正漂移预测
        
        Args:
            predicted_lon: 物理模型预测经度
            predicted_lat: 物理模型预测纬度
            env_conditions: 环境条件
                - wind_speed: 风速 (m/s)
                - wind_dir: 风向 (度)
                - current_speed: 流速 (m/s)
                - current_dir: 流向 (度)
                - wave_height: 浪高 (m)
                - water_temp: 水温 (°C)
                - duration: 时长 (小时)
                - has_lifejacket: 是否有救生衣
                - is_vertical: 是否垂直漂浮
        
        Returns:
            Dict: 校正后的结果
        """
        if not self.is_trained:
            logger.warning("模型未训练，返回原始预测")
            return {
                'corrected_lon': predicted_lon,
                'corrected_lat': predicted_lat,
                'correction_lon': 0,
                'correction_lat': 0,
                'confidence': 0.5,
                'uncertainty_km': 5.0
            }
        
        # 准备特征
        features = self._prepare_features(
            env_conditions.get('wind_speed', 5.0),
            env_conditions.get('wind_dir', 180),
            env_conditions.get('current_speed', 0.5),
            env_conditions.get('current_dir', 180),
            env_conditions.get('wave_height', 1.0),
            env_conditions.get('water_temp', 20.0),
            env_conditions.get('duration', 24),
            env_conditions.get('has_lifejacket', True),
            env_conditions.get('is_vertical', False)
        )
        
        try:
            # 选择模型
            if model_type == 'lgbm' and 'lgbm_lon' in self.models:
                correction_lon = self.models['lgbm_lon'].predict(features)[0]
                correction_lat = self.models['lgbm_lat'].predict(features)[0]
                uncertainty = self.models['lgbm_dist'].predict(features)[0]
            elif 'xgb_lon' in self.models:
                correction_lon = self.models['xgb_lon'].predict(features)[0]
                correction_lat = self.models['xgb_lat'].predict(features)[0]
                uncertainty = self.models['xgb_dist'].predict(features)[0]
            elif 'linear' in self.models:
                features_scaled = self.models['scaler'].transform(features)
                corrections = self.models['linear'].predict(features_scaled)[0]
                correction_lon = corrections[0]
                correction_lat = corrections[1]
                uncertainty = 5.0  # 固定值
            else:
                return {
                    'corrected_lon': predicted_lon,
                    'corrected_lat': predicted_lat,
                    'correction_lon': 0,
                    'correction_lat': 0,
                    'confidence': 0.5,
                    'uncertainty_km': 5.0
                }
            
            # 校正后的位置
            corrected_lon = predicted_lon + correction_lon
            corrected_lat = predicted_lat + correction_lat
            
            # 置信度（基于误差模型的不确定性）
            confidence = max(0, min(1, 1 - uncertainty / 50))
            
            return {
                'corrected_lon': corrected_lon,
                'corrected_lat': corrected_lat,
                'correction_lon': correction_lon,
                'correction_lat': correction_lat,
                'uncertainty_km': abs(uncertainty),
                'confidence': confidence
            }
            
        except Exception as e:
            logger.error(f"校正失败: {e}")
            return {
                'corrected_lon': predicted_lon,
                'corrected_lat': predicted_lat,
                'correction_lon': 0,
                'correction_lat': 0,
                'confidence': 0.5,
                'uncertainty_km': 5.0
            }
    
    def _save_models(self):
        """保存训练好的模型"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        model_path = self.model_dir / f"correction_model_{timestamp}.json"
        
        # 保存模型配置
        model_config = {
            'timestamp': timestamp,
            'model_types': list(self.models.keys()),
            'is_trained': self.is_trained
        }
        
        with open(model_path, 'w') as f:
            json.dump(model_config, f)
        
        # 尝试使用joblib保存sklearn模型
        try:
            import joblib
            for name, model in self.models.items():
                if hasattr(model, 'predict'):
                    joblib.dump(model, self.model_dir / f"{name}.joblib")
        except:
            logger.info("模型以JSON配置保存")
        
        logger.info(f"模型已保存至: {model_path}")
    
    def load_models(self, model_path: str):
        """加载已有模型"""
        logger.info(f"加载模型: {model_path}")
        # 实现加载逻辑...


class EnsembleCorrectionModel:
    """
    集成校正模型
    
    结合多个模型的预测，提高校正精度
    """
    
    def __init__(self):
        self.models = []
    
    def add_model(self, model: DriftCorrectionModel, weight: float = 1.0):
        """添加子模型"""
        self.models.append({'model': model, 'weight': weight})
    
    def predict(self, X) -> np.ndarray:
        """集成预测"""
        predictions = []
        total_weight = 0
        
        for item in self.models:
            pred = item['model'].predict(X)
            predictions.append(pred * item['weight'])
            total_weight += item['weight']
        
        return sum(predictions) / total_weight


def generate_synthetic_training_data(n_samples: int = 1000) -> pd.DataFrame:
    """
    生成合成训练数据
    
    用于测试和演示（实际应用中应使用真实数据）
    
    Args:
        n_samples: 样本数量
    
    Returns:
        pd.DataFrame: 合成训练数据
    """
    np.random.seed(42)
    
    data = {
        'predicted_lon': [],
        'predicted_lat': [],
        'actual_lon': [],
        'actual_lat': [],
        'wind_speed': [],
        'wind_dir': [],
        'current_speed': [],
        'current_dir': [],
        'wave_height': [],
        'water_temp': [],
        'duration': [],
        'has_lifejacket': [],
        'is_vertical': []
    }
    
    for _ in range(n_samples):
        # 物理模型预测
        pred_lon = 120 + np.random.uniform(-2, 2)
        pred_lat = 28 + np.random.uniform(-2, 2)
        
        # 环境条件
        wind_speed = np.random.uniform(2, 15)
        wind_dir = np.random.uniform(0, 360)
        current_speed = np.random.uniform(0.1, 1.5)
        current_dir = np.random.uniform(0, 360)
        wave_height = np.random.uniform(0.5, 4.0)
        water_temp = np.random.uniform(10, 30)
        duration = np.random.randint(1, 48)
        has_lifejacket = np.random.choice([True, False])
        is_vertical = np.random.choice([True, False])
        
        # 模拟误差（与环境条件相关）
        error_lon = (
            0.01 * wind_speed * np.sin(np.radians(wind_dir)) +
            0.005 * current_speed * np.sin(np.radians(current_dir)) +
            np.random.normal(0, 0.02)
        )
        error_lat = (
            0.01 * wind_speed * np.cos(np.radians(wind_dir)) +
            0.005 * current_speed * np.cos(np.radians(current_dir)) +
            np.random.normal(0, 0.02)
        )
        
        # 实际位置
        actual_lon = pred_lon + error_lon
        actual_lat = pred_lat + error_lat
        
        data['predicted_lon'].append(pred_lon)
        data['predicted_lat'].append(pred_lat)
        data['actual_lon'].append(actual_lon)
        data['actual_lat'].append(actual_lat)
        data['wind_speed'].append(wind_speed)
        data['wind_dir'].append(wind_dir)
        data['current_speed'].append(current_speed)
        data['current_dir'].append(current_dir)
        data['wave_height'].append(wave_height)
        data['water_temp'].append(water_temp)
        data['duration'].append(duration)
        data['has_lifejacket'].append(has_lifejacket)
        data['is_vertical'].append(is_vertical)
    
    return pd.DataFrame(data)


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     🤖 AI误差校正模型 - 测试                                  ║
    ║     AI Error Correction Model - Test                         ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 生成合成数据
    print("\n[1] 生成合成训练数据...")
    train_data = generate_synthetic_training_data(n_samples=500)
    print(f"生成 {len(train_data)} 条训练数据")
    
    # 创建模型
    print("\n[2] 创建校正模型...")
    model = DriftCorrectionModel()
    
    # 训练
    print("\n[3] 训练模型...")
    results = model.train(train_data, model_type='lgbm')
    
    if results:
        print("\n训练结果:")
        print(f"  模型类型: {results.get('model_type')}")
        if 'distance_error' in results:
            print(f"  距离误差 MAE: {results['distance_error'].get('mae', 0):.3f} km")
    
    # 测试校正
    print("\n[4] 测试校正功能...")
    test_cases = [
        {
            'name': '典型海况',
            'predicted_lon': 122.0,
            'predicted_lat': 28.0,
            'conditions': {
                'wind_speed': 8.0,
                'wind_dir': 180,
                'current_speed': 0.8,
                'current_dir': 200,
                'wave_height': 2.0,
                'water_temp': 22,
                'duration': 12,
                'has_lifejacket': True,
                'is_vertical': False
            }
        },
        {
            'name': '大风浪条件',
            'predicted_lon': 122.0,
            'predicted_lat': 28.0,
            'conditions': {
                'wind_speed': 15.0,
                'wind_dir': 270,
                'current_speed': 1.2,
                'current_dir': 180,
                'wave_height': 4.0,
                'water_temp': 18,
                'duration': 24,
                'has_lifejacket': True,
                'is_vertical': True
            }
        }
    ]
    
    for case in test_cases:
        print(f"\n  测试: {case['name']}")
        corrected = model.correct(
            case['predicted_lon'],
            case['predicted_lat'],
            case['conditions']
        )
        print(f"    原始预测: ({case['predicted_lon']:.4f}, {case['predicted_lat']:.4f})")
        print(f"    校正位置: ({corrected['corrected_lon']:.4f}, {corrected['corrected_lat']:.4f})")
        print(f"    校正量: ({corrected['correction_lon']:.4f}, {corrected['correction_lat']:.4f})")
        print(f"    置信度: {corrected['confidence']:.2%}")
    
    print("\n" + "="*60)
    print("✅ AI误差校正模型测试完成!")
    print("="*60)
