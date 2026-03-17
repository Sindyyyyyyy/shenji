#!/usr/bin/env python3
"""
测试异常检测Web API
"""

import requests
import json

BASE_URL = 'http://localhost:5002/api'

# 测试1: 验证路径
def test_validate_path():
    print("=== 测试1: 验证路径 ===")
    test_path = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
    
    response = requests.post(f'{BASE_URL}/validate', json={'path': test_path})
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

# 测试2: 获取行业列表
def test_get_industries():
    print("=== 测试2: 获取行业列表 ===")
    test_path = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
    
    response = requests.get(f'{BASE_URL}/industries', params={'path': test_path})
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

# 测试3: 开始检测（带行业筛选）
def test_start_detection():
    print("=== 测试3: 开始检测 ===")
    test_path = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
    selected_industries = ['学校', '商场']
    
    response = requests.post(f'{BASE_URL}/detect', json={
        'dataset_dir': test_path,
        'use_cache': True,
        'selected_industries': selected_industries
    })
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

if __name__ == '__main__':
    test_validate_path()
    test_get_industries()
    test_start_detection()
