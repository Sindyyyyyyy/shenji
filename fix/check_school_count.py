#!/usr/bin/env python3
"""检查学校行业的用户数"""
import re
import json

# 1. 从HTML报告提取学校的客户数
with open('anomaly_comprehensive_report.html', 'r', encoding='utf-8') as f:
    html_content = f.read()

# 查找学校行的表格数据
school_pattern = r'<td[^>]*>学校</td>\s*<td[^>]*>(\d+)</td>\s*<td[^>]*>(\d+)</td>'
match = re.search(school_pattern, html_content)

if match:
    html_school_total = int(match.group(1))
    html_school_anomaly = int(match.group(2))
    print(f"HTML报告中学校数据:")
    print(f"  客户总数: {html_school_total}")
    print(f"  异常客户数: {html_school_anomaly}")
else:
    print("HTML报告中未找到学校数据")

# 2. 从industry_mapping统计学校数量
with open('anomaly_detection_engine/mock_data/mock_data_3097customers_11industries/industry_mapping.json', 'r', encoding='utf-8') as f:
    mapping = json.load(f)

school_count = sum(1 for v in mapping.values() if v.get('industry_name') == '学校')
print(f"\nindustry_mapping.json中学校实际数量: {school_count}户")

# 3. 对比
if match:
    if html_school_total == school_count:
        print(f"\n✅ 数据一致！HTML报告正确显示了所有{school_count}户学校")
    else:
        print(f"\n❌ 数据不一致！")
        print(f"   HTML显示: {html_school_total}户")
        print(f"   实际应有: {school_count}户")
        print(f"   差距: {school_count - html_school_total}户")
