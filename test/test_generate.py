import os
import json

# 创建输出文件夹
output_dir = "新数据格式模拟数据"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 创建用户文件夹
user_dir = os.path.join(output_dir, "用户001")
if not os.path.exists(user_dir):
    os.makedirs(user_dir)

# 创建月份文件夹
month_dir = os.path.join(user_dir, "202602")
if not os.path.exists(month_dir):
    os.makedirs(month_dir)

# 生成测试数据
test_data = {
    "用户ID": "用户001",
    "用户名": "测试用户",
    "行业类别": "商业",
    "月份": "202602",
    "用电数据": [
        {
            "日期": "2026-02-01",
            "用电量(kWh)": 150.5,
            "电费(元)": 75.25,
            "峰时电量(kWh)": 60.2,
            "峰时电费(元)": 30.1,
            "平时电量(kWh)": 45.15,
            "平时电费(元)": 22.58,
            "谷时电量(kWh)": 45.15,
            "谷时电费(元)": 22.58,
            "功率因数": 0.9,
            "力调电费(元)": -5.0,
            "基本电费(元)": 0,
            "总电费(元)": 70.25
        }
    ]
}

# 写入JSON文件
json_file = os.path.join(month_dir, "电费电量明细.json")
with open(json_file, 'w', encoding='utf-8') as f:
    json.dump(test_data, f, ensure_ascii=False, indent=2)

print("测试数据生成完成！")
print(f"生成的文件：{json_file}")
