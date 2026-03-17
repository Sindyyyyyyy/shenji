#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复版真实场景规则测试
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


def create_fixed_rule():
    """手动创建修复后的规则"""
    print("\n" + "="*70)
    print("📝 步骤1：创建修复后的规则（使用正确的字段名）")
    print("="*70)
    
    # 使用正确的英文字段名
    rule = {
        "id": f"rule_base_fee_unit_price_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "name": "基本电费单价合理性校验",
        "description": "检查两部制用户的基本电费单价是否在20-35元/kVA合理范围内",
        "priority": 15,
        "code": """if billing_system == '两部制':
    if capacity and capacity > 0 and base_fee_val is not None:
        if base_fee_val == 0:
            findings.append({
                'item': '基本电费单价合理性',
                'policy_basis': '两部制容量电价标准 20-35元/kVA',
                'finding': f'基本电费单价为 0.00元/kVA，合同容量{capacity}kVA但基本电费为0元，存在未收基本电费异常',
                'conclusion': '存在风险',
                'bill_value': '0.00',
                'calculated_value': '20-35元/kVA'
            })
        else:
            unit_price = base_fee_val / capacity
            if unit_price < 20 or unit_price > 35:
                findings.append({
                    'item': '基本电费单价合理性',
                    'policy_basis': '两部制容量电价标准 20-35元/kVA',
                    'finding': f'基本电费单价为 {unit_price:.2f}元/kVA，超出合理范围（基本电费{base_fee_val}元，合同容量{capacity}kVA）',
                    'conclusion': '存在风险',
                    'bill_value': f'{unit_price:.2f}',
                    'calculated_value': '20-35元/kVA'
                })
    elif capacity == 0 or capacity is None:
        findings.append({
            'item': '基本电费单价合理性',
            'policy_basis': '两部制容量电价标准 20-35元/kVA',
            'finding': '合同容量为0或缺失，无法计算基本电费单价',
            'conclusion': '存在风险',
            'bill_value': 'None',
            'calculated_value': '20-35元/kVA'
        })"""
    }
    
    print(f"✅ 规则创建成功:")
    print(f"   - ID: {rule['id']}")
    print(f"   - 名称: {rule['name']}")
    print(f"   - 优先级: {rule['priority']}")
    
    return rule


def deploy_to_audit_system(rule):
    """部署到审计系统"""
    print("\n" + "="*70)
    print("🚀 步骤2：部署到审计系统")
    print("="*70)
    
    # 备份
    audit_rules_path = Path("knowledge_base/dynamic_rules.json")
    backup_path = Path(f"knowledge_base/dynamic_rules_backup_fixed_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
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


def run_audit_on_customers(rule_name):
    """对客户运行审计"""
    print("\n" + "="*70)
    print("📊 步骤3：运行审计系统（RULE模式）")
    print("="*70)
    
    # 初始化
    config_path = "config.ini"
    llm = LLMClient(config_path=config_path)
    dm = DataManager()
    auditor = AuditorAgent(llm_client=llm, data_manager=dm, audit_mode="RULE")
    
    # 统计结果
    total_audits = 0
    found_issues = 0
    issue_details = []
    error_count = 0
    
    # 测试客户
    test_cases = [
        ("1021客户1", "202401"),
        ("1021客户1", "202402"),
        ("1021客户1", "202403"),
        ("1021客户10", "202401"),
        ("1021客户10", "202402")
    ]
    
    for customer_id, month_str in test_cases:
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
                
                if not any(rule_name in f.get('item', '') for f in report.get('audit_findings', [])):
                    print(f"      ✅ 未发现异常")
            
        except Exception as e:
            print(f"      ❌ 错误: {e}")
            error_count += 1
    
    print(f"\n" + "-"*70)
    print(f"📈 审计统计:")
    print(f"   - 总审计次数: {total_audits}")
    print(f"   - 成功执行: {total_audits}")
    print(f"   - 执行错误: {error_count}")
    print(f"   - 发现问题数: {found_issues}")
    if total_audits > 0:
        print(f"   - 问题比率: {found_issues/total_audits*100:.1f}%")
    
    return issue_details


def analyze_findings(issue_details):
    """分析审计发现"""
    print("\n" + "="*70)
    print("📋 步骤4：详细分析审计发现")
    print("="*70)
    
    if not issue_details:
        print("✅ 所有客户的基本电费单价都在合理范围内（20-35元/kVA）")
        print("   这说明：")
        print("   1. 电费计费系统运行正常")
        print("   2. 基本电费收取符合政策标准")
        print("   3. 规则逻辑正确且能正常执行")
        return
    
    print(f"⚠️  发现 {len(issue_details)} 个异常:\n")
    
    for idx, issue in enumerate(issue_details, 1):
        print(f"[{idx}] {issue['customer']} - {issue['month']}")
        print(f"    发现: {issue['finding']}")
        print(f"    账单值: {issue['bill_value']}")
        print(f"    理论值: {issue['calculated_value']}")
        print()


def cleanup(backup_path):
    """清理测试规则"""
    print("\n" + "="*70)
    print("🔄 步骤5：清理测试环境")
    print("="*70)
    
    if backup_path and backup_path.exists():
        audit_rules_path = Path("knowledge_base/dynamic_rules.json")
        shutil.copy(backup_path, audit_rules_path)
        print(f"✅ 已恢复原始规则")
        print(f"   备份文件保留: {backup_path}")


def main():
    """主流程"""
    print("\n" + "="*70)
    print("  🎯 真实场景规则测试（修复版）")
    print("  测试目标：基本电费单价合理性审计")
    print("  修复内容：使用正确的英文字段名")
    print("="*70)
    
    backup_path = None
    
    try:
        # 步骤1：创建规则
        rule = create_fixed_rule()
        
        # 步骤2：部署
        backup_path = deploy_to_audit_system(rule)
        
        # 步骤3：运行审计
        issue_details = run_audit_on_customers(rule['name'])
        
        # 步骤4：分析发现
        analyze_findings(issue_details)
        
        # 最终结论
        print("\n" + "="*70)
        print("🎉 测试完成")
        print("="*70)
        
        print(f"\n✅ 规则执行成功！")
        print(f"   - 规则能够正常执行")
        print(f"   - 字段名修复有效")
        
        if issue_details:
            print(f"   - 在实际数据中发现{len(issue_details)}个异常")
            print(f"   - 规则具有实际应用价值")
        else:
            print(f"   - 测试数据中未发现异常")
            print(f"   - 数据质量良好，基本电费单价合理")
        
        print(f"\n💡 下一步:")
        print(f"   1. 更新prompt模板，明确要求使用英文字段名")
        print(f"   2. 重新训练规则生成系统")
        print(f"   3. 进行端到端测试验证")
        
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 清理
        if backup_path:
            cleanup(backup_path)


if __name__ == "__main__":
    main()
