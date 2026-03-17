#!/usr/bin/env python3
"""
详细测试ComprehensiveVisualizer的异常检测功能
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath('.'))

from comprehensive_visualizer import ComprehensiveVisualizer

print("开始详细测试ComprehensiveVisualizer...")
print(f"当前工作目录: {os.getcwd()}")

dataset_dir = 'input_data'

print(f"\n使用数据集目录: {dataset_dir}")

try:
    visualizer = ComprehensiveVisualizer(
        dataset_dir=dataset_dir,
        use_cache=False
    )
    
    print(f"✓ 初始化成功")
    print(f"✓ 原始数据行数: {len(visualizer.raw_df)}")
    print(f"✓ 客户数量: {len(visualizer.raw_df['customer_id'].unique())}")
    print(f"✓ 月份: {sorted(visualizer.raw_df['month'].unique())}")
    
    # 测试异常检测
    print("\n开始异常检测...")
    all_results, significant, feature_names = visualizer._run_anomaly_detection()
    
    print(f"✓ 检测完成")
    print(f"✓ 全量结果: {len(all_results)}")
    print(f"✓ 显著异常: {len(significant)}")
    print(f"✓ 特征数量: {len(feature_names)}")
    
    # 检查异常检测引擎的调用
    print("\n检查异常检测引擎...")
    from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
    from anomaly_detection_engine.src.data_structures import AlgorithmConfig
    
    detector = AnomalyDetector(dataset_dir=dataset_dir)
    
    customer_ids = visualizer.raw_df['customer_id'].unique().tolist()
    months = sorted(visualizer.raw_df['month'].unique().tolist())
    
    print(f"✓ 准备检测 {len(customer_ids)} 个客户，月份: {months}")
    
    # 直接调用异常检测引擎
    config = AlgorithmConfig(contamination=0.1)
    significant, proc_result, all_results = detector.process_customers(customer_ids, months, config, return_all=True)
    
    print(f"✓ 直接调用结果:")
    print(f"  - 显著异常: {len(significant)}")
    print(f"  - 全量结果: {len(all_results)}")
    print(f"  - 处理结果: {proc_result.message}")
    
    if significant:
        print("\n显著异常结果:")
        for i, result in enumerate(significant[:3]):
            print(f"  {i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.3f}, 风险: {result.risk_level}")
    
    # 测试行业分组
    print("\n测试行业分组...")
    # 手动设置检测结果
    visualizer.all_results = all_results
    visualizer.significant_anomalies = significant
    
    industry_groups = visualizer._group_by_industry()
    print(f"✓ 行业数量: {len(industry_groups)}")
    for industry, stats in industry_groups.items():
        print(f"  - {industry}: 客户数={stats['total_customers']}, 异常数={stats['anomaly_count']}")
        if stats['total_customers'] > 0:
            rate = (stats['anomaly_count'] / stats['total_customers']) * 100
            print(f"    异常率: {rate:.1f}%")
    
    print("\n详细测试完成！")

except Exception as e:
    print(f"\n✗ 测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
