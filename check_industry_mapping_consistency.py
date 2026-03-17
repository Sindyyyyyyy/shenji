#!/usr/bin/env python3
"""检查raw_df与industry_mapping的一致性"""
import pandas as pd
import json
import os

# 1. 加载raw_df
data = []
dataset_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
for customer_id in os.listdir(dataset_dir):
    if not customer_id.startswith('MOCK'): continue
    customer_path = os.path.join(dataset_dir, customer_id)
    for month in os.listdir(customer_path):
        profile_path = os.path.join(customer_path, month, '用户档案.csv')
        if os.path.exists(profile_path):
            try:
                temp_df = pd.read_csv(profile_path, encoding='utf-8')
                if not temp_df.empty:
                    row = temp_df.iloc[0].to_dict()
                    row['customer_id'] = customer_id
                    row['month'] = month
                    data.append(row)
                    break  # 只取第一个月
            except: pass

raw_df = pd.DataFrame(data)
print(f"raw_df中唯一客户数: {raw_df['customer_id'].nunique()}")

# 2. 加载industry_mapping
with open('anomaly_detection_engine/mock_data/mock_data_3097customers_11industries/industry_mapping.json', 'r', encoding='utf-8') as f:
    mapping = json.load(f)

school_in_mapping = [k for k, v in mapping.items() if v.get('industry_name') == '学校']
print(f"industry_mapping中学校数量: {len(school_in_mapping)}")

# 3. 检查raw_df中有多少学校客户ID存在于mapping中
raw_customer_ids = set(raw_df['customer_id'].unique())
school_in_both = [cid for cid in school_in_mapping if cid in raw_customer_ids]
print(f"同时存在于raw_df和mapping的学校: {len(school_in_both)}")

# 4. 检查missing
school_only_in_mapping = [cid for cid in school_in_mapping if cid not in raw_customer_ids]
print(f"只在mapping中但不在raw_df中的学校: {len(school_only_in_mapping)}")
if school_only_in_mapping:
    print(f"  示例: {school_only_in_mapping[:5]}")

# 5. 检查raw_df是否有用电类别字段
if '用电类别' in raw_df.columns:
    school_by_category = raw_df[raw_df['用电类别'] == '学校']['customer_id'].nunique()
    print(f"\nraw_df中'用电类别'='学校'的客户数: {school_by_category}")
