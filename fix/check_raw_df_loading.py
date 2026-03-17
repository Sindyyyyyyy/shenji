#!/usr/bin/env python3
"""检查raw_df加载了多少客户"""
import os
import pandas as pd

dataset_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'

# 模拟 _load_raw_df 的逻辑
data = []
if not os.path.exists(dataset_dir):
    print("数据目录不存在")
else:
    customer_count = 0
    success_count = 0
    error_count = 0
    
    for customer_id in os.listdir(dataset_dir):
        if not customer_id.startswith('MOCK'): 
            continue
        
        customer_count += 1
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
                        success_count += 1
                        break  # 只读第一个月就break了
                except Exception as e:
                    error_count += 1
                    print(f"读取失败: {customer_id}/{month} - {e}")

    df = pd.DataFrame(data)
    unique_customers = df['customer_id'].nunique() if not df.empty else 0
    
    print(f"扫描的客户总数: {customer_count}")
    print(f"成功加载月份数: {success_count}")
    print(f"加载失败次数: {error_count}")
    print(f"raw_df中唯一客户数: {unique_customers}")
    print(f"raw_df总记录数: {len(df)}")
    
    if unique_customers < 3097:
        print(f"\n⚠️ 问题：只加载了 {unique_customers} 个客户，缺少 {3097 - unique_customers} 个")
