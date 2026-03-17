#!/usr/bin/env python3
"""
测试增强型异常数据的异常检测
"""

import os
import sys
from comprehensive_visualizer import ComprehensiveVisualizer

# 测试增强型异常数据
dataset_dir = "anomaly_detection_engine/mock_data/enhanced_data"
print(f"测试数据集: {dataset_dir}")
print(f"数据集是否存在: {os.path.exists(dataset_dir)}")

# 强制重新运行异常检测，不使用缓存
visualizer = ComprehensiveVisualizer(
    dataset_dir=dataset_dir,
    use_cache=False
)

# 统计结果
industry_groups = visualizer._group_by_industry()
total_customers = sum(g['total_customers'] for g in industry_groups.values())
anomaly_count = sum(g['anomaly_count'] for g in industry_groups.values())
high_risk_count = sum(g['high_risk_count'] for g in industry_groups.values())

print(f"\n测试结果:")
print(f"总客户数: {total_customers}")
print(f"异常客户数: {anomaly_count}")
print(f"高风险客户数: {high_risk_count}")
if total_customers > 0:
    anomaly_rate = (anomaly_count / total_customers) * 100
    print(f"异常率: {anomaly_rate:.2f}%")
else:
    print("异常率: 0%")

print(f"\n行业分布:")
for industry_name, data in industry_groups.items():
    total = data['total_customers']
    anomaly = data['anomaly_count']
    rate = (anomaly / total * 100) if total > 0 else 0
    print(f"{industry_name}: {total}个客户, {anomaly}个异常 ({rate:.2f}%)")

print(f"\n测试完成!")
