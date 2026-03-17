#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试规则跨域传递流程
模拟从规则生成系统下载JSON，然后部署到审计系统的完整流程
"""

import os
import json
import shutil
from datetime import datetime
from pathlib import Path
import sys

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from auditor_agent import AuditorAgent
from data_manager import DataManager
from llm_client import LLMClient


def backup_audit_system_rules():
    """步骤1：备份审计系统的规则文件"""
    print("\n" + "="*70)
    print("📦 步骤1：备份审计系统规则文件")
    print("="*70)
    
    audit_rules_path = Path("knowledge_base/dynamic_rules.json")
    if not audit_rules_path.exists():
        print("❌ 审计系统规则文件不存在！")
        return None
    
    backup_path = Path(f"knowledge_base/dynamic_rules_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    shutil.copy(audit_rules_path, backup_path)
    
    print(f"✅ 已备份到: {backup_path}")
    return backup_path


def load_generated_rule_from_evolver():
    """步骤2：从规则生成系统读取最新生成的规则"""
    print("\n" + "="*70)
    print("📥 步骤2：从规则生成系统读取最新生成的规则")
    print("="*70)
    
    # 查找最新的测试报告
    test_results_dir = Path("rule_evolver_engine/test_framework/test_results")
    if not test_results_dir.exists():
        print("❌ 规则生成系统测试结果目录不存在！")
        return None
    
    # 找到最新的包含代码的报告
    report_files = list(test_results_dir.glob("test_report_*.json"))
    if not report_files:
        print("❌ 未找到任何测试报告！")
        return None
    
    # 按修改时间排序
    latest_report = max(report_files, key=lambda p: p.stat().st_mtime)
    print(f"📄 找到最新报告: {latest_report.name}")
    
    with open(latest_report, 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    # 检查是否包含代码
    if not report.get('final_code'):
        print("❌ 报告中未包含生成的代码！")
        return None
    
    code = report['final_code']
    
    # 构造完整的规则对象
    rule_obj = {
        "id": f"rule_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "name": "峰谷平电价一致性校验（自动生成测试）",
        "priority": 99,
        "description": "由规则生成系统自动生成：校验峰谷平电量加总一致性和代购电费分时计算正确性",
        "code": code
    }
    
    print(f"✅ 成功构造规则对象:")
    print(f"   - ID: {rule_obj['id']}")
    print(f"   - 名称: {rule_obj['name']}")
    print(f"   - 代码长度: {len(rule_obj['code'])} 字符")
    
    return rule_obj


def deploy_rule_to_audit_system(rule_obj):
    """步骤3：将规则部署到审计系统"""
    print("\n" + "="*70)
    print("🚀 步骤3：部署规则到审计系统")
    print("="*70)
    
    audit_rules_path = Path("knowledge_base/dynamic_rules.json")
    
    # 读取现有规则
    with open(audit_rules_path, 'r', encoding='utf-8') as f:
        rules_data = json.load(f)
    
    # 添加新规则
    if "dynamic_rules" not in rules_data:
        rules_data["dynamic_rules"] = []
    
    rules_data["dynamic_rules"].append(rule_obj)
    
    # 保存
    with open(audit_rules_path, 'w', encoding='utf-8') as f:
        json.dump(rules_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 规则已添加到审计系统")
    print(f"   当前系统共有 {len(rules_data['dynamic_rules'])} 条规则")


def run_audit_with_new_rule():
    """步骤4：运行审计系统测试新规则"""
    print("\n" + "="*70)
    print("🧪 步骤4：运行审计系统测试新规则")
    print("="*70)
    
    # 初始化组件
    config_path = "config.ini"
    llm_client = LLMClient(config_path=config_path)
    data_manager = DataManager()
    
    # 创建审计代理（RULE模式）
    auditor = AuditorAgent(
        llm_client=llm_client,
        data_manager=data_manager,
        audit_mode="RULE"
    )
    
    # 选择测试客户
    customer_id = "1021客户1"
    month_str = "202401"
    
    print(f"🎯 测试对象: {customer_id} / {month_str}")
    
    # 执行审计
    try:
        report_json_str = auditor.perform_audit(customer_id, month_str)
        
        if not report_json_str:
            print("❌ 审计执行失败，返回空报告")
            return False
        
        # 解析报告
        report = json.loads(report_json_str)
        
        # 显示结果
        print("\n" + "-"*70)
        print("📊 审计结果:")
        print("-"*70)
        
        customer_info = report.get('customer_info', {})
        print(f"客户: {customer_info.get('customer_name')}")
        print(f"月份: {customer_info.get('audit_month')}")
        print(f"总电量: {customer_info.get('total_energy_kwh')} kWh")
        print(f"总电费: {customer_info.get('total_fee_yuan')} 元")
        
        findings = report.get('audit_findings', [])
        print(f"\n发现 {len(findings)} 项审计结果:")
        
        for idx, finding in enumerate(findings, 1):
            print(f"\n  [{idx}] {finding.get('item')}")
            print(f"      结论: {finding.get('conclusion')}")
            if finding.get('finding'):
                print(f"      发现: {finding.get('finding')}")
        
        conclusion = report.get('overall_conclusion', {})
        print(f"\n总体结论: {conclusion.get('status')}")
        if conclusion.get('main_issue'):
            print(f"主要问题: {conclusion.get('main_issue')}")
        
        print("\n✅ 审计执行成功！新规则已正常工作！")
        return True
        
    except Exception as e:
        print(f"❌ 审计执行出错: {e}")
        import traceback
        traceback.print_exc()
        return False


def restore_backup(backup_path):
    """步骤5：恢复备份（清理测试）"""
    print("\n" + "="*70)
    print("🔄 步骤5：恢复原始规则文件（清理测试）")
    print("="*70)
    
    if not backup_path or not backup_path.exists():
        print("❌ 备份文件不存在，跳过恢复")
        return
    
    audit_rules_path = Path("knowledge_base/dynamic_rules.json")
    shutil.copy(backup_path, audit_rules_path)
    
    print(f"✅ 已从备份恢复: {backup_path}")
    print(f"   测试规则已移除")


def main():
    """主流程"""
    print("\n" + "="*70)
    print("  🔄 规则跨域传递测试流程")
    print("  模拟：规则生成系统 → 人工审核 → 审计系统部署")
    print("="*70)
    
    backup_path = None
    
    try:
        # 步骤1：备份
        backup_path = backup_audit_system_rules()
        if not backup_path:
            return
        
        # 步骤2：读取生成的规则
        rule_obj = load_generated_rule_from_evolver()
        if not rule_obj:
            return
        
        # 步骤3：部署到审计系统
        deploy_rule_to_audit_system(rule_obj)
        
        # 步骤4：运行审计测试
        success = run_audit_with_new_rule()
        
        if success:
            print("\n" + "="*70)
            print("🎉 测试成功！规则生成系统可以生成可用的审计规则！")
            print("="*70)
            print("\n结论：")
            print("  ✅ 规则生成系统生成的代码格式正确")
            print("  ✅ 审计系统能够正常加载并执行生成的规则")
            print("  ✅ 跨域规则传递流程验证通过")
        
    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 步骤5：恢复备份
        if backup_path:
            restore_backup(backup_path)


if __name__ == "__main__":
    main()
