#!/usr/bin/env python3
"""
测试极端异常检测
"""

import sys
import os

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig
import pandas as pd
import numpy as np


def create_extreme_anomaly_data():
    """创建一个极端异常的客户数据"""
    print("创建极端异常测试数据...")

    # 创建输出目录
    output_dir = 'anomaly_detection_engine/mock_data/extreme_test'
    os.makedirs(output_dir, exist_ok=True)

    # 生成正常客户数据 (3个同类型 + 6个其他类型)
    user_types = [
        ('一般工商业', '交流10kV'),  # 同类型客户1
        ('一般工商业', '交流10kV'),  # 同类型客户2
        ('一般工商业', '交流10kV'),  # 同类型客户3 - 确保有足够样本
        ('大工业用电', '交流10kV'),
        ('大工业用电', '交流380V'),
        ('商业', '交流380V'),
        ('农业生产', '交流380V'),
        ('一般工商业', '交流380V'),  # 不同电压等级
        ('商业', '交流10kV')
    ]

    normal_customers = []
    for i in range(9):
        customer_dir = os.path.join(output_dir, f'NORMAL{i+1:04d}')
        month_dir = os.path.join(customer_dir, '202401')
        os.makedirs(month_dir, exist_ok=True)

        # 正常用电量: 根据用户类型调整
        user_category, voltage_level = user_types[i]
        if '大工业' in user_category:
            total_consumption = np.random.uniform(5000, 15000)  # 大工业用电量大
        elif '农业' in user_category:
            total_consumption = np.random.uniform(500, 1500)   # 农业用电量小
        else:
            total_consumption = np.random.uniform(1000, 3000)  # 商业一般

        peak_consumption = total_consumption * 0.4
        flat_consumption = total_consumption * 0.3
        valley_consumption = total_consumption * 0.3

        # 创建用户档案
        profile_data = {
            '用户': f'NORMAL{i+1:04d}',
            '电费年月': '202401',
            '有功总电量': round(total_consumption, 0),  # 数据处理器读取的字段名
            '峰电量': round(peak_consumption, 0),
            '平电量': round(flat_consumption, 0),
            '谷电量': round(valley_consumption, 0),
            '总电费': round(total_consumption * 0.8, 2),
            '基本电费': round(25.0, 2),  # 基本电费
            '代购电费': round(total_consumption * 0.6, 2),
            '输配电费': round(total_consumption * 0.15, 2),
            '上网环节线损电费': round(total_consumption * 0.03, 2),
            '系统运行费': round(total_consumption * 0.02, 2),
            '用电类别': user_category,
            '电压等级': voltage_level,
            '市场化属性分类': '电网代购用户'
        }

        # 创建月度明细数据（简化版）
        detail_data = [{
            '用户': f'NORMAL{i+1:04d}',
            '电费年月': '202401',
            '计量点序号': 1,
            '电量分段': '无',
            '丰枯类型': '无',
            '季节类型': '无',
            '时段类型': '峰',
            '电量': round(peak_consumption, 0),
            '代购（交易）电费电价': 0.8539,
            '输配电费电价': 0.2142,
            '电度电费': round(peak_consumption * 0.8539, 2),
            '重大水利基金': round(peak_consumption * 0.024, 2),
            '大中型水库移民后期扶持资金': round(peak_consumption * 0.002, 2),
            '地方水库移民后期扶持资金': 0.00,
            '可再生能源电价附加': round(peak_consumption * 0.005, 2),
            '代购（交易）电费': round(peak_consumption * 0.8539, 2),
            '输配电费': round(peak_consumption * 0.2142, 2),
            '上网环节线损电费': round(peak_consumption * 0.0274, 2),
            '系统运行费': round(peak_consumption * 0.0512, 2),
            '上网环节线损电费电价': 0.0274,
            '系统运行费电价': 0.0512,
            '电价代码': '01002011',
            '电价版本': '第202401月版本',
            '用电开始日期': '2024-01-01 00:00:00',
            '用电结束日期': '2024-01-01 00:00:00',
            '阶梯标准值': 0
        }]

        detail_df = pd.DataFrame(detail_data)
        detail_df.to_csv(os.path.join(month_dir, '202401.csv'), index=False, encoding='utf-8')

        profile_df = pd.DataFrame([profile_data])
        profile_df.to_csv(os.path.join(month_dir, '用户档案.csv'), index=False, encoding='utf-8')

        normal_customers.append(f'NORMAL{i+1:04d}')

    # 生成极端异常客户数据 (1个)
    anomaly_customer_dir = os.path.join(output_dir, 'EXTREME0001')
    anomaly_dir = os.path.join(anomaly_customer_dir, '202401')
    os.makedirs(anomaly_dir, exist_ok=True)

    # 极端异常用电量: 50000 kWh (正常客户的25-50倍)
    total_consumption = 50000
    peak_consumption = total_consumption * 0.8  # 异常高的峰电占比
    flat_consumption = total_consumption * 0.1
    valley_consumption = total_consumption * 0.1

    profile_data = {
        '用户': 'EXTREME0001',
        '电费年月': '202401',
        '有功总电量': round(total_consumption, 0),  # 数据处理器读取的字段名
        '峰电量': round(peak_consumption, 0),
        '平电量': round(flat_consumption, 0),
        '谷电量': round(valley_consumption, 0),
        '总电费': round(total_consumption * 1.2, 2),  # 异常高的电费
        '基本电费': round(25.0, 2),
        '代购电费': round(total_consumption * 0.9, 2),  # 异常高的代购电费
        '输配电费': round(total_consumption * 0.2, 2),
        '上网环节线损电费': round(total_consumption * 0.05, 2),
        '系统运行费': round(total_consumption * 0.05, 2),
        '用电类别': '一般工商业',
        '电压等级': '交流10kV',
        '市场化属性分类': '电网代购用户'
    }

    # 为异常客户创建月度明细数据
    detail_data = [{
        '用户': 'EXTREME0001',
        '电费年月': '202401',
        '计量点序号': 1,
        '电量分段': '无',
        '丰枯类型': '无',
        '季节类型': '无',
        '时段类型': '峰',
        '电量': round(peak_consumption, 0),
        '代购（交易）电费电价': 0.8539,
        '输配电费电价': 0.2142,
        '电度电费': round(peak_consumption * 0.8539, 2),
        '重大水利基金': round(peak_consumption * 0.024, 2),
        '大中型水库移民后期扶持资金': round(peak_consumption * 0.002, 2),
        '地方水库移民后期扶持资金': 0.00,
        '可再生能源电价附加': round(peak_consumption * 0.005, 2),
        '代购（交易）电费': round(peak_consumption * 0.8539, 2),
        '输配电费': round(peak_consumption * 0.2142, 2),
        '上网环节线损电费': round(peak_consumption * 0.0274, 2),
        '系统运行费': round(peak_consumption * 0.0512, 2),
        '上网环节线损电费电价': 0.0274,
        '系统运行费电价': 0.0512,
        '电价代码': '01002011',
        '电价版本': '第202401月版本',
        '用电开始日期': '2024-01-01 00:00:00',
        '用电结束日期': '2024-01-01 00:00:00',
        '阶梯标准值': 0
    }]

    detail_df = pd.DataFrame(detail_data)
    detail_df.to_csv(os.path.join(anomaly_dir, '202401.csv'), index=False, encoding='utf-8')

    profile_df = pd.DataFrame([profile_data])
    profile_df.to_csv(os.path.join(anomaly_dir, '用户档案.csv'), index=False, encoding='utf-8')

    print(f"✅ 创建了 {len(normal_customers)} 个正常客户和 1 个极端异常客户")
    print(f"异常客户用电量: {total_consumption} kWh (正常客户平均: ~1500 kWh)")

    return output_dir, normal_customers + ['EXTREME0001']


