#!/usr/bin/env python3
"""
详细测试异常检测功能，查看具体的错误信息
"""

import os
import sys
import json
from datetime import datetime
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath('.'))

print("开始详细测试异常检测...")
print(f"当前工作目录: {os.getcwd()}")

dataset_dir = 'input_data'

print(f"\n使用数据集目录: {dataset_dir}")

# 列出数据集目录中的客户
try:
    customers = []
    for item in os.listdir(dataset_dir):
        customer_path = os.path.join(dataset_dir, item)
        if os.path.isdir(customer_path):
            customers.append(item)
    
    print(f"✓ 找到 {len(customers)} 个客户目录")
    print(f"✓ 客户列表: {sorted(customers)}")
    
    # 获取客户的月份
    if customers:
        customer_id = customers[0]
        customer_path = os.path.join(dataset_dir, customer_id)
        months = []
        for item in os.listdir(customer_path):
            month_path = os.path.join(customer_path, item)
            if os.path.isdir(month_path) and len(item) == 6 and item.isdigit():
                months.append(item)
        
        print(f"\n✓ 第一个客户 {customer_id} 的月份: {sorted(months)}")
    
    # 测试异常检测器
    print("\n初始化异常检测器...")
    detector = AnomalyDetector(dataset_dir=dataset_dir)
    
    # 使用前5个客户进行测试
    test_customers = customers[:5]
    print(f"\n使用前 {len(test_customers)} 个客户进行测试: {test_customers}")
    
    # 获取第一个客户的月份
    if test_customers:
        customer_id = test_customers[0]
        customer_path = os.path.join(dataset_dir, customer_id)
        months = []
        for item in os.listdir(customer_path):
            month_path = os.path.join(customer_path, item)
            if os.path.isdir(month_path) and len(item) == 6 and item.isdigit():
                months.append(item)
        
        if months:
            test_months = sorted(months)[:3]  # 使用前3个月份
            print(f"✓ 使用月份: {test_months}")
            
            # 测试数据预处理
            print("\n开始数据预处理...")
            from anomaly_detection_engine.src.data_processor import DataProcessor
            
            data_processor = DataProcessor()
            data_processor.config['data']['input_dir'] = dataset_dir
            data_processor.industry_mapping = data_processor._load_industry_mapping()
            
            features, data_result = data_processor.process_customer_batch(test_customers, test_months)
            
            print(f"✓ 数据预处理完成")
            print(f"✓ 成功处理: {data_result.processed_customers} 个客户")
            print(f"✓ 获得特征: {len(features)} 个")
            print(f"✓ 错误: {len(data_result.errors)}")
            print(f"✓ 警告: {len(data_result.warnings)}")
            
            if data_result.errors:
                print("\n错误信息:")
                for error in data_result.errors[:3]:
                    print(f"  - {error}")
            
            if data_result.warnings:
                print("\n警告信息:")
                for warning in data_result.warnings[:3]:
                    print(f"  - {warning}")
            
            # 测试特征工程
            if features:
                print("\n开始特征工程...")
                from anomaly_detection_engine.src.feature_engineering import FeatureEngineer
                
                feature_engineer = FeatureEngineer()
                config = AlgorithmConfig()
                
                feature_matrix, feature_names, preprocessing_info = feature_engineer.preprocess_features(features, config)
                
                print(f"✓ 特征工程完成")
                print(f"✓ 特征矩阵形状: {feature_matrix.shape}")
                print(f"✓ 特征名称: {feature_names}")
                print(f"✓ 聚合客户数: {len(preprocessing_info.get('customer_ids', []))}")
                
                # 测试聚类
                if feature_matrix.size > 0:
                    print("\n开始聚类分析...")
                    from anomaly_detection_engine.algorithms.clustering_algorithms import ClusteringAlgorithms
                    
                    clustering_algorithms = ClusteringAlgorithms()
                    
                    # 构造聚合后的特征对象列表
                    aggregated_customer_ids = preprocessing_info['customer_ids']
                    aggregated_features = []
                    for cid in aggregated_customer_ids:
                        # 找该客户的第一个月特征作为代表
                        rep = next((f for f in features if f.customer_id == cid), None)
                        if rep:
                            aggregated_features.append(rep)
                    
                    cluster_labels, clustering_results, clustering_info = clustering_algorithms.perform_clustering(
                        aggregated_features, config.clustering_algorithm
                    )
                    
                    print(f"✓ 聚类完成")
                    print(f"✓ 聚类数量: {len(clustering_results)}")
                    print(f"✓ 聚类标签: {cluster_labels}")
                    
                    # 测试异常检测
                    print("\n开始异常检测...")
                    from anomaly_detection_engine.algorithms.isolation_forest_detector import IsolationForestDetector
                    
                    anomaly_detector = IsolationForestDetector()
                    
                    anomaly_results = anomaly_detector.detect_anomalies_in_clusters(
                        feature_matrix, aggregated_features, cluster_labels, clustering_results,
                        contamination=config.contamination
                    )
                    
                    print(f"✓ 异常检测完成")
                    print(f"✓ 检测到 {len(anomaly_results)} 个异常")
                    
                    if anomaly_results:
                        print("\n异常结果:")
                        for i, result in enumerate(anomaly_results[:3]):
                            print(f"  {i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.3f}, 风险: {result.risk_level}")
                    
                    # 测试过滤显著异常
                    significant = anomaly_detector.filter_significant_anomalies(anomaly_results)
                    print(f"\n✓ 显著异常: {len(significant)}")
                    
                    if significant:
                        print("\n显著异常结果:")
                        for i, result in enumerate(significant[:3]):
                            print(f"  {i+1}. 客户: {result.customer_id}, 得分: {result.anomaly_score:.3f}, 风险: {result.risk_level}")
                    
                    # 测试行业获取
                    print("\n测试行业获取...")
                    from comprehensive_visualizer import ComprehensiveVisualizer
                    
                    visualizer = ComprehensiveVisualizer(
                        dataset_dir='input_data',
                        use_cache=False
                    )
                    
                    print(f"✓ 原始数据行数: {len(visualizer.raw_df)}")
                    print(f"✓ 客户数量: {len(visualizer.raw_df['customer_id'].unique())}")
                    
                    # 检查前几个客户的行业
                    test_customers = visualizer.raw_df['customer_id'].unique()[:3]
                    print(f"\n测试客户行业:")
                    for customer_id in test_customers:
                        industry = visualizer._get_customer_industry(customer_id)
                        print(f"  - {customer_id}: 行业={industry}")
                    
                    # 检查行业映射
                    print(f"\n行业映射状态:")
                    print(f"✓ 行业映射长度: {len(visualizer.industry_mapping)}")
                    
                    # 测试分组
                    print("\n测试行业分组...")
                    industry_groups = visualizer._group_by_industry()
                    print(f"✓ 行业数量: {len(industry_groups)}")
                    for industry, stats in industry_groups.items():
                        print(f"  - {industry}: 客户数={stats['total_customers']}, 异常数={stats['anomaly_count']}")
                        if stats['total_customers'] > 0:
                            rate = (stats['anomaly_count'] / stats['total_customers']) * 100
                            print(f"    异常率: {rate:.1f}%")

    print("\n详细测试完成！")
    
except Exception as e:
    print(f"\n✗ 测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
