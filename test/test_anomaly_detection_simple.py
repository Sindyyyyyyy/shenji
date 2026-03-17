#!/usr/bin/env python3
"""
测试异常检测流程，找出为什么没有检测出异常
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_processor import DataProcessor


def test_anomaly_detection():
    """测试异常检测流程"""
    print("=" * 60)
    print("开始测试异常检测流程")
    print("=" * 60)
    
    # 1. 设置数据集路径
    dataset_dir = "input_data"
    print(f"测试数据集: {dataset_dir}")
    
    # 2. 创建异常检测器
    try:
        print("\n正在创建异常检测器...")
        detector = AnomalyDetector(dataset_dir=dataset_dir)
        print(f"异常检测器初始化完成，数据集目录: {detector.config['data']['input_dir']}")
        
        # 3. 执行异常检测
        print("\n正在执行异常检测...")
        # 获取客户ID和月份
        # 先获取所有客户目录
        customer_ids = []
        months = []
        
        if os.path.exists(dataset_dir):
            # 获取所有客户目录
            for item in os.listdir(dataset_dir):
                item_path = os.path.join(dataset_dir, item)
                if os.path.isdir(item_path) and item.startswith("TEST"):
                    customer_ids.append(item)
                    # 获取月份
                    for month_item in os.listdir(item_path):
                        month_path = os.path.join(item_path, month_item)
                        if os.path.isdir(month_path):
                            months.append(month_item)
        
        if not customer_ids:
            print("未找到客户数据！")
            return
        
        # 去重并排序
        customer_ids = sorted(list(set(customer_ids)))
        months = sorted(list(set(months)))
        
        print(f"找到 {len(customer_ids)} 个客户")
        print(f"找到 {len(months)} 个月份: {months}")
        
        # 执行异常检测
        significant_anomalies, processing_result, all_anomalies = detector.process_customers(
            customer_ids, months, return_all=True
        )
        print(f"检测完成，显著异常: {len(significant_anomalies)}, 全量异常: {len(all_anomalies) if all_anomalies else 0}")
        print(f"处理结果: {processing_result.message}")
        
        # 4. 分析异常结果
        if all_anomalies:
            print("\n异常结果分析:")
            # 按异常得分排序
            sorted_results = sorted(all_anomalies, key=lambda x: x.anomaly_score, reverse=True)
            
            # 打印前10个异常
            print("\n前10个异常:")
            for i, result in enumerate(sorted_results[:10]):
                print(f"{i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.4f}, ")
                print(f"   置信度: {result.confidence:.4f}, 风险等级: {result.risk_level}")
            
            # 统计各风险等级的数量
            risk_counts = {}
            for result in all_anomalies:
                risk_counts[result.risk_level] = risk_counts.get(result.risk_level, 0) + 1
            print("\n风险等级分布:")
            for risk, count in risk_counts.items():
                print(f"{risk}: {count} ({count/len(all_anomalies)*100:.1f}%)")
            
            # 统计异常得分分布
            scores = [r.anomaly_score for r in all_anomalies]
            print(f"\n异常得分分布:")
            print(f"均值: {np.mean(scores):.4f}")
            print(f"标准差: {np.std(scores):.4f}")
            print(f"最大值: {np.max(scores):.4f}")
            print(f"最小值: {np.min(scores):.4f}")
            
            # 分析显著异常
            if significant_anomalies:
                print(f"\n显著异常分析: {len(significant_anomalies)} 个显著异常")
                # 打印显著异常
                print("\n显著异常:")
                for i, result in enumerate(significant_anomalies):
                    print(f"{i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.4f}, ")
                    print(f"   置信度: {result.confidence:.4f}, 风险等级: {result.risk_level}")
            else:
                print("\n未检测到显著异常！")
                # 检查筛选条件
                print("\n检查筛选条件:")
                print("- 最小异常得分: 0.3")
                print("- 最小置信度: 0.5")
                print("- 风险等级: high, medium")
                
                # 检查哪些异常接近阈值
                close_to_threshold = []
                for result in all_anomalies:
                    if result.anomaly_score >= 0.25 or result.confidence >= 0.45:
                        close_to_threshold.append(result)
                
                if close_to_threshold:
                    print(f"\n接近阈值的异常 ({len(close_to_threshold)} 个):")
                    for i, result in enumerate(close_to_threshold[:5]):
                        print(f"{i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.4f}, ")
                        print(f"   置信度: {result.confidence:.4f}, 风险等级: {result.risk_level}")
        else:
            print("\n未检测到任何异常！")
            
    except Exception as e:
        print(f"异常检测失败: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)


if __name__ == "__main__":
    test_anomaly_detection()