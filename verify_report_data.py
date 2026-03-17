#!/usr/bin/env python3
"""验证HTML报告中的数据统计"""
import re

# 读取HTML报告
with open('anomaly_comprehensive_report.html', 'r', encoding='utf-8') as f:
    html_content = f.read()

# 提取总客户数（从顶部统计卡片）
total_match = re.search(r'<div[^>]*>客户总数</div>\s*<div[^>]*>(\d+)</div>', html_content)
anomaly_match = re.search(r'<div[^>]*>异常客户数</div>\s*<div[^>]*>(\d+)</div>', html_content)

if total_match:
    total_customers = int(total_match.group(1))
    print(f"✅ 报告中显示客户总数: {total_customers}")
    
    if total_customers == 3097:
        print("✅ 客户数量正确！(3097户)")
    else:
        print(f"❌ 客户数量错误！预期3097户，实际{total_customers}户")
else:
    print("❌ 无法从报告中提取客户总数")

if anomaly_match:
    anomaly_customers = int(anomaly_match.group(1))
    print(f"✅ 报告中显示异常客户数: {anomaly_customers}")

# 提取行业分布表中的客户数总和
industry_table_match = re.search(r'<tbody>(.*?)</tbody>', html_content, re.DOTALL)
if industry_table_match:
    table_content = industry_table_match.group(1)
    # 匹配每一行的客户总数（第二列）
    row_totals = re.findall(r'<td[^>]*class=\'p-2 text-center text-slate-600\'>(\d+)</td>', table_content)
    
    if row_totals:
        industry_total = sum(int(x) for x in row_totals)
        print(f"\n行业分布表统计：")
        print(f"  各行业客户数总和: {industry_total}")
        
        if industry_total == 3097:
            print("  ✅ 行业分布表数据一致！")
        else:
            print(f"  ❌ 行业分布表数据不一致！预期3097，实际{industry_total}")

print("\n验证完成！")
