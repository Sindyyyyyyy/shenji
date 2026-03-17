#!/usr/bin/env python3
"""
验证特征名称的动态选择
"""

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector

def test_feature_names():
    """测试不同数据集的特征名称"""
    print("=" * 60)
    print("测试特征名称的动态选择")
    print("=" * 60)
    
    # 测试input_data（3个月数据）
    print("\n测试input_data（3个月数据）:")
    print("-" * 60)
    detector1 = AnomalyDetector(dataset_dir="input_data")
    customers1 = detector1.data_processor.get_available_customers()
    months1 = detector1.data_processor.get_customer_months(customers1[0])
    
    print(f"客户 {customers1[0]} 的月份数据: {months1}")
    print(f"月份数量: {len(months1)}")
    
    features1, result1 = detector1.data_processor.process_customer_batch(
        customers1[:5], months1
    )
    
    from anomaly_detection_engine.src.data_structures import AlgorithmConfig
    config1 = AlgorithmConfig()
    feature_matrix1, feature_names1, preprocessing_info1 = detector1.feature_engineer.preprocess_features(
        features1, config1
    )
    
    print(f"特征矩阵形状: {feature_matrix1.shape}")
    print(f"特征名称: {feature_names1}")
    print(f"数据类型: {preprocessing_info1.get('data_type', 'unknown')}")
    
    # 测试mock_data（12个月数据）
    print("\n测试mock_data（12个月数据）:")
    print("-" * 60)
    detector2 = AnomalyDetector(dataset_dir="anomaly_detection_engine/mock_data/mock_data_3097customers_11industries")
    customers2 = detector2.data_processor.get_available_customers()
    months2 = detector2.data_processor.get_customer_months(customers2[0])
    
    print(f"客户 {customers2[0]} 的月份数据: {months2}")
    print(f"月份数量: {len(months2)}")
    
    features2, result2 = detector2.data_processor.process_customer_batch(
        customers2[:5], months2
    )
    
    config2 = AlgorithmConfig()
    feature_matrix2, feature_names2, preprocessing_info2 = detector2.feature_engineer.preprocess_features(
        features2, config2
    )
    
    print(f"特征矩阵形状: {feature_matrix2.shape}")
    print(f"特征名称: {feature_names2}")
    print(f"数据类型: {preprocessing_info2.get('data_type', 'unknown')}")
    
    # 比较特征名称
    print("\n特征名称对比:")
    print("-" * 60)
    print(f"input_data特征数量: {len(feature_names1)}")
    print(f"mock_data特征数量: {len(feature_names2)}")
    
    # 检查差异
    set1 = set(feature_names1)
    set2 = set(feature_names2)
    
    only_in_1 = set1 - set2
    only_in_2 = set2 - set1
    
    if only_in_1:
        print(f"\n只在input_data中的特征: {only_in_1}")
    if only_in_2:
        print(f"\n只在mock_data中的特征: {only_in_2}")
    
    # 验证季节性指数
    has_seasonal_1 = 'ts_seasonal_index' in feature_names1
    has_seasonal_2 = 'ts_seasonal_index' in feature_names2
    
    print(f"\n季节性指数:")
    print(f"  input_data: {has_seasonal_1}")
    print(f"  mock_data: {has_seasonal_2}")
    
    # 验证环比变化率
    has_mom_1 = 'ts_avg_mom_change' in feature_names1
    has_mom_2 = 'ts_avg_mom_change' in feature_names2
    
    print(f"\n环比变化率:")
    print(f"  input_data: {has_mom_1}")
    print(f"  mock_data: {has_mom_2}")
    
    # 验证结果
    print("\n验证结果:")
    print("-" * 60)
    
    success = True
    
    if len(months1) == 3 and has_seasonal_1:
        print("✗ input_data（3个月）不应包含季节性指数")
        success = False
    elif len(months1) == 3 and not has_seasonal_1:
        print("✓ input_data（3个月）不包含季节性指数")
    
    if len(months2) == 12 and not has_seasonal_2:
        print("✗ mock_data（12个月）应包含季节性指数")
        success = False
    elif len(months2) == 12 and has_seasonal_2:
        print("✓ mock_data（12个月）包含季节性指数")
    
    if len(months1) > 1 and not has_mom_1:
        print("✗ input_data（多月）应包含环比变化率")
        success = False
    elif len(months1) > 1 and has_mom_1:
        print("✓ input_data（多月）包含环比变化率")
    
    if len(months2) > 1 and not has_mom_2:
        print("✗ mock_data（多月）应包含环比变化率")
        success = False
    elif len(months2) > 1 and has_mom_2:
        print("✓ mock_data（多月）包含环比变化率")
    
    return success

if __name__ == "__main__":
    print("开始验证特征名称的动态选择...")
    print()
    
    try:
        success = test_feature_names()
        
        if success:
            print("\n" + "=" * 60)
            print("所有验证通过！")
            print("=" * 60)
        else:
            print("\n" + "=" * 60)
            print("部分验证失败")
            print("=" * 60)
            sys.exit(1)
        
    except Exception as e:
        print(f"✗ 验证出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)