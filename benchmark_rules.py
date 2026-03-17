
import json
import os
import pandas as pd
from auditor_agent import AuditorAgent
from data_manager import DataManager
from llm_client import LLMClient
from test_cases_gold_standard import GOLD_STANDARD

def run_comprehensive_benchmark():
    print("="*50)
    print("开始执行规则引擎 vs 人工审计报告 (黄金标准) 全量对标测试")
    print("="*50)
    
    # 1. 初始化
    dm = DataManager()
    llm = LLMClient()
    # 强制开启规则模式
    agent = AuditorAgent(llm, dm, audit_mode="RULE")
    
    results = []
    
    # 2. 遍历黄金标准用例
    for (batch_path, customer_id, month), expected_risks in GOLD_STANDARD.items():
        print(f"\n[测试中] 客户: {customer_id}, 月份: {month} (批次: {batch_path})")
        
        # 运行规则审计
        try:
            # 升级后的 AuditorAgent._perform_rule_based_audit 需要支持 batch_path
            report_json_str = agent._perform_rule_based_audit(customer_id, month, batch_path=batch_path)

            if not report_json_str:
                print(f"❌ 审计失败: 未能生成报告")
                continue
                
            report = json.loads(report_json_str)
            if "error" in report:
                print(f"❌ 审计错误: {report['error']}")
                results.append({
                    "customer": customer_id,
                    "month": month,
                    "status": "ERROR",
                    "error": report["error"]
                })
                continue

            findings = report.get("audit_findings", [])
            
            # 提取实际发现的风险点关键词
            actual_risks = [f["item"] for f in findings if f["conclusion"] == "存在风险"]
            
            # 简单的匹配逻辑：检查预期风险的关键词是否出现在实际发现中
            matched = []
            missed = []
            
            for exp in expected_risks:
                # 提取核心关键词进行模糊匹配
                found = False
                # 预定义的同义词/关联词组
                synonyms = [
                    ["电价", "单价", "算术", "行"],
                    ["基金", "基数"],
                    ["计费制度", "两部制", "单一制"],
                    ["字段错位", "单位混淆", "展示混乱"],
                    ["基本电费", "需量", "容量"]
                ]
                
                for act in actual_risks:
                    # 1. 直接包含
                    if exp in act or act in exp:
                        found = True
                        break
                    # 2. 关键词交叉匹配
                    keywords = ["计费制度", "基金", "电价", "基数", "基本电费", "字段错位", "输配电价", "单价", "算术"]
                    for kw in keywords:
                        if kw in exp and kw in act:
                            found = True
                            break
                    if found: break
                    # 3. 同义词匹配
                    for group in synonyms:
                        if any(s in exp for s in group) and any(s in act for s in group):
                            found = True
                            break
                    if found: break
                
                if found:
                    matched.append(exp)
                else:
                    missed.append(exp)
            
            # 记录结果
            status = "PASS" if not missed else "FAIL"
            results.append({
                "customer": customer_id,
                "month": month,
                "status": status,
                "matched": matched,
                "missed": missed,
                "actual": actual_risks
            })
            
            if status == "PASS":
                print(f"✅ 通过: 成功捕获所有预期风险点")
            else:
                print(f"❌ 失败: 漏报了 {missed}")
                print(f"   实际捕获: {actual_risks}")

        except Exception as e:
            print(f"💥 运行出错: {e}")
            results.append({
                "customer": customer_id,
                "month": month,
                "status": "ERROR",
                "error": str(e)
            })

    # 3. 总结报告
    print("\n" + "="*50)
    print("对标测试最终总结")
    print("="*50)
    total = len(results)
    passed = len([r for r in results if r["status"] == "PASS"])
    failed = len([r for r in results if r["status"] == "FAIL"])
    errors = len([r for r in results if r["status"] == "ERROR"])
    
    print(f"总用例数: {total}")
    print(f"成功 (100%匹配): {passed}")
    print(f"失败 (存在漏报): {failed}")
    print(f"错误 (运行异常): {errors}")
    print(f"召回率 (Recall): {passed/total*100:.2f}%" if total > 0 else "N/A")
    
    if failed > 0:
        print("\n待优化清单 (漏报项):")
        for r in results:
            if r["status"] == "FAIL":
                print(f"- {r['customer']} ({r['month']}): 漏报 {r['missed']}")

if __name__ == "__main__":
    run_comprehensive_benchmark()
