#!/usr/bin/env python3
"""
测试动态特征选择功能
验证单月数据不使用跨月特征
"""

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

import numpy as np
from anomaly_detection_engine.src.feature_extractors import TimeSeriesFeatureExtractor

def test_single_month_features():
    """测试单月数据的特征选择"""
    print("=" * 60)
    print("测试单月数据的特征选择")
    print("=" * 60)
    
    # 创建单月数据
    single_month_data = np.array([1000.0])
    
    extractor = TimeSeriesFeatureExtractor()
    features = extractor.extract_features(single_month_data)
    
    print(f"单月数据: {single_month_data}")
    print(f"提取的特征: {features}")
    print(f"特征数量: {len(features)}")
    
    # 验证不包含跨月特征
    assert 'ts_avg_mom_change' not in features, "单月数据不应包含环比变化率特征"
    assert 'ts_seasonal_index' not in features, "单月数据不应包含季节性指数特征"
    assert 'ts_mean' in features, "单月数据应包含均值特征"
    assert 'ts_volatility' in features, "单月数据应包含波动率特征"
    
    print("✓ 单月数据测试通过")
    print()

def test_multi_month_features():
    """测试多月数据的特征选择"""
    print("=" * 60)
    print("测试多月数据的特征选择")
    print("=" * 60)
    
    # 创建多月数据（3个月）
    multi_month_data = np.array([1000.0, 1200.0, 1100.0])
    
    extractor = TimeSeriesFeatureExtractor()
    features = extractor.extract_features(multi_month_data)
    
    print(f"多月数据: {multi_month_data}")
    print(f"提取的特征: {features}")
    print(f"特征数量: {len(features)}")
    
    # 验证包含环比变化率特征
    assert 'ts_avg_mom_change' in features, "多月数据应包含环比变化率特征"
    assert 'ts_seasonal_index' not in features, "非12个月数据不应包含季节性指数特征"
    assert 'ts_mean' in features, "多月数据应包含均值特征"
    assert 'ts_volatility' in features, "多月数据应包含波动率特征"
    
    print("✓ 多月数据测试通过")
    print()

def test_twelve_month_features():
    """测试12个月数据的特征选择"""
    print("=" * 60)
    print("测试12个月数据的特征选择")
    print("=" * 60)
    
    # 创建12个月数据
    twelve_month_data = np.array([1000.0, 1100.0, 1200.0, 1300.0, 1400.0, 1500.0, 
                                  1600.0, 1700.0, 1800.0, 1900.0, 2000.0, 2100.0])
    
    extractor = TimeSeriesFeatureExtractor()
    features = extractor.extract_features(twelve_month_data)
    
    print(f"12个月数据: {twelve_month_data}")
    print(f"提取的特征: {features}")
    print(f"特征数量: {len(features)}")
    
    # 验证包含所有特征
    assert 'ts_avg_mom_change' in features, "12个月数据应包含环比变化率特征"
    assert 'ts_seasonal_index' in features, "12个月数据应包含季节性指数特征"
    assert 'ts_mean' in features, "12个月数据应包含均值特征"
    assert 'ts_volatility' in features, "12个月数据应包含波动率特征"
    
    print("✓ 12个月数据测试通过")
    print()

def test_empty_data():
    """测试空数据的特征选择"""
    print("=" * 60)
    print("测试空数据的特征选择")
    print("=" * 60)
    
    # 创建空数据
    empty_data = np.array([])
    
    extractor = TimeSeriesFeatureExtractor()
    features = extractor.extract_features(empty_data)
    
    print(f"空数据: {empty_data}")
    print(f"提取的特征: {features}")
    print(f"特征数量: {len(features)}")
    
    # 验证返回空字典
    assert len(features) == 0, "空数据应返回空字典"
    
    print("✓ 空数据测试通过")
    print()

if __name__ == "__main__":
    print("开始测试动态特征选择功能...")
    print()
    
    try:
        test_single_month_features()
        test_multi_month_features()
        test_twelve_month_features()
        test_empty_data()
        
        print("=" * 60)
        print("所有测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"✗ 测试失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)