#!/usr/bin/env python3
"""检查数据文件完整性"""
import os

dataset_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'

total_customers = 0
customers_with_all_files = 0
customers_missing_files = 0
missing_details = []

for customer_id in os.listdir(dataset_dir):
    if not customer_id.startswith('MOCK'):
        continue
    
    total_customers += 1
    customer_path = os.path.join(dataset_dir, customer_id)
    
    has_all_required = False
    for month in os.listdir(customer_path):
        month_path = os.path.join(customer_path, month)
        profile_path = os.path.join(month_path, '用户档案.csv')
        detail_path = os.path.join(month_path, f'{month}.csv')
        
        if os.path.exists(profile_path) and os.path.exists(detail_path):
            has_all_required = True
            break
    
    if has_all_required:
        customers_with_all_files += 1
    else:
        customers_missing_files += 1
        if len(missing_details) < 10:
            missing_details.append(customer_id)

print(f"===== 数据完整性检查 =====")
print(f"客户总数: {total_customers}")
print(f"至少有一个月份具备完整文件的客户: {customers_with_all_files}")
print(f"所有月份都缺失文件的客户: {customers_missing_files}")
print(f"\n缺失文件的客户示例: {missing_details[:5]}")
