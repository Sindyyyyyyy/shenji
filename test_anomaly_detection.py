#!/usr/bin/env python3
"""
测试异常检测算法的异常率控制
"""

import time
import os
import numpy as np
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig

# 测试异常检测算法
def test_anomaly_detection():
    print("=== 测试异常检测算法的异常率控制 ===")
    start_time = time.time()
    
    # 创建异常检测器实例
    detector = AnomalyDetector(dataset_dir='converted_data')
    
    # 获取客户ID和月份列表
    dataset_dir = 'converted_data'
    customer_ids = []
    months = []
    
    # 收集客户ID
    if os.path.exists(dataset_dir):
        for item in os.listdir(dataset_dir):
            item_path = os.path.join(dataset_dir, item)
            if os.path.isdir(item_path):
                customer_ids.append(item)
                # 收集月份
                for month in os.listdir(item_path):
                    month_path = os.path.join(item_path, month)
                    if os.path.isdir(month_path):
                        months.append(month)
                        break  # 只需要一个月份
    
    print(f"找到 {len(customer_ids)} 个客户")
    print(f"使用月份: {months[:3]}...")
    
    # 限制测试客户数量，避免处理时间过长
    test_customers = customer_ids[:1000]  # 测试1000个客户
    print(f"测试 {len(test_customers)} 个客户")
    
    # 创建算法配置
    config = AlgorithmConfig(contamination=0.01)  # 明确设置异常率为1%
    
    # 处理客户数据
    print("开始处理客户数据...")
    significant, proc_result, all_results = detector.process_customers(
        test_customers, 
        months[:3],  # 使用前3个月份
        config, 
        return_all=True
    )
    
    # 打印中间结果
    print(f"\n中间结果:")
    print(f"全量异常结果数: {len(all_results)}")
    print(f"显著异常结果数: {len(significant)}")
    
    # 打印前几个全量异常结果
    print("\n前5个全量异常结果:")
    for i, result in enumerate(all_results[:5]):
        print(f"{i+1}. 客户ID: {result.customer_id}")
        print(f"   异常得分: {result.anomaly_score:.3f}")
        print(f"   置信度: {result.confidence:.3f}")
        print(f"   风险等级: {result.risk_level}")
        print()
    
    # 计算异常率
    total_customers = len(test_customers)
    anomaly_count = len(significant)
    anomaly_rate = (anomaly_count / total_customers) * 100
    
    print(f"\n测试结果:")
    print(f"总客户数: {total_customers}")
    print(f"异常客户数: {anomaly_count}")
    print(f"异常率: {anomaly_rate:.2f}%")
    
    # 检查是否控制在1%以内
    if anomaly_rate <= 1.0:
        print("✅ 异常率控制在1%以内，符合要求")
    else:
        print("❌ 异常率超过1%，需要进一步调整")
    
    # 显示前几个异常客户的详细信息
    print("\n前5个异常客户:")
    for i, result in enumerate(significant[:5]):
        print(f"{i+1}. 客户ID: {result.customer_id}")
        print(f"   异常得分: {result.anomaly_score:.3f}")
        print(f"   置信度: {result.confidence:.3f}")
        print(f"   风险等级: {result.risk_level}")
        print(f"   异常解释: {result.explanation}")
        print()
    
    elapsed_time = time.time() - start_time
    print(f"处理时间: {elapsed_time:.2f} 秒")

if __name__ == '__main__':
    test_anomaly_detection()
