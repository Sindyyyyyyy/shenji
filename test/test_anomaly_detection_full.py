#!/usr/bin/env python3
"""
完整的异常检测测试脚本
验证异常检测算法在模拟数据上的表现
"""

import os
import sys
import json
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig

# 测试生成的模拟数据
dataset_dir = 'anomaly_detection_engine/mock_data/generated'

print("\n" + "="*60)
print("🔍 开始完整异常检测测试")
print("="*60)
print(f"数据集目录: {dataset_dir}")

# 检查目录是否存在
if not os.path.exists(dataset_dir):
    print(f"❌ 数据集目录不存在: {dataset_dir}")
    sys.exit(1)

# 列出目录中的客户数量
customer_ids = [d for d in os.listdir(dataset_dir) if os.path.isdir(os.path.join(dataset_dir, d))]
print(f"\n📊 数据统计:")
print(f"总客户数: {len(customer_ids)}")

# 初始化异常检测器
try:
    print("\n🚀 初始化异常检测器...")
    detector = AnomalyDetector(dataset_dir=dataset_dir)
    print("✅ 异常检测器初始化成功")
except Exception as e:
    print(f"❌ 初始化异常检测器失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试前100个客户
if len(customer_ids) > 100:
    test_customers = customer_ids[:100]
    print(f"\n🎯 测试前100个客户 (共{len(customer_ids)}个)")
else:
    test_customers = customer_ids
    print(f"\n🎯 测试所有{len(customer_ids)}个客户")

# 设置月份
months = ['202401', '202402', '202403']
print(f"📅 测试月份: {months}")

# 执行异常检测
try:
    print("\n🔄 执行异常检测...")
    config = AlgorithmConfig(contamination=0.1)  # 10% 异常率
    significant, proc_result, all_results = detector.process_customers(test_customers, months, config, return_all=True)
    
    print("\n📋 检测结果:")
    print(f"处理结果: {'成功' if proc_result.success else '失败'}")
    print(f"处理客户数: {proc_result.processed_customers}")
    print(f"发现异常数: {proc_result.anomalies_found}")
    print(f"生成聚类数: {proc_result.clusters_created}")
    print(f"处理时间: {proc_result.processing_time:.2f}秒")
    
    print(f"\n🎯 显著异常: {len(significant)}")
    print(f"📊 全量检测结果: {len(all_results)}")
    
    # 分析显著异常
    if significant:
        print("\n🔍 显著异常分析:")
        significant.sort(key=lambda x: x.anomaly_score, reverse=True)
        
        # 统计风险等级
        risk_counts = {}
        for anomaly in significant:
            risk_counts[anomaly.risk_level] = risk_counts.get(anomaly.risk_level, 0) + 1
        
        print(f"风险等级分布: {risk_counts}")
        
        # 显示前10个异常
        print("\n🏆 前10个异常客户:")
        for i, anomaly in enumerate(significant[:10]):
            print(f"{i+1}. 客户: {anomaly.customer_id}")
            print(f"   异常得分: {anomaly.anomaly_score:.4f}")
            print(f"   置信度: {anomaly.confidence:.4f}")
            print(f"   风险等级: {anomaly.risk_level}")
            print()
    else:
        print("\n⚠️ 未检测到显著异常")
        
    # 分析全量结果
    if all_results:
        print("\n📊 全量结果分析:")
        scores = [r.anomaly_score for r in all_results]
        confidences = [r.confidence for r in all_results]
        
        print(f"平均异常得分: {sum(scores)/len(scores):.4f}")
        print(f"平均置信度: {sum(confidences)/len(confidences):.4f}")
        print(f"最高异常得分: {max(scores):.4f}")
        print(f"最低异常得分: {min(scores):.4f}")
        
        # 统计风险等级
        all_risk_counts = {}
        for result in all_results:
            all_risk_counts[result.risk_level] = all_risk_counts.get(result.risk_level, 0) + 1
        
        print(f"\n全量风险等级分布: {all_risk_counts}")
        
        # 计算异常率
        total_count = len(all_results)
        anomaly_count = len([r for r in all_results if r.risk_level in ['high', 'medium']])
        anomaly_rate = (anomaly_count / total_count * 100) if total_count > 0 else 0
        print(f"\n异常率: {anomaly_rate:.1f}% ({anomaly_count}/{total_count})")
        
except Exception as e:
    print(f"\n❌ 执行异常检测失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("✅ 测试完成")
print("="*60)
