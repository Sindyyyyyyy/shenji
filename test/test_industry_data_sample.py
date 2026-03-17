#!/usr/bin/env python3
"""
测试行业分类数据的异常检测（只测试前100个客户）
"""

import os
import sys
import numpy as np
import pandas as pd
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector

# 测试行业分类数据
dataset_dir = "anomaly_detection_engine/mock_data/industry_data"
print(f"测试数据集: {dataset_dir}")
print(f"数据集是否存在: {os.path.exists(dataset_dir)}")

# 获取前100个客户目录
customer_dirs = []
for customer_dir in os.listdir(dataset_dir):
    if os.path.isdir(os.path.join(dataset_dir, customer_dir)):
        customer_dirs.append(customer_dir)
    if len(customer_dirs) >= 100:
        break

print(f"\n测试前100个客户: {len(customer_dirs)}")
print(f"客户列表: {customer_dirs[:10]}...")

# 创建异常检测器
detector = AnomalyDetector(dataset_dir=dataset_dir)

# 执行异常检测
print("\n开始执行异常检测...")
try:
    # 执行检测
    significant, proc_result, all_results = detector.process_customers(
        customer_dirs, 
        ['202401', '202402', '202403'],  # 只使用前3个月的数据
        return_all=True
    )
    
    # 统计结果
    total_customers = len(all_results)
    anomaly_count = len(significant)
    
    print(f"\n测试结果:")
    print(f"总客户数: {total_customers}")
    print(f"异常客户数: {anomaly_count}")
    if total_customers > 0:
        anomaly_rate = (anomaly_count / total_customers) * 100
        print(f"异常率: {anomaly_rate:.2f}%")
    else:
        print("异常率: 0%")
    
    print(f"\n测试完成!")

except Exception as e:
    print(f"测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
