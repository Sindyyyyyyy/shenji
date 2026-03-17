#!/usr/bin/env python3
"""检查数据完整性"""
import os

data_dir = 'anomaly_detection_engine/mock_data/mock_data_3097customers_11industries'

total = 0
missing_profile = 0
missing_months = 0
valid_customers = []

for cid in os.listdir(data_dir):
    cpath = os.path.join(data_dir, cid)
    if os.path.isdir(cpath) and cid.startswith('MOCK'):
        total += 1
        
        months = [m for m in os.listdir(cpath) if os.path.isdir(os.path.join(cpath, m)) and m.isdigit() and len(m) == 6]
        
        if len(months) == 0:
            missing_months += 1
        else:
            profile_exists = any(os.path.exists(os.path.join(cpath, m, '用户档案.csv')) for m in months)
            if not profile_exists:
                missing_profile += 1
            else:
                valid_customers.append(cid)

print(f'总客户数: {total}')
print(f'缺少月份目录: {missing_months}')
print(f'缺少用户档案: {missing_profile}')
print(f'有效客户数: {len(valid_customers)}')
print(f'预期成功处理: {len(valid_customers)} 户')
print(f'实际缓存结果: 1462 户')
print(f'差距: {len(valid_customers) - 1462} 户未被检测引擎处理')
