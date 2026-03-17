import csv
import os
from datetime import datetime

# 输入文件路径
input_file = "新格式数据\generated_electricity_data.csv"

# 读取CSV文件 utf8-bom格式
with open(input_file, 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    headers = reader.fieldnames
    rows = list(reader)

# 按用户分组
user_groups = {}
for row in rows:
    user_name = row['开户用户名称']
    if user_name not in user_groups:
        user_groups[user_name] = []
    user_groups[user_name].append(row)

# 处理每个用户的数据
for user_name, user_rows in user_groups.items():
    # 为每个用户创建文件夹
    user_folder = user_name
    if not os.path.exists(user_folder):
        os.makedirs(user_folder)
    
    # 按月份分组数据
    monthly_data = {}
    for row in user_rows:
        # 解析用电开始日期
        start_date_str = row['用电开始日期']
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d %H:%M:%S.%f')
            year_month = start_date.strftime('%Y%m')
        except:
            # 如果日期格式不正确，使用默认值
            year_month = '202507'
        
        if year_month not in monthly_data:
            monthly_data[year_month] = []
        monthly_data[year_month].append(row)
    
    # 为每个月份创建文件夹并写入数据
    for year_month, month_rows in monthly_data.items():
        # 创建月份文件夹
        month_folder = os.path.join(user_folder, year_month)
        if not os.path.exists(month_folder):
            os.makedirs(month_folder)
        
        # 写入数据到电费电量明细.csv
        output_file = os.path.join(month_folder, '电费电量明细.csv')
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(month_rows)

print("处理完成！")
print(f"共处理 {len(user_groups)} 个用户的数据")
