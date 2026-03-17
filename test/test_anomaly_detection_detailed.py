#!/usr/bin/env python3
"""
异常检测算法详细测试脚本

专门测试异常检测算法的有效性，调整参数确保能够检测到异常。
"""

import sys
import os

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig


def test_anomaly_detection_with_known_anomalies():
    """测试已知异常情况下的异常检测"""
    print("=" * 60)
    print("测试异常检测算法有效性")
    print("=" * 60)

    # 初始化异常检测器
    detector = AnomalyDetector()

    # 配置算法参数 - 调整contamination参数和聚类数量
    config = AlgorithmConfig(
        clustering_algorithm='kmeans',
        anomaly_algorithm='isolation_forest',
        contamination=0.1,  # 设置为10%，强制检测异常
        n_clusters=3  # 固定聚类数量为3，确保每个聚类有足够样本
    )

    # 使用现有的模拟数据目录
    data_dir = 'anomaly_detection_engine/mock_data/generated'

    # 修改配置，让数据处理器从模拟数据目录读取
    original_config = detector.data_processor.config.copy()
    detector.data_processor.config['data']['input_dir'] = data_dir

    try:
        # 获取客户列表
        customers = detector.data_processor.get_available_customers()
        print(f"发现 {len(customers)} 个客户")

        # 选择前20个客户进行测试
        test_customers = customers[:20]
        test_months = ['202401']

        print(f"测试客户: {len(test_customers)} 个")
        print(f"测试月份: {test_months}")

        # 执行异常检测
        print("\n执行异常检测...")
        anomalies, result = detector.process_customers(test_customers, test_months, config)

        print("\n结果统计:")
        print(f"  处理客户数: {result.processed_customers}")
        print(f"  生成聚类数: {result.clusters_created}")
        print(f"  发现异常数: {result.anomalies_found}")

        if anomalies:
            print(f"\n检测到的异常 ({len(anomalies)} 个):")
            for i, anomaly in enumerate(anomalies[:10]):  # 显示前10个
                print(f"  {i+1}. {anomaly.customer_id}: 得分={anomaly.anomaly_score:.3f}, "
                      f"风险={anomaly.risk_level}, 聚类={anomaly.cluster_id}")

            # 统计风险等级分布
            risk_levels = {}
            for anomaly in anomalies:
                risk_levels[anomaly.risk_level] = risk_levels.get(anomaly.risk_level, 0) + 1

            print("\n风险等级分布:")
            for level, count in risk_levels.items():
                print(f"  {level.upper()}: {count} 个")

            # 生成报告
            print("\n生成检测报告...")
            report = detector.generate_anomaly_report(anomalies, 'markdown')
            print("报告生成完成")

            # 保存结果
            save_path = detector.save_results(anomalies, [], result)
            print(f"结果已保存: {save_path}")

        else:
            print("未检测到异常")

        # 分析检测性能
        print("\n性能分析:")
        if result.processed_customers > 0:
            detection_rate = result.anomalies_found / result.processed_customers
            print(f"  异常检测率: {detection_rate:.1%}")

            # 理论异常客户数（5%）
            expected_anomalies = int(len(test_customers) * 0.05)
            print(f"  理论异常客户数: {expected_anomalies}")
            print(f"  检测准确性: {result.anomalies_found / max(expected_anomalies, 1):.1%}")

    except Exception as e:
        print(f"测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        # 恢复原始配置
        detector.data_processor.config = original_config


def test_different_contamination_values():
    """测试不同contamination参数的效果"""
    print("\n" + "=" * 60)
    print("测试不同contamination参数的效果")
    print("=" * 60)

    detector = AnomalyDetector()
    data_dir = 'anomaly_detection_engine/mock_data/generated'

    # 修改配置
    original_config = detector.data_processor.config.copy()
    detector.data_processor.config['data']['input_dir'] = data_dir

    try:
        customers = detector.data_processor.get_available_customers()
        test_customers = customers[:50]
        test_months = ['202401']

        contamination_values = [0.05, 0.1, 0.15, 0.2, 'auto']

        print(f"测试客户数: {len(test_customers)}")
        print(f"contamination参数测试: {contamination_values}")

        results = []

        for contamination in contamination_values:
            print(f"\n测试 contamination = {contamination}:")

            config = AlgorithmConfig(
                clustering_algorithm='kmeans',
                anomaly_algorithm='isolation_forest',
                contamination=contamination
            )

            anomalies, result = detector.process_customers(test_customers, test_months, config)

            detection_rate = result.anomalies_found / len(test_customers) if test_customers else 0

            print(f"  发现异常: {result.anomalies_found}")
            print(f"  检测率: {detection_rate:.1%}")

            results.append({
                'contamination': contamination,
                'anomalies_found': result.anomalies_found,
                'detection_rate': detection_rate
            })

        print("\n参数对比结果:")
        print("contamination | 异常数 | 检测率")
        print("-" * 30)
        for result in results:
            print(f"{str(result['contamination']):<12} | {result['anomalies_found']:<6} | {result['detection_rate']:.1%}")

    except Exception as e:
        print(f"测试失败: {str(e)}")

    finally:
        detector.data_processor.config = original_config


if __name__ == "__main__":
    # 测试异常检测有效性
    test_anomaly_detection_with_known_anomalies()

    # 测试不同参数效果
    test_different_contamination_values()

    print("\n" + "=" * 60)
    print("异常检测详细测试完成")
    print("=" * 60)
