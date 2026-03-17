#!/usr/bin/env python3
"""
创建大规模测试数据集 - 1000+客户，包含正常和异常样本
用于验证异常检测算法的有效性
"""

import os
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import json


from anomaly_detection_engine.mock_data.generator import MockDataGenerator

def main():
    """主函数 - 使用升级后的生成器生成 12 个月数据"""
    print("大规模测试数据集生成器 (升级版 - 12个月时序数据)")
    print("="*60)

    # 创建生成器
    generator = MockDataGenerator()
    
    # 修改配置以生成 12 个月
    months = [f"2024{str(m).zfill(2)}" for m in range(1, 13)]
    generator.output_dir = 'anomaly_detection_engine/mock_data/large_test'
    
    # 生成 1100 个客户的测试数据
    result = generator.generate_customers(
        num_customers=1100,
        months=months,
        include_anomalies=True
    )

    print("\n数据集生成完成！")
    print(f"生成客户数: {result['total_customers']}")
    print(f"异常客户数: {result['anomaly_customers']}")
    print(f"月份范围: {months[0]} - {months[-1]}")
    print(f"数据目录: {result['output_directory']}")
    
    # 扫描并保存统计信息 (复用之前的逻辑)
    stats_file = os.path.join(result['output_directory'], 'dataset_stats.json')
    industry_dist = {}
    anomaly_dist = {'normal': 0}
    
    print("正在扫描数据集生成统计报告...")
    for customer_id in os.listdir(result['output_directory']):
        if not customer_id.startswith(('MOCK')): # MockDataGenerator 默认前缀是 MOCK
            continue
            
        profile_path = os.path.join(result['output_directory'], customer_id, months[0], '用户档案.csv')
        if os.path.exists(profile_path):
            df = pd.read_csv(profile_path, encoding='utf-8')
            if not df.empty:
                row = df.iloc[0]
                industry = row.get('用电类别', '未知')
                industry_dist[industry] = industry_dist.get(industry, 0) + 1
                
                # 检查是否是异常 (MockDataGenerator 内部逻辑)
                # 注意：MockDataGenerator 目前没有在 CSV 里写 _is_anomaly，
                # 我们通过 ID 前缀或者逻辑判断，或者直接信任生成器的统计。
                # 为了简化，我们直接输出生成器的结果。
    
    print(f"产业分布: {industry_dist}")


if __name__ == "__main__":
    main()
