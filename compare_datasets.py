#!/usr/bin/env python3
"""
对比四个数据集的异常检测结果
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from pathlib import Path

sys.path.insert(0, os.path.abspath('.'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector


def test_dataset(dataset_dir, dataset_name):
    """测试单个数据集"""
    print(f"\n{'='*60}")
    print(f"测试数据集: {dataset_name}")
    print(f"路径: {dataset_dir}")
    print(f"{'='*60}")
    
    if not os.path.exists(dataset_dir):
        print(f"❌ 数据集不存在")
        return None
    
    try:
        detector = AnomalyDetector(dataset_dir=dataset_dir)
        
        customer_ids = []
        months = []
        
        for item in os.listdir(dataset_dir):
            item_path = os.path.join(dataset_dir, item)
            if os.path.isdir(item_path):
                customer_ids.append(item)
                for month_item in os.listdir(item_path):
                    month_path = os.path.join(item_path, month_item)
                    if os.path.isdir(month_path):
                        months.append(month_item)
        
        if not customer_ids:
            print(f"❌ 未找到客户数据")
            return None
        
        customer_ids = sorted(list(set(customer_ids)))
        months = sorted(list(set(months)))
        
        print(f"客户数: {len(customer_ids)}")
        print(f"月份数: {len(months)}")
        
        significant_anomalies, processing_result, all_anomalies = detector.process_customers(
            customer_ids, months, return_all=True
        )
        
        print(f"\n检测结果:")
        print(f"显著异常: {len(significant_anomalies)}")
        print(f"全量异常: {len(all_anomalies) if all_anomalies else 0}")
        
        if all_anomalies:
            scores = [r.anomaly_score for r in all_anomalies]
            print(f"异常得分统计:")
            print(f"  均值: {np.mean(scores):.4f}")
            print(f"  标准差: {np.std(scores):.4f}")
            print(f"  最大值: {np.max(scores):.4f}")
            print(f"  最小值: {np.min(scores):.4f}")
            
            risk_counts = {}
            for result in all_anomalies:
                risk_counts[result.risk_level] = risk_counts.get(result.risk_level, 0) + 1
            print(f"风险等级分布: {risk_counts}")
        
        return {
            'dataset_name': dataset_name,
            'customer_count': len(customer_ids),
            'month_count': len(months),
            'significant_anomalies': len(significant_anomalies),
            'all_anomalies': len(all_anomalies) if all_anomalies else 0,
            'scores': [r.anomaly_score for r in all_anomalies] if all_anomalies else []
        }
        
    except Exception as e:
        print(f"❌ 检测失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """主函数"""
    print("="*60)
    print("对比四个数据集的异常检测结果")
    print("="*60)
    
    datasets = [
        {
            'path': 'anomaly_detection_engine/mock_data/industry_data',
            'name': '行业分类数据（1250客户）'
        },
        {
            'path': 'anomaly_detection_engine/mock_data/large_test',
            'name': '测试数据（large_test）'
        },
        {
            'path': 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries',
            'name': '大规模数据集（3097客户）'
        },
        {
            'path': 'input_data',
            'name': '输入数据（input_data）'
        }
    ]
    
    results = []
    
    for dataset in datasets:
        result = test_dataset(dataset['path'], dataset['name'])
        if result:
            results.append(result)
    
    print(f"\n{'='*60}")
    print("汇总对比")
    print(f"{'='*60}")
    
    print(f"\n{'数据集':<40} {'客户数':<8} {'显著异常':<8} {'全量异常':<8}")
    print("-"*70)
    
    for result in results:
        print(f"{result['dataset_name']:<40} {result['customer_count']:<8} {result['significant_anomalies']:<8} {result['all_anomalies']:<8}")
    
    print(f"\n{'='*60}")
    print("异常率对比")
    print(f"{'='*60}")
    
    for result in results:
        anomaly_rate = (result['all_anomalies'] / result['customer_count']) * 100 if result['customer_count'] > 0 else 0
        print(f"{result['dataset_name']}: {anomaly_rate:.2f}%")
    
    print(f"\n{'='*60}")
    print("测试完成！")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
