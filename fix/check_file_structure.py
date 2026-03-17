#!/usr/bin/env python3
"""
检查文件结构
"""

import os
import sys

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.src.data_processor import DataProcessor


def check_file_structure():
    """检查文件结构"""
    print("检查文件结构...")

    # 检查测试数据目录
    test_dir = 'anomaly_detection_engine/mock_data/extreme_test'

    if not os.path.exists(test_dir):
        print(f"❌ 测试目录不存在: {test_dir}")
        return

    print(f"✅ 测试目录存在: {test_dir}")

    # 列出所有客户目录
    customers = []
    for item in os.listdir(test_dir):
        customer_path = os.path.join(test_dir, item)
        if os.path.isdir(customer_path):
            customers.append(item)
            print(f"  发现客户目录: {item}")

            # 检查月份目录
            for subitem in os.listdir(customer_path):
                month_path = os.path.join(customer_path, subitem)
                if os.path.isdir(month_path):
                    print(f"    月份目录: {subitem}")

                    # 检查文件
                    files = os.listdir(month_path)
                    print(f"      文件: {files}")

    print(f"\n发现 {len(customers)} 个客户目录")

    # 测试数据处理器
    print("\n测试数据处理器...")
    processor = DataProcessor()
    original_config = processor.config.copy()
    processor.config['data']['input_dir'] = test_dir

    try:
        available_customers = processor.get_available_customers()
        print(f"数据处理器发现客户: {available_customers}")

        if available_customers:
            for customer in available_customers:
                months = processor.get_customer_months(customer)
                print(f"  客户 {customer} 的月份: {months}")

                if months:
                    # 尝试加载特征
                    features = processor.process_single_customer(customer, months)
                    print(f"    成功加载 {len(features)} 个特征")

    except Exception as e:
        print(f"❌ 数据处理器测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        processor.config = original_config


if __name__ == "__main__":
    check_file_structure()
