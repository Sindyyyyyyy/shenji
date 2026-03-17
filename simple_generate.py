import os
import json
import csv
import random

# 定义行业类别
INDUSTRY_CATEGORIES = ["大工业用电", "商业", "非工业", "农业灌溉", "居民生活"]

# 定义月份
MONTH = "202602"

# 定义输出文件夹
OUTPUT_DIR = "新数据格式模拟数据"

# 创建输出文件夹
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# 生成随机浮点数
def rand_float(min_val, max_val):
    return round(random.uniform(min_val, max_val), 2)

# 生成单个用户数据
def generate_user_data(user_id):
    # 创建用户文件夹
    user_folder = os.path.join(OUTPUT_DIR, f"用户{user_id:03d}")
    if not os.path.exists(user_folder):
        os.makedirs(user_folder)
    
    # 创建月份文件夹
    month_folder = os.path.join(user_folder, MONTH)
    if not os.path.exists(month_folder):
        os.makedirs(month_folder)
    
    # 随机选择行业
    industry = random.choice(INDUSTRY_CATEGORIES)
    
    # 根据行业生成数据
    if industry == "大工业用电":
        usage = rand_float(1000, 5000)
        fee = rand_float(500, 2500)
    elif industry == "商业":
        usage = rand_float(100, 1000)
        fee = rand_float(50, 500)
    elif industry == "非工业":
        usage = rand_float(50, 500)
        fee = rand_float(25, 250)
    elif industry == "农业灌溉":
        usage = rand_float(200, 1000)
        fee = rand_float(50, 200)
    else:  # 居民生活
        usage = rand_float(5, 50)
        fee = rand_float(2.5, 25)
    
    # 生成30天的数据
    daily_data = []
    for day in range(1, 31):
        data = {
            "日期": f"2026-02-{day:02d}",
            "用电量(kWh)": rand_float(usage*0.9, usage*1.1),
            "电费(元)": rand_float(fee*0.9, fee*1.1),
            "峰时电量(kWh)": rand_float(usage*0.3, usage*0.4),
            "峰时电费(元)": rand_float(fee*0.3, fee*0.4),
            "平时电量(kWh)": rand_float(usage*0.25, usage*0.35),
            "平时电费(元)": rand_float(fee*0.25, fee*0.35),
            "谷时电量(kWh)": rand_float(usage*0.25, usage*0.35),
            "谷时电费(元)": rand_float(fee*0.25, fee*0.35),
            "功率因数": rand_float(0.8, 1.0),
            "力调电费(元)": rand_float(-50, 50),
            "基本电费(元)": rand_float(0, 1000) if industry == "大工业用电" else 0,
            "总电费(元)": rand_float(fee*0.9, fee*1.1)
        }
        daily_data.append(data)
    
    # 生成JSON文件
    json_path = os.path.join(month_folder, "电费电量明细.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            "用户ID": f"用户{user_id:03d}",
            "用户名": f"虚拟用户{user_id}",
            "行业类别": industry,
            "月份": MONTH,
            "用电数据": daily_data
        }, f, ensure_ascii=False, indent=2)
    
    # 生成CSV文件
    csv_path = os.path.join(month_folder, "电费电量明细.csv")
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(["日期", "用电量(kWh)", "电费(元)", "峰时电量(kWh)", "峰时电费(元)",
                        "平时电量(kWh)", "平时电费(元)", "谷时电量(kWh)", "谷时电费(元)",
                        "功率因数", "力调电费(元)", "基本电费(元)", "总电费(元)"])
        for data in daily_data:
            writer.writerow([data["日期"], data["用电量(kWh)"], data["电费(元)"],
                           data["峰时电量(kWh)"], data["峰时电费(元)"],
                           data["平时电量(kWh)"], data["平时电费(元)"],
                           data["谷时电量(kWh)"], data["谷时电费(元)"],
                           data["功率因数"], data["力调电费(元)"],
                           data["基本电费(元)"], data["总电费(元)"])

# 主函数
def main():
    print("开始生成虚拟数据...")
    for i in range(1, 501):
        generate_user_data(i)
        if i % 10 == 0:
            print(f"已生成 {i} 个用户数据")
    print("生成完成！数据保存到：新数据格式模拟数据")

if __name__ == "__main__":
    main()
