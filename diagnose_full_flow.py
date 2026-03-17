#!/usr/bin/env python3
"""完整诊断数据流程"""
from comprehensive_visualizer import ComprehensiveVisualizer
import json

# 强制不使用缓存
viz = ComprehensiveVisualizer(use_cache=False)

print("===== 数据加载情况 =====")
print(f"raw_df记录数: {len(viz.raw_df)}")
print(f"raw_df唯一客户数: {viz.raw_df['customer_id'].nunique()}")
print(f"industry_mapping客户数: {len(viz.industry_mapping)}")

# 检查学校映射
school_mapping = {k: v for k, v in viz.industry_mapping.items() if v.get('industry_name') == '学校'}
print(f"\nindustry_mapping中学校数量: {len(school_mapping)}")

# 检查异常检测结果
print(f"\n===== 异常检测结果 =====")
print(f"all_results数量: {len(viz.all_results)}")
print(f"significant_anomalies数量: {len(viz.significant_anomalies)}")

# 检查all_results中的学校客户
school_in_results = [r for r in viz.all_results if viz._get_customer_industry(r.customer_id) == '学校']
print(f"all_results中学校客户数: {len(school_in_results)}")

# 检查分组统计
industry_groups = viz._group_by_industry()
if '学校' in industry_groups:
    school_group = industry_groups['学校']
    print(f"\n===== 学校行业分组 =====")
    print(f"total_customers: {school_group['total_customers']}")
    print(f"anomaly_count: {school_group['anomaly_count']}")
else:
    print("\n⚠️ '学校'不在industry_groups中！")
    print(f"当前行业分组: {list(industry_groups.keys())}")
