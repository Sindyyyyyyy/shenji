#!/usr/bin/env python3
"""
测试自定义路径输入和行业筛选
"""

import requests
import json
import os

BASE_URL = 'http://localhost:5002/api'

# 测试自定义路径
def test_custom_path():
    print("=== 测试自定义路径输入 ===")
    
    # 使用相对路径
    custom_path = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
    
    # 验证路径
    response = requests.post(f'{BASE_URL}/validate', json={'path': custom_path})
    print(f"路径验证状态码: {response.status_code}")
    print(f"路径验证响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()
    
    # 获取行业列表
    response = requests.get(f'{BASE_URL}/industries', params={'path': custom_path})
    print(f"获取行业列表状态码: {response.status_code}")
    print(f"获取行业列表响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()
    
    # 开始检测（带行业筛选）
    selected_industries = ['学校', '商场']
    response = requests.post(f'{BASE_URL}/detect', json={
        'dataset_dir': custom_path,
        'use_cache': True,
        'selected_industries': selected_industries
    })
    print(f"开始检测状态码: {response.status_code}")
    print(f"开始检测响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

if __name__ == '__main__':
    test_custom_path()
