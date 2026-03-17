#!/usr/bin/env python3
"""专门检查学校用户的数据完整性"""
import os
import json

# 加载行业映射
mapping_path = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries/industry_mapping.json'
with open(mapping_path, 'r', encoding='utf-8') as f:
    industry_mapping = json.load(f)

# 获取所有学校用户ID
school_ids = [k for k, v in industry_mapping.items() if v.get('industry_name') == '学校']
print(f"industry_mapping中学校总数: {len(school_ids)}")

dataset_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'

schools_with_complete_data = []
schools_missing_data = []

for customer_id in school_ids:
    customer_path = os.path.join(dataset_dir, customer_id)
    
    if not os.path.exists(customer_path):
        schools_missing_data.append((customer_id, "客户目录不存在"))
        continue
    
    has_complete_month = False
    for month in os.listdir(customer_path):
        month_path = os.path.join(customer_path, month)
        profile_path = os.path.join(month_path, '用户档案.csv')
        detail_path = os.path.join(month_path, f'{month}.csv')
        
        if os.path.exists(profile_path) and os.path.exists(detail_path):
            has_complete_month = True
            break
    
    if has_complete_month:
        schools_with_complete_data.append(customer_id)
    else:
        schools_missing_data.append((customer_id, "所有月份都缺少必需文件"))

print(f"\n===== 学校数据完整性检查 =====")
print(f"具备完整数据的学校: {len(schools_with_complete_data)}")
print(f"数据不完整的学校: {len(schools_missing_data)}")

if schools_missing_data:
    print(f"\n前10个数据不完整的学校:")
    for cid, reason in schools_missing_data[:10]:
        print(f"  {cid}: {reason}")

print(f"\n结论: DataProcessor只能处理 {len(schools_with_complete_data)}/{len(school_ids)} 所学校")
