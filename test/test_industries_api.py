#!/usr/bin/env python3
"""测试行业API"""

from comprehensive_visualizer import ComprehensiveVisualizer

# 测试获取行业列表
result = ComprehensiveVisualizer.get_available_industries(
    'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
)

print("=" * 60)
print("📊 数据集行业分析")
print("=" * 60)

# 显示细分行业
industry_names = sorted(list(result.get('industry_names', [])))
print(f"\n✅ 细分行业列表（{len(industry_names)}个）:")
for i, ind in enumerate(industry_names, 1):
    print(f"  {i}. {ind}")

# 显示大类
user_categories = sorted(list(result.get('user_categories', [])))
print(f"\n📁 用电大类（{len(user_categories)}个）:")
for i, cat in enumerate(user_categories, 1):
    print(f"  {i}. {cat}")

print("\n" + "=" * 60)
print(f"✨ 前端应该显示 {len(industry_names)} 个细分行业供用户选择")
print("=" * 60)
