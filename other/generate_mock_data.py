#!/usr/bin/env python3
"""
生成模拟电量电费明细数据

按照Excel文件格式生成500个用户的虚拟数据，存储在test_0204文件夹中
格式：test_0204\用户名称-月份\具体数据文件
"""

import os
import json
import random
import datetime
import pandas as pd

# 配置参数
OUTPUT_DIR = "test_0204"
USER_COUNT = 500
MONTHS = ["202601", "202602", "202603"]  # 生成3个月的数据

# 开户用电类别配置
ELECTRICITY_TYPES = {
    "大工业用电": {
        "code": 100,
        "voltage_levels": ["交流10KV", "交流35KV"],
        "metering_methods": ["高供高计"],
        "user_categories": ["专线专变客户"],
        "capacity_range": (1000, 20000),
        "electricity_range": (100000, 2000000),
        "fee_range": (50000, 1000000)
    },
    "商业": {
        "code": 200,
        "voltage_levels": ["交流380V", "交流10KV"],
        "metering_methods": ["高供低计", "低供低计"],
        "user_categories": ["一般专变客户", "公变客户"],
        "capacity_range": (100, 1000),
        "electricity_range": (10000, 100000),
        "fee_range": (5000, 50000)
    },
    "非工业": {
        "code": 300,
        "voltage_levels": ["交流380V", "交流10KV"],
        "metering_methods": ["高供低计", "低供低计"],
        "user_categories": ["一般专变客户", "公变客户"],
        "capacity_range": (50, 500),
        "electricity_range": (5000, 50000),
        "fee_range": (2000, 20000)
    },
    "农业灌溉": {
        "code": 400,
        "voltage_levels": ["交流380V", "交流10KV"],
        "metering_methods": ["低供低计"],
        "user_categories": ["公变客户"],
        "capacity_range": (10, 200),
        "electricity_range": (1000, 20000),
        "fee_range": (500, 10000)
    },
    "居民生活": {
        "code": 500,
        "voltage_levels": ["交流220V", "交流380V"],
        "metering_methods": ["低供低计"],
        "user_categories": ["公变客户"],
        "capacity_range": (2, 10),
        "electricity_range": (100, 1000),
        "fee_range": (50, 500)
    }
}

# 时段类型
TIME_PERIODS = ["尖峰", "峰 ", "平 ", "谷 "]

# 地址池
ADDRESSES = [
    "广东省广州市番禺区新化镇",
    "广东省广州市番禺区大石镇",
    "广东省广州市番禺区洛浦镇",
    "广东省广州市番禺区南村镇",
    "广东省广州市番禺区化龙镇"
]

# 行业分类编码
INDUSTRY_CODES = {
    "大工业用电": ["IC3401", "IC3402", "IC3403"],
    "商业": ["IM8401", "IM8402", "IM8403"],
    "非工业": ["IN0001", "IN0002", "IN0003"],
    "农业灌溉": ["IA01100", "IA01200", "IA01300"],
    "居民生活": ["IR0001", "IR0002", "IR0003"]
}

