#!/usr/bin/env python3
"""
测试异常检测功能，查看具体的错误信息
"""

import os
import sys
from comprehensive_visualizer import ComprehensiveVisualizer

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath('.'))

print("开始测试异常检测...")
print(f"当前工作目录: {os.getcwd()}")

try:
    # 使用input_data目录
    visualizer = ComprehensiveVisualizer(
        dataset_dir='input_data',
        use_cache=False
    )
    
    print("✓ 数据加载成功")
    print(f"✓ 加载了 {len(visualizer.raw_df)} 条记录")
    print(f"✓ 客户数量: {len(visualizer.raw_df['customer_id'].unique())}")
    print(f"✓ 月份: {sorted(visualizer.raw_df['month'].unique())}")
    
    # 运行异常检测
    print("\n开始异常检测...")
    all_results, significant, feature_names = visualizer._run_anomaly_detection()
    
    print(f"✓ 检测完成")
    print(f"✓ 全量结果: {len(all_results)}")
    print(f"✓ 显著异常: {len(significant)}")
    print(f"✓ 特征数量: {len(feature_names)}")
    
    # 计算行业分布
    print("\n计算行业分布...")
    industry_groups = visualizer._group_by_industry()
    print(f"✓ 行业数量: {len(industry_groups)}")
    for industry, stats in industry_groups.items():
        print(f"  - {industry}: 客户数={stats['total_customers']}, 异常数={stats['anomaly_count']}")
        if stats['total_customers'] > 0:
            rate = (stats['anomaly_count'] / stats['total_customers']) * 100
            print(f"    异常率: {rate:.1f}%")
    
    print("\n测试成功完成！")
    
except Exception as e:
    print(f"\n✗ 测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
