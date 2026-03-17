#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合场景测试脚本
验证规则生成系统在不同政策和数据下的表现
"""

import os
import sys
import json
import pandas as pd
from pathlib import Path
from datetime import datetime

# 添加路径
current_dir = os.path.dirname(os.path.abspath(__file__))
rule_evolver_dir = os.path.dirname(current_dir)
project_root = os.path.dirname(rule_evolver_dir)

sys.path.insert(0, current_dir)
sys.path.insert(0, rule_evolver_dir)
sys.path.insert(0, project_root)

from llm_client import LLMClient

# 直接导入上层目录的模块
sys.path.insert(0, rule_evolver_dir)
from test_rule_evolution import run_sandbox_test

def generate_rule_code(policy_content, dev_guide, csv_schema):
    """调用LLM生成规则代码"""
    config_path = Path(__file__).parent.parent.parent / "config.ini"
    llm = LLMClient(config_path=str(config_path))
    
    prompt = f"""
## 任务
根据政策生成电力审计规则代码。

## 政策内容
{policy_content}

## 开发规范
{dev_guide}

## 数据结构
{csv_schema}

## 输出要求
返回JSON格式：
{{
  "name": "规则名称",
  "description": "描述",
  "priority": 10,
  "code": "Python代码"
}}
注意：必须使用英文字段名（item, policy_basis, finding, conclusion, bill_value, calculated_value）。
"""
    
    messages = [
        {"role": "system", "content": "你是一个电力审计规则开发专家。"},
        {"role": "user", "content": prompt}
    ]
    
    response = llm.generate_completion(messages)
    if not response:
        return None
        
    # 提取JSON
    import re
    json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
    if json_match:
        return json.loads(json_match.group(1))
    try:
        return json.loads(response)
    except:
        return None

def run_test_scenario(name, policy_file, mock_data_file, profile_update=None):
    """运行单个测试场景"""
    print(f"\n🚀 正在运行场景: {name}")
    
    # 1. 加载上下文
    policy_path = Path(__file__).parent / "test_cases" / policy_file
    with open(policy_path, 'r', encoding='utf-8') as f:
        policy_content = f.read()
        
    guide_path = Path(__file__).parent.parent / "RULE_DEVELOPMENT_GUIDE.md"
    with open(guide_path, 'r', encoding='utf-8') as f:
        dev_guide = f.read()
        
    schema_path = Path(__file__).parent.parent / "knowledge_base" / "CSV_SCHEMA.md"
    with open(schema_path, 'r', encoding='utf-8') as f:
        csv_schema = f.read()
        
    # 2. 生成规则
    print("   - 正在生成规则代码...")
    rule_json = generate_rule_code(policy_content, dev_guide, csv_schema)
    if not rule_json:
        print("   ❌ 规则生成失败")
        return False
        
    # 3. 准备Mock数据
    mock_csv_path = Path(__file__).parent / "mock_data" / mock_data_file
    
    # 4. 运行沙箱测试
    print("   - 正在运行沙箱测试...")
    rule_str = json.dumps(rule_json, ensure_ascii=False)
    
    # 注入特定的profile信息（如果需要）
    test_profile = {
        "客户编号": "1021MOCK",
        "用电类别": "大工业用电",
        "电压等级": "10kV",
        "合同容量": 1000,
        "有功总电量": 10000,
        "有功变损电量": 500,
        "电费年月": "202405"
    }
    if profile_update:
        test_profile.update(profile_update)
        
    # 注意：run_sandbox_test 内部会加载CSV，但我们需要确保它能处理我们的Mock数据
    # 这里我们直接调用测试逻辑
    result = run_sandbox_test(rule_str, str(mock_csv_path), mock_profile=test_profile)
    
    if result.get('success'):
        print(f"   ✅ 测试成功! 发现 {len(result.get('findings', []))} 个问题")
        for f in result.get('findings', []):
            print(f"      🔍 [{f.get('item')}] {f.get('finding')}")
        return True
    else:
        print(f"   ❌ 测试失败: {result.get('error')}")
        if 'traceback' in result:
            print(result['traceback'])
        return False

def main():
    print("="*70)
    print("🌟 规则生成系统综合压力测试")
    print("="*70)
    
    scenarios = [
        {
            "name": "功率因数调整电费审计",
            "policy": "power_factor_policy.md",
            "mock": "power_factor_mock.csv",
            "profile": {"有功总电量": 10000}
        },
        {
            "name": "变压器损耗占比校验",
            "policy": "transformer_loss_policy.md",
            "mock": "power_factor_mock.csv", # 复用结构
            "profile": {"有功总电量": 10000, "有功变损电量": 500} # 5% > 2%
        }
    ]
    
    results = []
    for s in scenarios:
        success = run_test_scenario(s['name'], s['policy'], s['mock'], s['profile'])
        results.append((s['name'], success))
        
    print("\n" + "="*70)
    print("📊 测试汇总报告")
    print("="*70)
    for name, success in results:
        status = "✅ 通过" if success else "❌ 失败"
        print(f"{name.ljust(30)}: {status}")

if __name__ == "__main__":
    main()