def test_extreme_anomaly():
    """测试极端异常检测"""
    print("=" * 60)
    print("测试极端异常检测")
    print("=" * 60)

    # 创建极端异常数据
    data_dir, customer_ids = create_extreme_anomaly_data()

    # 初始化异常检测器
    detector = AnomalyDetector()

    # 配置算法参数
    config = AlgorithmConfig(
        clustering_algorithm='attribute_based',
        anomaly_algorithm='isolation_forest',
        contamination=0.1  # 10% 异常比例
    )

    # 修改配置
    original_config = detector.data_processor.config.copy()
    detector.data_processor.config['data']['input_dir'] = data_dir

    try:
        # 执行异常检测
        print(f"测试客户数: {len(customer_ids)}")
        print(f"异常客户: EXTREME0001 (用电量 50000 kWh)")

        # 手动测试特征提取
        print("\n手动检查特征提取...")
        features, data_result = detector.data_processor.process_customer_batch(customer_ids, ['202401'])

        if features:
            print(f"成功提取 {len(features)} 个客户特征")

            # 检查特征值
            for feature in features:
                if feature.customer_id == 'EXTREME0001':
                    print(f"EXTREME0001特征: total_consumption={feature.total_consumption}")
                elif feature.customer_id.startswith('NORMAL'):
                    print(f"{feature.customer_id}特征: total_consumption={feature.total_consumption}")

        anomalies, result = detector.process_customers(customer_ids, ['202401'], config)

        print("\n结果统计:")
        print(f"  处理客户数: {result.processed_customers}")
        print(f"  生成聚类数: {result.clusters_created}")
        print(f"  发现异常数: {result.anomalies_found}")

        if anomalies:
            print("\n✅ 检测到异常:")
            for i, anomaly in enumerate(anomalies):
                print(f"  {i+1}. {anomaly.customer_id}: 得分={anomaly.anomaly_score:.3f}, "
                      f"风险={anomaly.risk_level}")
        else:
            print("❌ 未检测到任何异常")

        # 验证是否检测到了EXTREME0001
        extreme_detected = any(a.customer_id == 'EXTREME0001' for a in anomalies)
        if extreme_detected:
            print("✅ 成功检测到极端异常客户 EXTREME0001")
        else:
            print("❌ 未能检测到极端异常客户 EXTREME0001")

    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        detector.data_processor.config = original_config


if __name__ == "__main__":
    test_extreme_anomaly()
