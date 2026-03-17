#!/usr/bin/env python3
"""检查数据量"""

from comprehensive_visualizer import ComprehensiveVisualizer

print("正在加载数据...")
viz = ComprehensiveVisualizer(use_cache=False, selected_industries=None)

print(f"\n数据统计：")
print(f"  总客户数: {len(viz.raw_df['customer_id'].unique())}")
print(f"  总记录数: {len(viz.raw_df)}")

groups = viz._group_by_industry()
print(f"\n行业分组: {len(groups)}个")
for name, data in groups.items():
    print(f"  {name}: {data['total_customers']}户, 异常{data['anomaly_count']}户")

print(f"\n总统计:")
print(f"  总客户: {sum(g['total_customers'] for g in groups.values())}")
print(f"  总异常: {sum(g['anomaly_count'] for g in groups.values())}")