def generate_user_data(user_id):
    """生成单个用户的数据"""
    # 随机选择用电类别
    electricity_type = random.choice(list(ELECTRICITY_TYPES.keys()))
    type_config = ELECTRICITY_TYPES[electricity_type]
    
    # 生成用户基本信息
    user_name = f"用户{user_id:03d}"
    address = random.choice(ADDRESSES)
    voltage_level = random.choice(type_config["voltage_levels"])
    metering_method = random.choice(type_config["metering_methods"])
    user_category = random.choice(type_config["user_categories"])
    
    # 生成容量和电量数据
    capacity = random.randint(*type_config["capacity_range"])
    electricity = random.randint(*type_config["electricity_range"])
    total_fee = random.uniform(*type_config["fee_range"])
    
    # 生成用户编号
    user_number = f"8001300528{user_id:06d}"
    
    # 生成行业分类编码
    industry_code = random.choice(INDUSTRY_CODES[electricity_type])
    
    # 生成时段电量数据
    period_electricity = []
    total_period = 0
    
    # 重新计算时段电量，确保总电量正确
    period_electricity = []
    total_period = 0
    for i, period in enumerate(TIME_PERIODS):
        if i < len(TIME_PERIODS) - 1:
            # 为每个时段分配电量，确保至少有1度电
            max_electricity = electricity - total_period - (len(TIME_PERIODS) - i - 1)
            if max_electricity < 1:
                p_electricity = 1
            else:
                # 根据时段类型分配不同比例的电量
                if period == "尖峰":
                    # 尖峰时段电量较少
                    p_electricity = random.randint(1, max_electricity // 3)
                elif period == "峰 ":
                    # 峰时段电量较多
                    p_electricity = random.randint(max_electricity // 4, max_electricity // 2)
                elif period == "平 ":
                    # 平时段电量最多
                    p_electricity = random.randint(max_electricity // 3, max_electricity)
                else:  # 谷
                    # 谷时段电量适中
                    p_electricity = random.randint(1, max_electricity // 2)
        else:
            # 最后一个时段，分配剩余所有电量
            p_electricity = electricity - total_period
            if p_electricity < 1:
                p_electricity = 1
                # 调整前一个时段的电量
                if period_electricity:
                    period_electricity[-1]["electricity"] -= 1
                    period_electricity[-1]["fee"] = round(period_electricity[-1]["electricity"] * period_electricity[-1]["price"], 2)
        
        total_period += p_electricity
        
        # 生成电价和费用
        if period == "尖峰":
            price = random.uniform(0.8, 1.2)
        elif period == "峰 ":
            price = random.uniform(0.6, 0.8)
        elif period == "平 ":
            price = random.uniform(0.4, 0.6)
        else:  # 谷
            price = random.uniform(0.2, 0.4)
        
        fee = p_electricity * price
        
        period_electricity.append({
            "period": period,
            "electricity": p_electricity,
            "price": round(price, 4),
            "fee": round(fee, 2)
        })
    
    # 确保总电量正确
    actual_total = sum(p["electricity"] for p in period_electricity)
    if actual_total != electricity:
        # 调整最后一个时段的电量
        period_electricity[-1]["electricity"] += (electricity - actual_total)
        period_electricity[-1]["fee"] = round(period_electricity[-1]["electricity"] * period_electricity[-1]["price"], 2)
    
    # 生成用户数据
    user_data = {
        "基本信息": {
            "开户用户名称": user_name,
            "开户用电类别编码": type_config["code"],
            "开户用电类别名称": electricity_type,
            "开户用电地址": address,
            "电压等级名称": voltage_level,
            "计量方式名称": metering_method,
            "开户用户类别名称": user_category,
            "邮政编码": 511434,
            "客户身份": "业主",
            "供电单位名称": "新化供电所",
            "城乡标志": "城市",
            "立户日期": "2014-03-12",
            "送电日期": "2019-03-22",
            "用户状态名称": "运行",
            "抄表周期名称": "每月一次抄表",
            "档案存放位置": "新化供电所",
            "所在地市名称": "新化供电所",
            "市场化用户标志名称": "否",
            "送电约定协议用户名称": "否",
            "客户分群名称": "大客户" if electricity_type == "大工业用电" else "一般客户",
            "客户细分名称": "大客户" if electricity_type == "大工业用电" else "一般客户",
            "负荷性质": 3,
            "行业分类编码": industry_code,
            "生产班次": 4,
            "合同容量": capacity,
            "运行容量": capacity,
            "电源类型": 10,
            "自备电源标志名称": "否",
            "用电检查周期": 24,
            "上次检查日期": "2023-12-14",
            "省名称": "广东电网有限责任公司",
            "市局名称": "广州供电局",
            "区局名称": "番禺供电局",
            "归属单位名称": "中国南方电网有限责任公司/广东电网有限责任公司/广州供电局/番禺供电局/新化供电所",
            "开户插入时间": "2026-02-02 03:44:36.290635",
            "市场化属性分类": "市场化交易用户" if electricity_type == "大工业用电" else "非市场化用户",
            "基本电费计算方式": "按实际最大需量" if electricity_type == "大工业用电" else "无",
            "目录电价": f"{electricity_type}(1-10kV)" if "10KV" in voltage_level else f"{electricity_type}(380V)",
            "用户编号": user_number,
            "电量分段": "无",
            "丰枯类型": "无",
            "季节类型": "无"
        },
        "电量电费数据": {
            "计费电量": electricity,
            "有功总电量": electricity,
            "无功总电量": random.randint(electricity // 10, electricity // 3),
            "有功变损电量": 0,
            "无功变损电量": 0,
            "免费电量": 0,
            "退补电量": random.randint(0, 500),
            "线损电量": 0,
            "总电费": round(total_fee, 2),
            "力调电费": round(random.uniform(-10000, 10000), 2),
            "基本电费": round(capacity * random.uniform(5, 15), 2) if electricity_type == "大工业用电" else 0,
            "退补电费": 0
        },
        "时段数据": period_electricity
    }
    
    return user_name, electricity_type, user_data

def generate_monthly_data(user_name, user_data, month):
    """生成月度数据"""
    # 生成月份的开始和结束日期
    year = int(month[:4])
    month_num = int(month[4:])
    start_date = f"{year}-{month_num:02d}-01 00:00:00.0"
    if month_num == 12:
        end_date = f"{year+1}-01-01 00:00:00.0"
    else:
        end_date = f"{year}-{month_num+1:02d}-01 00:00:00.0"
    
    # 更新用户数据中的日期信息
    user_data["基本信息"]["用电开始日期"] = start_date
    user_data["基本信息"]["用电结束日期"] = end_date
    
    # 随机调整电量和电费数据（模拟月度变化）
    electricity = user_data["电量电费数据"]["计费电量"]
    user_data["电量电费数据"]["计费电量"] = electricity + random.randint(-electricity//20, electricity//20)
    user_data["电量电费数据"]["有功总电量"] = user_data["电量电费数据"]["计费电量"]
    user_data["电量电费数据"]["总电费"] = round(user_data["电量电费数据"]["总电费"] * random.uniform(0.9, 1.1), 2)
    
    # 调整时段数据
    total_electricity = user_data["电量电费数据"]["计费电量"]
    total_period = 0
    for i, period_data in enumerate(user_data["时段数据"]):
        if i < len(user_data["时段数据"]) - 1:
            p_electricity = int(period_data["electricity"] * random.uniform(0.9, 1.1))
            if total_period + p_electricity > total_electricity:
                p_electricity = total_electricity - total_period
            total_period += p_electricity
        else:
            p_electricity = total_electricity - total_period
        
        user_data["时段数据"][i]["electricity"] = p_electricity
        user_data["时段数据"][i]["fee"] = round(p_electricity * period_data["price"], 2)
    
    return user_data

def save_user_data(user_name, month, user_data):
    """保存用户数据"""
    # 创建目录结构
    folder_path = os.path.join(OUTPUT_DIR, user_name, month)
    os.makedirs(folder_path, exist_ok=True)
    
    # 保存数据为JSON文件
    json_path = os.path.join(folder_path, "电费电量明细.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(user_data, f, ensure_ascii=False, indent=2)
    
    # 保存数据为Excel文件
    excel_path = os.path.join(folder_path, "电费电量明细.xlsx")
    
    # 准备Excel数据
    basic_info = user_data["基本信息"]
    electricity_info = user_data["电量电费数据"]
    period_data = user_data["时段数据"]
    
    # 创建数据字典
    data = {**basic_info, **electricity_info}
    
    # 添加时段数据
    for i, period in enumerate(period_data):
        data[f"{period['period']}电量"] = period['electricity']
        data[f"{period['period']}电价"] = period['price']
        data[f"{period['period']}电费"] = period['fee']
    
    # 创建DataFrame
    df = pd.DataFrame([data])
    
    # 保存为Excel
    df.to_excel(excel_path, index=False)

def main():
    """主函数"""
    print(f"开始生成{USER_COUNT}个用户的模拟数据...")
    print(f"输出目录: {OUTPUT_DIR}")
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 生成用户数据
    for user_id in range(1, USER_COUNT + 1):
        if user_id % 50 == 0:
            print(f"已生成{user_id}/{USER_COUNT}个用户")
        
        # 生成用户基本数据
        user_name, electricity_type, user_data = generate_user_data(user_id)
        
        # 生成每个月的数据
        for month in MONTHS:
            monthly_data = generate_monthly_data(user_name, user_data.copy(), month)
            save_user_data(user_name, month, monthly_data)
    
    print(f"数据生成完成！共生成{USER_COUNT}个用户，每个用户{len(MONTHS)}个月的数据。")
    print(f"数据存储在: {os.path.abspath(OUTPUT_DIR)}")

if __name__ == "__main__":
    main()
