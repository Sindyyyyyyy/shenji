#!/usr/bin/env python3
"""
测试自定义路径输入和行业筛选功能
"""

import requests
import json
import os
import shutil

BASE_URL = 'http://localhost:5002/api'

# 测试自定义路径
def test_custom_path():
    print("=== 测试自定义路径输入 ===")
    
    # 使用converted_data路径
    custom_path = 'converted_data'
    
    # 确保路径存在
    if not os.path.exists(custom_path):
        os.makedirs(custom_path)
        print(f"创建了目录: {custom_path}")
    
    # 验证路径
    print("1. 验证路径...")
    response = requests.post(f'{BASE_URL}/validate', json={'path': custom_path})
    print(f"状态码: {response.status_code}")
    result = response.json()
    print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
    print()
    
    # 检查是否生成了industry_mapping.json
    mapping_path = os.path.join(custom_path, 'industry_mapping.json')
    if os.path.exists(mapping_path):
        print(f"2. 成功生成了industry_mapping.json文件")
        with open(mapping_path, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
        print(f"   映射文件包含 {len(mapping)} 个客户的行业信息")
        print()
    else:
        print(f"2. 未生成industry_mapping.json文件")
        print()
    
    # 获取行业列表
    print("3. 获取行业列表...")
    response = requests.get(f'{BASE_URL}/industries', params={'path': custom_path})
    print(f"状态码: {response.status_code}")
    industries_result = response.json()
    print(f"响应: {json.dumps(industries_result, indent=2, ensure_ascii=False)}")
    print()
    
    # 开始检测（带行业筛选）
    if industries_result.get('success') and industries_result.get('data', {}).get('industries'):
        selected_industries = industries_result['data']['industries'][:2]  # 选择前2个行业
        print(f"4. 开始检测（筛选行业: {selected_industries}）...")
        response = requests.post(f'{BASE_URL}/detect', json={
            'dataset_dir': custom_path,
            'use_cache': True,
            'selected_industries': selected_industries
        })
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        print()

if __name__ == '__main__':
    test_custom_path()
