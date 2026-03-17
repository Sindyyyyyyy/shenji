import os
import json
import csv
import random

# 定义行业类别
INDUSTRY_CATEGORIES = ["大工业用电", "商业", "非工业", "农业灌溉", "居民生活"]

# 定义月份（生成2026年2月的数据）
MONTH = "202602"

# 定义输出文件夹
OUTPUT_DIR = "新数据格式模拟数据"

# 清除现有文件夹
if os.path.exists(OUTPUT_DIR):
    import shutil
    shutil.rmtree(OUTPUT_DIR)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 生成随机数据的辅助函数
def generate_random_float(min_val, max_val, decimal_places=2):
    return round(random.uniform(min_val, max_val), decimal_places)

# 生成虚拟用户数据
def generate_virtual_user_data(user_id):
    user_info = {
        "用户ID": f"用户{user_id:03d}",
        "用户名": f"虚拟用户{user_id}",
        "行业类别": random.choice(INDUSTRY_CATEGORIES),
        "月份": MONTH
    }
    
    detailed_data = []
    industry = user_info["行业类别"]
    
    if industry == "大工业用电":
        for i in range(1, 31):
            data = {
                "日期": f"2026-02-{i:02d}",
                "用电量(kWh)": generate_random_float(1000, 5000),
                "电费(元)": generate_random_float(500, 2500),
                "峰时电量(kWh)": generate_random_float(400, 2000),
                "峰时电费(元)": generate_random_float(200, 1000),
                "平时电量(kWh)": generate_random_float(300, 1500),
                "平时电费(元)": generate_random_float(150, 750),
                "谷时电量(kWh)": generate_random_float(300, 1500),
                "谷时电费(元)": generate_random_float(150, 750),
                "功率因数": generate_random_float(0.85, 0.99),
                "力调电费(元)": generate_random_float(-100, 100),
                "基本电费(元)": generate_random_float(500, 1500),
                "总电费(元)": generate_random_float(1500, 5000)
            }
            detailed_data.append(data)
    elif industry == "商业":
        for i in range(1, 31):
            data = {
                "日期": f"2026-02-{i:02d}",
                "用电量(kWh)": generate_random_float(100, 1000),
                "电费(元)": generate_random_float(50, 500),
                "峰时电量(kWh)": generate_random_float(40, 400),
                "峰时电费(元)": generate_random_float(20, 200),
                "平时电量(kWh)": generate_random_float(30, 300),
                "平时电费(元)": generate_random_float(15, 150),
                "谷时电量(kWh)": generate_random_float(30, 300),
                "谷时电费(元)": generate_random_float(15, 150),
                "功率因数": generate_random_float(0.8, 0.95),
                "力调电费(元)": generate_random_float(-50, 50),
                "基本电费(元)": 0,
                "总电费(元)": generate_random_float(50, 500)
            }
            detailed_data.append(data)
    elif industry == "非工业":
        for i in range(1, 31):
            data = {
                "日期": f"2026-02-{i:02d}",
                "用电量(kWh)": generate_random_float(50, 500),
                "电费(元)": generate_random_float(25, 250),
                "峰时电量(kWh)": generate_random_float(20, 200),
                "峰时电费(元)": generate_random_float(10, 100),
                "平时电量(kWh)": generate_random_float(15, 150),
                "平时电费(元)": generate_random_float(7.5, 75),
                "谷时电量(kWh)": generate_random_float(15, 150),
                "谷时电费(元)": generate_random_float(7.5, 75),
                "功率因数": generate_random_float(0.75, 0.9),
                "力调电费(元)": generate_random_float(-25, 25),
                "基本电费(元)": 0,
                "总电费(元)": generate_random_float(25, 250)
            }
            detailed_data.append(data)
    elif industry == "农业灌溉":
        for i in range(1, 31):
            data = {
                "日期": f"2026-02-{i:02d}",
                "用电量(kWh)": generate_random_float(200, 1000),
                "电费(元)": generate_random_float(50, 200),
                "峰时电量(kWh)": generate_random_float(80, 400),
                "峰时电费(元)": generate_random_float(20, 80),
                "平时电量(kWh)": generate_random_float(60, 300),
                "平时电费(元)": generate_random_float(15, 60),
                "谷时电量(kWh)": generate_random_float(60, 300),
                "谷时电费(元)": generate_random_float(15, 60),
                "功率因数": generate_random_float(0.7, 0.85),
                "力调电费(元)": generate_random_float(-20, 20),
                "基本电费(元)": 0,
                "总电费(元)": generate_random_float(50, 200)
            }
            detailed_data.append(data)
    else:  # 居民生活
        for i in range(1, 31):
            data = {
                "日期": f"2026-02-{i:02d}",
                "用电量(kWh)": generate_random_float(5, 50),
                "电费(元)": generate_random_float(2.5, 25),
                "峰时电量(kWh)": generate_random_float(2, 20),
                "峰时电费(元)": generate_random_float(1, 10),
                "平时电量(kWh)": generate_random_float(1.5, 15),
                "平时电费(元)": generate_random_float(0.75, 7.5),
                "谷时电量(kWh)": generate_random_float(1.5, 15),
                "谷时电费(元)": generate_random_float(0.75, 7.5),
                "功率因数": 1.0,
                "力调电费(元)": 0,
                "基本电费(元)": 0,
                "总电费(元)": generate_random_float(2.5, 25)
            }
            detailed_data.append(data)
    
    return user_info, detailed_data

# 生成JSON文件
def generate_json_file(user_info, detailed_data):
    user_id = user_info["用户ID"]
    month = user_info["月份"]
    
    user_dir = os.path.join(OUTPUT_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    
    month_dir = os.path.join(user_dir, month)
    os.makedirs(month_dir, exist_ok=True)
    
    json_data = {
        "用户信息": user_info,
        "用电数据": detailed_data
    }
    
    json_file = os.path.join(month_dir, "电费电量明细.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    return json_file

# 生成CSV文件
def generate_csv_file(user_info, detailed_data):
    user_id = user_info["用户ID"]
    month = user_info["月份"]
    
    user_dir = os.path.join(OUTPUT_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    
    month_dir = os.path.join(user_dir, month)
    os.makedirs(month_dir, exist_ok=True)
    
    csv_columns = [
        "日期", "用电量(kWh)", "电费(元)", "峰时电量(kWh)", "峰时电费(元)",
        "平时电量(kWh)", "平时电费(元)", "谷时电量(kWh)", "谷时电费(元)",
        "功率因数", "力调电费(元)", "基本电费(元)", "总电费(元)"
    ]
    
    csv_file = os.path.join(month_dir, "电费电量明细.csv")
    with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=csv_columns)
        writer.writeheader()
        for data in detailed_data:
            writer.writerow(data)
    
    return csv_file

# 主函数
def main():
    print("开始生成虚拟数据...")
    
    for user_id in range(1, 501):
        user_info, detailed_data = generate_virtual_user_data(user_id)
        generate_json_file(user_info, detailed_data)
        generate_csv_file(user_info, detailed_data)
        
        if user_id % 10 == 0:
            print(f"已生成 {user_id} 个用户的数据")
    
    print("虚拟数据生成完成！")
    print(f"数据已保存到 {OUTPUT_DIR} 文件夹")

if __name__ == "__main__":
    main()
