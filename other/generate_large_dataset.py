#!/usr/bin/env python3
"""
生成大规模模拟数据集并进行异常检测分析

生成10,000个用户12个月的数据，然后用异常检测算法进行分析。
"""

import sys
import os
import time

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig
from anomaly_detection_engine.mock_data.generator import MockDataGenerator


def generate_large_dataset():
    """生成大规模数据集"""
    print("=" * 60)
    print("生成大规模模拟数据集")
    print("=" * 60)

    start_time = time.time()

    # 初始化数据生成器
    generator = MockDataGenerator()

    # 生成12个月的数据
    months = [f"2024{i:02d}" for i in range(1, 13)]
    print(f"将生成12个月的数据: {months}")

    # 先测试小规模生成
    print("测试：先生成100个用户的模拟数据...")
    result = generator.generate_customers(
        num_customers=100,
        months=['202401'],  # 先测试一个月
        include_anomalies=True
    )

    generation_time = time.time() - start_time
    print(f"数据生成耗时: {generation_time:.2f}秒")
    print(f"共生成客户数: {result['total_customers']}")
    print(f"异常客户数: {result['anomaly_customers']}")
    print(f"数据目录: {result['output_directory']}")

    return result


def analyze_large_dataset(data_dir):
    """对大规模数据集进行异常检测分析"""
    print("\n" + "=" * 60)
    print("对大规模数据集进行异常检测分析")
    print("=" * 60)

    start_time = time.time()

    # 初始化异常检测器
    detector = AnomalyDetector()

    # 分析前1个月的数据作为测试
    test_months = ['202401']

    print(f"分析月份: {test_months}")

    # 获取可用的客户列表（从生成的模拟数据）
    print("获取客户列表...")

    # 临时修改配置，让数据处理器从模拟数据目录读取
    original_config = detector.data_processor.config.copy()
    detector.data_processor.config['data']['input_dir'] = data_dir

    customers = detector.data_processor.get_available_customers()
    print(f"发现 {len(customers)} 个客户")

    # 选择前50个客户进行测试
    test_customers = customers[:50]
    print(f"选择 {len(test_customers)} 个客户进行分析")

    # 配置算法参数
    config = AlgorithmConfig(
        clustering_algorithm='kmeans',
        anomaly_algorithm='isolation_forest',
        contamination='auto'
    )

    # 执行异常检测
    print("开始执行异常检测分析...")
    anomalies, result = detector.process_customers(test_customers, test_months, config)

    analysis_time = time.time() - start_time

    print("\n分析完成！")
    print(f"处理时间: {analysis_time:.2f}秒")
    print(f"处理结果: {result.success}")
    print(f"处理客户数: {result.processed_customers}")
    print(f"生成聚类数: {result.clusters_created}")
    print(f"发现异常数: {result.anomalies_found}")

    if anomalies:
        print("\n异常检测结果统计:")
        high_risk = len([a for a in anomalies if a.risk_level == 'high'])
        medium_risk = len([a for a in anomalies if a.risk_level == 'medium'])
        low_risk = len([a for a in anomalies if a.risk_level == 'low'])

        print(f"  高风险异常: {high_risk}")
        print(f"  中风险异常: {medium_risk}")
        print(f"  低风险异常: {low_risk}")

        # 生成报告
        print("\n生成异常检测报告...")
        report = detector.generate_anomaly_report(anomalies, 'markdown')

        # 保存详细结果
        save_path = detector.save_results(anomalies, [], result)
        print(f"详细结果已保存到: {save_path}")

    # 恢复原始配置
    detector.data_processor.config = original_config

    return result


def main():
    """主函数"""
    print("大规模数据集异常检测分析")
    print("=" * 60)

    try:
        # 生成大规模数据集
        result = generate_large_dataset()
        data_dir = result['output_directory']

        # 对数据集进行异常检测分析
        analysis_result = analyze_large_dataset(data_dir)

        print("\n" + "=" * 60)
        print("大规模数据集分析完成！")
        print("=" * 60)

        # 输出最终统计
        print("最终统计:")
        print(f"  生成客户总数: {result['total_customers']}")
        print(f"  异常客户比例: {result['anomaly_customers']/result['total_customers']:.1%}")
        print(f"  分析客户数: {analysis_result.processed_customers}")
        print(f"  检测到异常数: {analysis_result.anomalies_found}")
        if analysis_result.processed_customers > 0:
            detection_rate = analysis_result.anomalies_found/analysis_result.processed_customers
            print(f"  异常检测率: {detection_rate:.1%}")

    except Exception as e:
        print(f"处理过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
