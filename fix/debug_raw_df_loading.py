#!/usr/bin/env python3
"""调试raw_df加载过程，找出数据丢失原因"""
import os
import pandas as pd

dataset_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'
data = []
errors = []
success_count = 0
total_customers = 0

for customer_id in os.listdir(dataset_dir):
    if not customer_id.startswith('MOCK'): 
        continue
    
    total_customers += 1
    customer_path = os.path.join(dataset_dir, customer_id)
    customer_months_loaded = 0
    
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
                    customer_months_loaded += 1
            except Exception as e:
                errors.append(f"{customer_id}/{month}: {str(e)}")
    
    if customer_months_loaded > 0:
        success_count += 1

df = pd.DataFrame(data)
unique_customers = df['customer_id'].nunique() if not df.empty else 0

print(f"===== 数据加载统计 =====")
print(f"扫描的客户总数: {total_customers}")
print(f"成功加载数据的客户: {success_count}")
print(f"加载失败的客户: {total_customers - success_count}")
print(f"总记录数（客户-月份组合）: {len(df)}")
print(f"DataFrame中唯一客户数: {unique_customers}")
print(f"\n加载错误数量: {len(errors)}")

if errors:
    print("\n前10个错误:")
    for err in errors[:10]:
        print(f"  {err}")

# 检查是否所有客户都被加载
if unique_customers < 3097:
    print(f"\n⚠️ 警告：只加载了{unique_customers}/{3097}个客户")
    print("可能原因：")
    print("  1. 部分客户没有任何月份数据")
    print("  2. CSV文件格式问题")
    print("  3. 文件编码问题")
else:
    print(f"\n✅ 成功加载所有{unique_customers}个客户的数据！")
