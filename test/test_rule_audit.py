
import os
from main_auditor import MainAuditor

def test_rule_mode():
    print("开始测试规则引擎模式...")
    
    # 确保 config.ini 设置为 RULE 模式
    # (已经在之前的步骤中修改过了)
    
    try:
        auditor = MainAuditor()
        print(f"当前审计模式: {auditor.audit_mode}")
        
        # 测试单次审计
        customer_id = "1021客户1"
        month_str = "202401"
        
        success = auditor.run_single_audit(customer_id, month_str)
        
        if success:
            print(f"单次审计测试成功！")
            report_path = auditor.data_manager.get_output_path(customer_id, month_str, "audit_report_R1.json")
            if os.path.exists(report_path):
                with open(report_path, 'r', encoding='utf-8') as f:
                    print("生成的报告内容摘要:")
                    import json
                    report = json.load(f)
                    print(json.dumps(report, ensure_ascii=False, indent=2)[:500] + "...")
        else:
            print("单次审计测试失败。")
            
    except Exception as e:
        print(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_rule_mode()
