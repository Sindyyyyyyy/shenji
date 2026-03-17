#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import configparser

def test_config():
    """测试配置文件和环境变量"""
    print("=== 配置测试 ===")
    
    # 检查环境变量
    api_key_env = os.getenv('vimsai_api_key')
    base_url_env = os.getenv('CUSTOM_MODEL_BASE_URL')
    
    print(f"vimsai_api_key 环境变量: {'已设置' if api_key_env else '未设置'}")
    print(f"CUSTOM_MODEL_BASE_URL 环境变量: {'已设置' if base_url_env else '未设置'}")
    
    if base_url_env:
        print(f"CUSTOM_MODEL_BASE_URL 值: {base_url_env}")
    
    # 读取配置文件
    config = configparser.ConfigParser()
    config.read('config.ini', encoding='utf-8')
    
    print("\n=== 配置文件内容 ===")
    for section_name in config.sections():
        if section_name.startswith('LLM_API'):
            print(f"\n[{section_name}]")
            for key, value in config[section_name].items():
                print(f"  {key} = {value}")
    
    # 测试 LLM 客户端初始化
    try:
        from llm_client import LLMClient
        print("\n=== LLM 客户端测试 ===")
        client = LLMClient('config.ini')
        print(f"LLM 客户端初始化成功!")
        print(f"当前使用模型: {client.model_name}")
        print(f"API 配置数量: {len(client.api_configs)}")
    except Exception as e:
        print(f"LLM 客户端初始化失败: {e}")
    
    print("\n=== 测试完成 ===")

if __name__ == '__main__':
    test_config()
