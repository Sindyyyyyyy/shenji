#!/usr/bin/env python3
"""
测试异常注入是否有效
"""

import sys
import os

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.mock_data.generator import MockDataGenerator
from anomaly_detection_engine.src.data_processor import DataProcessor


def test_anomaly_injection():
    """测试异常注入效果"""
    print("=" * 60)
    print("测试异常注入效果")
    print("=" * 60)

    # 生成测试数据
    generator = MockDataGenerator()

    print("生成测试数据...")
    result = generator.generate_customers(
        num_customers=20,
        months=['202401'],
        include_anomalies=True
    )

    print(f"生成完成：{result['total_customers']} 个客户，{result['anomaly_customers']} 个异常客户")

    # 检查异常客户的用电数据
    data_dir = result['output_directory']

    # 初始化数据处理器
    processor = DataProcessor()

    # 修改配置
    original_config = processor.config.copy()
    processor.config['data']['input_dir'] = data_dir

    try:
        # 加载客户数据
        customers = processor.get_available_customers()
        features = processor.load_customer_features_batch(customers, ['202401'])

        print(f"\n加载到 {len(features)} 个客户特征")

        # 分析正常客户和异常客户的用电量差异
        normal_features = []
        anomaly_features = []

        for feature in features:
            # 简单判断：假设客户ID数字部分小于10的是异常客户
            customer_num = int(feature.customer_id.replace('MOCK', ''))
            if customer_num <= result['anomaly_customers']:
                anomaly_features.append(feature)
            else:
                normal_features.append(feature)

        print(f"正常客户: {len(normal_features)} 个")
        print(f"异常客户: {len(anomaly_features)} 个")

        # 比较用电量
        print("\n用电量对比:")
        if normal_features:
            normal_consumption = [f.total_consumption for f in normal_features]
            normal_avg = sum(normal_consumption) / len(normal_consumption)
            print(f"正常客户平均用电量: {normal_avg:.0f} kWh")

        if anomaly_features:
            anomaly_consumption = [f.total_consumption for f in anomaly_features]
            anomaly_avg = sum(anomaly_consumption) / len(anomaly_consumption)
            print(f"异常客户平均用电量: {anomaly_avg:.0f} kWh")

            # 计算异常倍数
            if normal_features:
                normal_avg = sum(f.total_consumption for f in normal_features) / len(normal_features)
                anomaly_avg = sum(f.total_consumption for f in anomaly_features) / len(anomaly_features)
                anomaly_ratio = anomaly_avg / normal_avg if normal_avg > 0 else 0
                print(f"异常倍数: {anomaly_ratio:.2f}倍")

    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        processor.config = original_config


if __name__ == "__main__":
    test_anomaly_injection()
