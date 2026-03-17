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
    
    # 2. 创建数据处理器
    # 创建默认配置
    default_config = {
        'data': {
            'input_dir': dataset_dir
        },
        'features': {
            'required': ['total_consumption', 'total_fee']
        },
        'processing': {
            'enable_validation': True
        },
        'logging': {
            'level': 'INFO'
        }
    }
    
    # 保存临时配置文件
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(default_config, f)
        temp_config_path = f.name
    
    try:
        data_processor = DataProcessor(temp_config_path)
        print(f"数据处理器初始化完成，输入目录: {data_processor.config['data']['input_dir']}")
        
        # 3. 加载数据
        try:
            print("\n正在加载数据...")
            # 加载行业映射
            data_processor.industry_mapping = data_processor._load_industry_mapping()
            print(f"行业映射加载完成，共 {len(data_processor.industry_mapping)} 个客户")
        
            # 加载客户特征
            customer_features = data_processor.load_customer_features()
            print(f"加载完成，共 {len(customer_features)} 个客户特征")
        
            # 统计客户数量
            customer_ids = set()
            months = set()
            for feature in customer_features:
                customer_ids.add(feature.customer_id)
                months.add(feature.month)
            print(f"唯一客户数: {len(customer_ids)}")
            print(f"唯一月份数: {len(months)}")
            print(f"月份: {sorted(months)}")
        
            # 检查数据分布
            consumptions = []
            fees = []
            for feature in customer_features:
                consumptions.append(feature.total_consumption)
                fees.append(feature.total_fee)
            
            print(f"\n数据分布:")
            print(f"用电量均值: {np.mean(consumptions):.2f}")
            print(f"用电量标准差: {np.std(consumptions):.2f}")
            print(f"用电量最大值: {np.max(consumptions):.2f}")
            print(f"用电量最小值: {np.min(consumptions):.2f}")
            print(f"电费均值: {np.mean(fees):.2f}")
            print(f"电费标准差: {np.std(fees):.2f}")
            
            # 提取客户ID和月份列表
            customer_id_list = sorted(customer_ids)
            month_list = sorted(months)
            
        except Exception as e:
            print(f"加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # 4. 创建异常检测器
    try:
        print("\n正在创建异常检测器...")
        detector = AnomalyDetector(dataset_dir=dataset_dir)
        
        # 5. 执行异常检测
        print("\n正在执行异常检测...")
        significant_anomalies, processing_result, all_anomalies = detector.process_customers(
            customer_id_list, month_list, return_all=True
        )
        print(f"检测完成，显著异常: {len(significant_anomalies)}, 全量异常: {len(all_anomalies) if all_anomalies else 0}")
        print(f"处理结果: {processing_result.message}")
        
        # 6. 分析异常结果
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

    # 清理临时配置文件
    if 'temp_config_path' in locals() and os.path.exists(temp_config_path):
        os.unlink(temp_config_path)
        print(f"临时配置文件已清理: {temp_config_path}")


if __name__ == "__main__":
    test_anomaly_detection()