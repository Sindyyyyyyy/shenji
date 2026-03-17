#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
带阳性案例的规则测试
创建虚拟数据，包含异常的基本电费单价，验证规则的检测能力
"""

import os
import sys
import json
import pandas as pd
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rule_evolver_engine.web_app import llm_client
from rule_evolver_engine.test_rule_evolution import run_sandbox_test


def create_positive_test_cases():
    """创建阳性测试案例"""
    test_cases = []
    
    # 案例1：基本电费单价过低（18元/kVA < 20）
    test_cases.append({
        'name': '案例1_单价过低',
        'profile': {
            '客户编号': 'TEST001',
            '输配电价类别': '两部制',
            '计费方式': '两部制',
            '基本电费': 9000.0,  # 9000元
            '合同容量': 500.0,    # 500kVA
            # 单价 = 9000/500 = 18元/kVA < 20
        },
        'expected_finding': True,
        'expected_issue': '单价过低：18.00元/kVA'
    })
    
    # 案例2：基本电费单价过高（40元/kVA > 35）
    test_cases.append({
        'name': '案例2_单价过高',
        'profile': {
            '客户编号': 'TEST002',
            '输配电价类别': '两部制',
            '计费方式': '两部制',
            '基本电费': 20000.0,  # 20000元
            '合同容量': 500.0,     # 500kVA
            # 单价 = 20000/500 = 40元/kVA > 35
        },
        'expected_finding': True,
        'expected_issue': '单价过高：40.00元/kVA'
    })
    
    # 案例3：基本电费为0（异常）
    test_cases.append({
        'name': '案例3_基本电费为零',
        'profile': {
            '客户编号': 'TEST003',
            '输配电价类别': '两部制',
            '计费方式': '两部制',
            '基本电费': 0.0,      # 0元（异常）
            '合同容量': 500.0,     # 500kVA
        },
        'expected_finding': True,
        'expected_issue': '基本电费为0'
    })
    
    # 案例4：正常范围（25元/kVA，在20-35之间）
    test_cases.append({
        'name': '案例4_正常单价',
        'profile': {
            '客户编号': 'TEST004',
            '输配电价类别': '两部制',
            '计费方式': '两部制',
            '基本电费': 12500.0,  # 12500元
            '合同容量': 500.0,     # 500kVA
            # 单价 = 12500/500 = 25元/kVA（正常）
        },
        'expected_finding': False,
        'expected_issue': None
    })
    
    # 案例5：合同容量为0（异常）
    test_cases.append({
        'name': '案例5_容量为零',
        'profile': {
            '客户编号': 'TEST005',
            '输配电价类别': '两部制',
            '计费方式': '两部制',
            '基本电费': 10000.0,
            '合同容量': 0.0,      # 0kVA（异常）
        },
        'expected_finding': True,
        'expected_issue': '合同容量为0'
    })
    
    return test_cases


def generate_rule_with_llm():
    """使用LLM生成规则"""
    print("\n" + "="*80)
    print("📝 步骤1：使用LLM生成规则")
    print("="*80)
    
    # 读取政策
    policy_path = Path("rule_evolver_engine/test_framework/test_cases/real_world_test_policy.md")
    with open(policy_path, 'r', encoding='utf-8') as f:
        policy_content = f.read()
    
    # 读取开发指南
    guide_path = Path("rule_evolver_engine/RULE_DEVELOPMENT_GUIDE.md")
    with open(guide_path, 'r', encoding='utf-8') as f:
        dev_guide = f.read()
    
    # 读取CSV schema
    csv_schema_path = Path("rule_evolver_engine/knowledge_base/CSV_SCHEMA.md")
    with open(csv_schema_path, 'r', encoding='utf-8') as f:
        csv_schema = f.read()
    
    # 详细的prompt（与test_real_world_rule.py相同）
    prompt = f"""
你是Python代码专家，负责根据政策生成审计规则代码。

## 政策内容

{policy_content}

