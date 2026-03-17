import os

# 创建输出文件夹
output_dir = "新数据格式模拟数据"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)
    print(f"创建文件夹：{output_dir}")

# 创建用户文件夹
user_dir = os.path.join(output_dir, "用户001")
if not os.path.exists(user_dir):
    os.makedirs(user_dir)
    print(f"创建文件夹：{user_dir}")

# 创建月份文件夹
month_dir = os.path.join(user_dir, "202602")
if not os.path.exists(month_dir):
    os.makedirs(month_dir)
    print(f"创建文件夹：{month_dir}")

# 创建测试文件
with open(os.path.join(month_dir, "电费电量明细.txt"), "w", encoding="utf-8") as f:
    f.write("测试数据\n")
    f.write("日期: 2026-02-01\n")
    f.write("用电量(kWh): 100.0\n")
    f.write("电费(元): 50.0\n")

print("测试数据生成完成！")
