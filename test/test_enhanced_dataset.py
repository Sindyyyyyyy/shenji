#!/usr/bin/env python3
"""
测试增强型数据集的异常检测
"""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.abspath('.'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector


def test_enhanced_dataset():
    """测试增强型数据集"""
    print("="*60)
    print("测试增强型数据集的异常检测")
    print("="*60)
    
    dataset_dir = "anomaly_detection_engine/mock_data/enhanced_data"
    print(f"数据集路径: {dataset_dir}")
    
    if not os.path.exists(dataset_dir):
        print(f"❌ 数据集不存在")
        return
    
    try:
        detector = AnomalyDetector(dataset_dir=dataset_dir)
        
        customer_ids = []
        months = []
        
        for item in os.listdir(dataset_dir):
            item_path = os.path.join(dataset_dir, item)
            if os.path.isdir(item_path) and item.startswith("ENH"):
                customer_ids.append(item)
                for month_item in os.listdir(item_path):
                    month_path = os.path.join(item_path, month_item)
                    if os.path.isdir(month_path):
                        months.append(month_item)
        
        if not customer_ids:
            print(f"❌ 未找到客户数据")
            return
        
        customer_ids = sorted(list(set(customer_ids)))
        months = sorted(list(set(months)))
        
        print(f"客户数: {len(customer_ids)}")
        print(f"月份数: {len(months)}")
        print(f"月份: {months}")
        
        significant_anomalies, processing_result, all_anomalies = detector.process_customers(
            customer_ids, months, return_all=True
        )
        
        print(f"\n检测结果:")
        print(f"显著异常: {len(significant_anomalies)}")
        print(f"全量异常: {len(all_anomalies) if all_anomalies else 0}")
        print(f"异常率: {(len(all_anomalies) / len(customer_ids) * 100):.2f}%" if all_anomalies else "0%")
        
        if all_anomalies:
            scores = [r.anomaly_score for r in all_anomalies]
            print(f"\n异常得分统计:")
            print(f"  均值: {np.mean(scores):.4f}")
            print(f"  标准差: {np.std(scores):.4f}")
            print(f"  最大值: {np.max(scores):.4f}")
            print(f"  最小值: {np.min(scores):.4f}")
            
            risk_counts = {}
            for result in all_anomalies:
                risk_counts[result.risk_level] = risk_counts.get(result.risk_level, 0) + 1
            print(f"\n风险等级分布: {risk_counts}")
            
            print(f"\n前10个异常客户:")
            sorted_results = sorted(all_anomalies, key=lambda x: x.anomaly_score, reverse=True)
            for i, result in enumerate(sorted_results[:10]):
                print(f"{i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.4f}, "
                      f"置信度: {result.confidence:.4f}, 风险等级: {result.risk_level}")
        
        print(f"\n{'='*60}")
        print("测试完成！")
        print(f"{'='*60}")
        
    except Exception as e:
        print(f"❌ 检测失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_enhanced_dataset()
