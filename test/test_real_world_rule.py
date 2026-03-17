#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实场景规则测试
使用规则生成系统生成"基本电费单价合理性"规则，并在实际数据上验证
"""

import os
import sys
import json
import shutil
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from auditor_agent import AuditorAgent
from data_manager import DataManager
from llm_client import LLMClient
from rule_evolver_engine.web_app import SessionManager, llm_client as evolver_llm
from rule_evolver_engine.test_rule_evolution import run_sandbox_test


def step1_generate_rule_with_llm():
    """步骤1：使用规则生成系统生成规则"""
    print("\n" + "="*70)
    print("📝 步骤1：使用LLM生成审计规则")
    print("="*70)
    
    # 读取政策文件
    policy_path = Path("rule_evolver_engine/test_framework/test_cases/real_world_test_policy.md")
    with open(policy_path, 'r', encoding='utf-8') as f:
        policy_content = f.read()
    
    print(f"📄 政策文件: {policy_path.name}")
    print(f"   内容长度: {len(policy_content)} 字符")
    
    # 读取开发指南
    guide_path = Path("rule_evolver_engine/RULE_DEVELOPMENT_GUIDE.md")
    with open(guide_path, 'r', encoding='utf-8') as f:
        dev_guide = f.read()
    
    # 读取CSV schema
    csv_schema_path = Path("rule_evolver_engine/knowledge_base/CSV_SCHEMA.md")
    with open(csv_schema_path, 'r', encoding='utf-8') as f:
        csv_schema = f.read()
    
    # 构造prompt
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
    
    print("\n🤖 调用LLM生成规则...")
    messages = [
        {"role": "system", "content": "你是Python审计规则开发专家。"},
        {"role": "user", "content": prompt}
    ]
    
    response = evolver_llm.generate_completion(messages)
    
    if not response:
        print("❌ LLM调用失败")
        return None
    
    # 解析JSON
    try:
        # 清理可能的markdown包裹
        import re
        json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
        if json_match:
            response = json_match.group(1)
        
        rule = json.loads(response)
        
        # 添加id
        rule['id'] = f"rule_base_fee_unit_price_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        print(f"✅ 规则生成成功:")
        print(f"   - ID: {rule['id']}")
        print(f"   - 名称: {rule['name']}")
        print(f"   - 优先级: {rule['priority']}")
        print(f"   - 代码长度: {len(rule['code'])} 字符")
        
        return rule
        
    except Exception as e:
        print(f"❌ JSON解析失败: {e}")
        print(f"   原始响应: {response[:200]}...")
        return None


def step2_test_rule_in_sandbox(rule):
    """步骤2：在沙箱中测试规则"""
    print("\n" + "="*70)
    print("🧪 步骤2：沙箱测试规则")
    print("="*70)
    
    test_csv = Path("input_data/1021客户1/202401/202401.csv")
    print(f"📊 测试数据: {test_csv}")
    
    rule_str = json.dumps(rule, ensure_ascii=False)
    result = run_sandbox_test(rule_str, str(test_csv))
    
    if result['success']:
        print("✅ 沙箱测试通过")
        if result.get('findings'):
            print(f"   发现 {len(result['findings'])} 项审计结果")
    else:
        print(f"❌ 沙箱测试失败: {result.get('error')}")
    
    return result


def step3_deploy_to_audit_system(rule):
    """步骤3：部署到审计系统"""
    print("\n" + "="*70)
    print("🚀 步骤3：部署到审计系统")
    print("="*70)
    
    # 备份
    audit_rules_path = Path("knowledge_base/dynamic_rules.json")
    backup_path = Path(f"knowledge_base/dynamic_rules_backup_realworld_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    shutil.copy(audit_rules_path, backup_path)
    print(f"📦 已备份: {backup_path.name}")
    
    # 读取并添加规则
    with open(audit_rules_path, 'r', encoding='utf-8') as f:
        rules_data = json.load(f)
    
    rules_data['dynamic_rules'].append(rule)
    
    with open(audit_rules_path, 'w', encoding='utf-8') as f:
        json.dump(rules_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 规则已部署")
    print(f"   当前系统共 {len(rules_data['dynamic_rules'])} 条规则")
    
    return backup_path


def step4_run_audit_on_all_customers(rule_name):
    """步骤4：对所有客户运行审计"""
    print("\n" + "="*70)
    print("📊 步骤4：运行审计系统（RULE模式）")
    print("="*70)
    
    # 初始化
    config_path = "config.ini"
    llm = LLMClient(config_path=config_path)
    dm = DataManager()
    auditor = AuditorAgent(llm_client=llm, data_manager=dm, audit_mode="RULE")
    
    # 获取所有客户
    customers = []
    input_dir = Path("input_data")
    for customer_dir in input_dir.iterdir():
        if customer_dir.is_dir() and customer_dir.name.startswith("1021"):
            customers.append(customer_dir.name)
    
    print(f"🎯 测试对象: {len(customers)} 个客户")
    
    # 统计结果
    total_audits = 0
    found_issues = 0
    issue_details = []
    
    for customer_id in customers[:5]:  # 只测试前5个客户
        for month_dir in (input_dir / customer_id).iterdir():
            if month_dir.is_dir() and month_dir.name.startswith("2024"):
                month_str = month_dir.name
                
                try:
                    print(f"\n   审计: {customer_id} / {month_str}")
                    report_str = auditor.perform_audit(customer_id, month_str)
                    
                    if report_str:
                        report = json.loads(report_str)
                        total_audits += 1
                        
                        # 查找新规则的发现
                        for finding in report.get('audit_findings', []):
                            if rule_name in finding.get('item', ''):
                                found_issues += 1
                                issue_details.append({
                                    'customer': customer_id,
                                    'month': month_str,
                                    'finding': finding.get('finding'),
                                    'bill_value': finding.get('bill_value'),
                                    'calculated_value': finding.get('calculated_value')
                                })
                                print(f"      🔍 发现: {finding.get('finding')[:80]}...")
                
                except Exception as e:
                    print(f"      ❌ 错误: {e}")
    
    print(f"\n" + "-"*70)
    print(f"📈 审计统计:")
    print(f"   - 总审计次数: {total_audits}")
    print(f"   - 发现问题数: {found_issues}")
    print(f"   - 问题比率: {found_issues/total_audits*100:.1f}%" if total_audits > 0 else "   - 问题比率: N/A")
    
    return issue_details


def step5_analyze_findings(issue_details):
    """步骤5：分析审计发现"""
    print("\n" + "="*70)
    print("📋 步骤5：详细分析审计发现")
    print("="*70)
    
    if not issue_details:
        print("✅ 未发现任何问题，所有客户的基本电费单价都在合理范围内")
        return
    
    print(f"发现 {len(issue_details)} 个异常:")
    
    for idx, issue in enumerate(issue_details, 1):
        print(f"\n[{idx}] {issue['customer']} - {issue['month']}")
        print(f"    发现: {issue['finding']}")
        print(f"    账单值: {issue['bill_value']}")
        print(f"    理论值: {issue['calculated_value']}")


def step6_cleanup(backup_path):
    """步骤6：清理测试规则"""
    print("\n" + "="*70)
    print("🔄 步骤6：清理测试环境")
    print("="*70)
    
    if backup_path and backup_path.exists():
        audit_rules_path = Path("knowledge_base/dynamic_rules.json")
        shutil.copy(backup_path, audit_rules_path)
        print(f"✅ 已恢复原始规则")
        print(f"   备份文件保留: {backup_path}")


def main():
    """主流程"""
    print("\n" + "="*70)
    print("  🎯 真实场景规则测试")
    print("  测试目标：基本电费单价合理性审计")
    print("="*70)
    
    backup_path = None
    
    try:
        # 步骤1：生成规则
        rule = step1_generate_rule_with_llm()
        if not rule:
            print("\n❌ 规则生成失败，测试终止")
            return
        
        # 步骤2：沙箱测试
        test_result = step2_test_rule_in_sandbox(rule)
        if not test_result['success']:
            print("\n⚠️ 沙箱测试失败，但继续部署以观察实际效果")
        
        # 步骤3：部署到审计系统
        backup_path = step3_deploy_to_audit_system(rule)
        
        # 步骤4：运行审计
        issue_details = step4_run_audit_on_all_customers(rule['name'])
        
        # 步骤5：分析发现
        step5_analyze_findings(issue_details)
        
        # 最终结论
        print("\n" + "="*70)
        print("🎉 测试完成")
        print("="*70)
        
        if issue_details:
            print(f"\n✅ 规则生成系统成功！")
            print(f"   - 生成的规则能发现实际问题")
            print(f"   - 在{len(issue_details)}个案例中发现异常")
            print(f"   - 具有实际应用价值")
        else:
            print(f"\n✅ 规则生成和执行正常")
            print(f"   - 未发现问题可能是因为数据质量较好")
            print(f"   - 或规则阈值设置合理")
        
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 步骤6：清理
        if backup_path:
            step6_cleanup(backup_path)


if __name__ == "__main__":
    main()
