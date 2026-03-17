#!/usr/bin/env python3
"""
测试大规模数据处理能力
"""

import time
import os
import shutil

# 测试文件服务的行业映射生成
def test_file_service():
    print("=== 测试文件服务的行业映射生成 ===")
    start_time = time.time()
    
    from anomaly_detection_web.services.file_service import FileService
    file_service = FileService()
    
    # 使用converted_data路径
    test_path = 'converted_data'
    
    # 验证路径
    result = file_service.validate_dataset_path(test_path)
    print(f"验证结果: {result['message']}")
    print(f"客户数: {result['details']['customer_count']}")
    print(f"月度数据: {result['details']['total_months']}")
    
    # 检查是否生成了industry_mapping.json
    mapping_path = os.path.join(test_path, 'industry_mapping.json')
    if os.path.exists(mapping_path):
        print(f"成功生成了industry_mapping.json文件")
        # 检查文件大小
        file_size = os.path.getsize(mapping_path) / 1024 / 1024  # MB
        print(f"映射文件大小: {file_size:.2f} MB")
    else:
        print(f"未生成industry_mapping.json文件")
    
    elapsed_time = time.time() - start_time
    print(f"处理时间: {elapsed_time:.2f} 秒")
    print()

# 测试综合可视化器的数据加载
def test_comprehensive_visualizer():
    print("=== 测试综合可视化器的数据加载 ===")
    start_time = time.time()
    
    from comprehensive_visualizer import ComprehensiveVisualizer
    
    # 使用converted_data路径
    test_path = 'converted_data'
    
    # 创建可视化器实例
    visualizer = ComprehensiveVisualizer(dataset_dir=test_path, use_cache=False)
    
    # 检查加载的数据量
    print(f"加载的月度记录数: {len(visualizer.raw_df)}")
    print(f"客户数: {len(visualizer.raw_df['customer_id'].unique())}")
    
    # 测试行业分组
    industry_groups = visualizer._group_by_industry()
    print(f"行业分组数: {len(industry_groups)}")
    for industry, data in list(industry_groups.items())[:5]:  # 只显示前5个行业
        print(f"  {industry}: {data['total_customers']} 个客户, {data['anomaly_count']} 个异常")
    
    elapsed_time = time.time() - start_time
    print(f"处理时间: {elapsed_time:.2f} 秒")
    print()

if __name__ == '__main__':
    test_file_service()
    test_comprehensive_visualizer()