## 数据结构说明

{csv_schema}

## 可用变量（完整列表）

{dev_guide[dev_guide.find("### 4.1 核心数据源"):dev_guide.find("## 5. 示例")]}

## 算术运算规范（必须遵守！）

✅ 正确：使用标准Python语法
- 加法：value1 + value2 或 sum([v1, v2])
- 乘法：quantity * price
- 除法：a / b if b != 0 else 0

❌ 错误：不要使用不存在的函数
- calculate_sum()  # 不存在
- calculate_product()  # 不存在

## 输出格式约束（极其重要！必须严格遵守！）

**审计发现的字典结构必须使用以下英文字段名**（禁止使用中文！）：

```python
findings.append({{
    'item': '审计项名称',              # ✅ 正确：使用 'item'
    'policy_basis': '政策依据',        # ✅ 正确：使用 'policy_basis'
    'finding': '发现描述',             # ✅ 正确：使用 'finding'
    'conclusion': '合规' 或 '存在风险', # ✅ 正确：使用 'conclusion'
    'bill_value': '账单值',            # ✅ 正确：使用 'bill_value'
    'calculated_value': '理论值'       # ✅ 正确：使用 'calculated_value'
}})
```

**错误示例（禁止！）**：
```python
# ❌ 错误：不要使用中文字段名
findings.append({{
    '审计项': '...',      # ❌ 应该是 'item'
    '政策依据': '...',    # ❌ 应该是 'policy_basis'
    '发现': '...',        # ❌ 应该是 'finding'
    '结论': '...',        # ❌ 应该是 'conclusion'
    '账单值': '...',      # ❌ 应该是 'bill_value'
    '理论值': '...'       # ❌ 应该是 'calculated_value'
}})
```

## 任务

生成"基本电费单价合理性"审计规则的完整Python代码。

要求：
1. 只对两部制用户进行检查
2. 计算基本电费单价 = 基本电费 / 合同容量
3. 判断单价是否在20-35元/kVA范围内
4. 使用 profile.get() 安全访问字典
5. 使用 float() 确保数值类型转换
6. 输出到 findings 列表
7. **必须使用英文字段名**: item, policy_basis, finding, conclusion, bill_value, calculated_value

## 输出格式

直接返回JSON（不要用```包裹）：

{{
  "name": "基本电费单价合理性校验",
  "description": "检查两部制用户的基本电费单价是否在20-35元/kVA合理范围内",
  "priority": 15,
  "code": "完整Python代码（使用真实的换行符，不要用\\n转义）"
}}
"""
    
    messages = [
        {"role": "system", "content": "你是Python审计规则开发专家。"},
        {"role": "user", "content": prompt}
    ]
    
    print("🤖 调用LLM...")
    response = llm_client.generate_completion(messages)
    
    if not response:
        return None
    
    # 解析
    try:
        import re
        json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
        if json_match:
            response = json_match.group(1)
        
        rule = json.loads(response)
        rule['id'] = f"rule_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        print(f"✅ 规则生成成功: {rule['name']}")
        return rule
        
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        return None


def test_rule_on_cases(rule, test_cases):
    """在测试案例上运行规则"""
    print("\n" + "="*80)
    print("🧪 步骤2：测试规则检测能力")
    print("="*80)
    
    # 创建临时CSV（需要有df数据）
    temp_csv = Path("temp_test_data.csv")
    df_data = {
        '用户编号': ['TEST'],
        '计量点序号': ['总'],
        '时段类型': ['平'],
        '计费电量': [1000.0],
        '代购电费单价': [0.5],
        '代购电费': [500.0],
        '输配电价': [0.2],
        '输配电费': [200.0],
        '线损电价': [0.02],
        '线损电费': [20.0],
        '系统运行费单价': [0.01],
        '系统运行费': [10.0],
        '账单类别': ['工商业']
    }
    pd.DataFrame(df_data).to_csv(temp_csv, index=False, encoding='utf-8-sig')
    
    results = []
    
    for case in test_cases:
        print(f"\n{'='*70}")
        print(f"测试案例: {case['name']}")
        print(f"{'='*70}")
        
        # 显示案例信息
        profile = case['profile']
        print(f"客户编号: {profile['客户编号']}")
        print(f"基本电费: {profile.get('基本电费', 0):.2f}元")
        print(f"合同容量: {profile.get('合同容量', 0):.2f}kVA")
        
        capacity = profile.get('合同容量', 0)
        base_fee = profile.get('基本电费', 0)
        if capacity > 0:
            unit_price = base_fee / capacity
            print(f"理论单价: {unit_price:.2f}元/kVA")
        else:
            print(f"理论单价: 无法计算（容量为{capacity}）")
        
        print(f"预期结果: {'应发现问题' if case['expected_finding'] else '无问题'}")
        
        # 运行规则
        rule_str = json.dumps(rule, ensure_ascii=False)
        test_result = run_sandbox_test(rule_str, str(temp_csv), mock_profile=profile)
        
        if test_result['success']:
            findings = test_result.get('findings', [])
            
            if findings:
                print(f"\n✅ 发现 {len(findings)} 个问题:")
                for idx, finding in enumerate(findings, 1):
                    print(f"  [{idx}] {finding.get('finding', 'N/A')}")
                    print(f"      结论: {finding.get('conclusion', 'N/A')}")
                    print(f"      账单值: {finding.get('bill_value', 'N/A')}")
            else:
                print(f"\n✅ 未发现问题")
            
            # 验证结果
            actually_found = len(findings) > 0
            expected_found = case['expected_finding']
            
            if actually_found == expected_found:
                print(f"\n✅ 测试通过！（预期{'发现' if expected_found else '不发现'}问题，实际{'发现' if actually_found else '未发现'}）")
                results.append({
                    'case': case['name'],
                    'passed': True,
                    'details': '符合预期'
                })
            else:
                print(f"\n❌ 测试失败！（预期{'发现' if expected_found else '不发现'}问题，实际{'发现' if actually_found else '未发现'}）")
                results.append({
                    'case': case['name'],
                    'passed': False,
                    'details': f"预期{expected_found}，实际{actually_found}"
                })
        else:
            print(f"\n❌ 规则执行失败: {test_result.get('error')}")
            results.append({
                'case': case['name'],
                'passed': False,
                'details': f"执行错误: {test_result.get('error')}"
            })
    
    # 清理临时文件
    if temp_csv.exists():
        temp_csv.unlink()
    
    return results


def print_summary(results):
    """打印测试摘要"""
    print("\n" + "="*80)
    print("📊 测试摘要")
    print("="*80)
    
    total = len(results)
    passed = sum(1 for r in results if r['passed'])
    failed = total - passed
    
    print(f"\n总测试案例数: {total}")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print(f"成功率: {passed/total*100:.1f}%")
    
    if failed > 0:
        print(f"\n失败案例:")
        for r in results:
            if not r['passed']:
                print(f"  ❌ {r['case']}: {r['details']}")
    
    print("\n" + "="*80)
    if passed == total:
        print("🎉 所有测试通过！规则检测能力已验证！")
    else:
        print(f"⚠️ 有 {failed} 个测试失败，需要检查规则逻辑")
    print("="*80)


def main():
    """主流程"""
    print("\n" + "="*80)
    print("  🎯 带阳性案例的规则测试")
    print("  验证规则的问题检测能力")
    print("="*80)
    
    # 创建测试案例
    test_cases = create_positive_test_cases()
    print(f"\n✅ 创建了 {len(test_cases)} 个测试案例")
    
    # 生成规则
    rule = generate_rule_with_llm()
    if not rule:
        print("\n❌ 规则生成失败")
        return
    
    # 测试规则
    results = test_rule_on_cases(rule, test_cases)
    
    # 打印摘要
    print_summary(results)


if __name__ == "__main__":
    main()
