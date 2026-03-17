#!/usr/bin/env python3
"""
创建模拟数据脚本 - 为input_data目录补充测试数据
"""

import os
import pandas as pd
import random


def create_customer_profile(customer_id, month, user_category, voltage_level, industry_name, consumption_data):
    """创建用户档案"""
    profile = {
        '用户': customer_id,
        '电费年月': month,
        '计量点序号': 1,
        '电费状态': '电费发行',
        '计量方式': '高供高计',
        '复核状态': '',
        '用户类别': '公线专变客户',
        '用电类别': user_category,
        '阶梯类型': '非阶梯',
        '抄表次数': 1,
        '电压等级': voltage_level,
        '线路名称': '测试线路',
        '市场化属性分类': '电网代购用户',
        '1.5倍电价标志': '否',
        '表止码': random.randint(1000, 10000),
        '计费电量': consumption_data['total'],
        '免费电量': 0,
        '有功总电量': consumption_data['total'],
        '无功总电量': consumption_data['total'] * 0.2,
        '有功变损电量': 0.0,
        '无功变损电量': 0.0,
        '退补电量': 0,
        '线损电量': 0,
        '总电费': consumption_data['total_fee'],
        '附加费合计': consumption_data['total_fee'] * 0.03,
        '力调电费': consumption_data['total_fee'] * -0.01,
        '基本电费': consumption_data['basic_fee'],
        '退补电费': '',
        '需求响应总电费': 0,
        '电度电费': consumption_data['total_fee'] * 0.8,
        '电能电费': 0.0,
        '代购电费': consumption_data['total_fee'] * 0.6,
        '输配电费': consumption_data['total_fee'] * 0.2,
        '输配电费损益': 0.0,
        '输配尖峰加价': 0.0,
        '上网环节线损电费': consumption_data['total_fee'] * 0.02,
        '系统运行费': consumption_data['total_fee'] * 0.05,
        '输配电价类别': '两部制',
        '需量是否9折': '否',
        '环境溢价电费': 0,
        '年累计电量': consumption_data['total'],
        '基本电费计算方式': '按变压器容量',
        '输配电价': '',
        '目录电价': '',
        '代购电价名称': '',
        '尖电量': consumption_data['peak'],
        '峰电量': consumption_data['peak'],
        '平电量': consumption_data['flat'],
        '谷电量': consumption_data['valley']
    }
    return profile


def create_monthly_detail(customer_id, month, consumption_data):
    """创建月度电费明细"""
    details = []
    
    # 峰时段
    details.append({
        '用户': customer_id,
        '电费年月': month,
        '计量点序号': 1,
        '电量分段': '无',
        '丰枯类型': '无',
        '季节类型': '无',
        '时段类型': '峰',
        '电量': consumption_data['peak'],
        '代购（交易）电费电价': '',
        '输配电费电价': '',
        '电度电费': '',
        '重大水利基金': '',
        '大中型水库移民后期扶持资金': '',
        '地方水库移民后期扶持资金': '',
        '可再生能源电价附加': '',
        '代购（交易）电费': '',
        '输配电费': '',
        '上网环节线损电费': '',
        '系统运行费': '',
        '上网环节线损电费电价': '',
        '系统运行费电价': '',
        '电价代码': '01002011',
        '电价版本': f'第{month}月版本',
        '用电开始日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '用电结束日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '阶梯标准值': 0
    })
    
    # 平时段
    details.append({
        '用户': customer_id,
        '电费年月': month,
        '计量点序号': 1,
        '电量分段': '无',
        '丰枯类型': '无',
        '季节类型': '无',
        '时段类型': '平',
        '电量': consumption_data['flat'],
        '代购（交易）电费电价': '',
        '输配电费电价': '',
        '电度电费': '',
        '重大水利基金': '',
        '大中型水库移民后期扶持资金': '',
        '地方水库移民后期扶持资金': '',
        '可再生能源电价附加': '',
        '代购（交易）电费': '',
        '输配电费': '',
        '上网环节线损电费': '',
        '系统运行费': '',
        '上网环节线损电费电价': '',
        '系统运行费电价': '',
        '电价代码': '01002011',
        '电价版本': f'第{month}月版本',
        '用电开始日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '用电结束日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '阶梯标准值': 0
    })
    
    # 谷时段
    details.append({
        '用户': customer_id,
        '电费年月': month,
        '计量点序号': 1,
        '电量分段': '无',
        '丰枯类型': '无',
        '季节类型': '无',
        '时段类型': '谷',
        '电量': consumption_data['valley'],
        '代购（交易）电费电价': '',
        '输配电费电价': '',
        '电度电费': '',
        '重大水利基金': '',
        '大中型水库移民后期扶持资金': '',
        '地方水库移民后期扶持资金': '',
        '可再生能源电价附加': '',
        '代购（交易）电费': '',
        '输配电费': '',
        '上网环节线损电费': '',
        '系统运行费': '',
        '上网环节线损电费电价': '',
        '系统运行费电价': '',
        '电价代码': '01002011',
        '电价版本': f'第{month}月版本',
        '用电开始日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '用电结束日期': f'{month[:4]}-{month[4:]}-01 00:00:00',
        '阶梯标准值': 0
    })
    
    return details


def create_mock_customer(customer_id, user_category, voltage_level, industry_name, pattern='normal'):
    """创建模拟客户数据"""
    base_consumption = random.randint(50000, 80000)
    
    # 根据模式调整用电量
    if pattern == 'high_consumption':
        base_consumption = int(base_consumption * 1.5)
    elif pattern == 'low_consumption':
        base_consumption = int(base_consumption * 0.5)
    elif pattern == 'volatile':
        base_consumption = int(base_consumption * random.uniform(0.5, 1.5))
    
    months = ['202401', '202402', '202403', '202404', '202405', '202406']
    
    for i, month in enumerate(months):
        # 根据月份调整用电量（模拟季节性）
        month_factor = 1.0
        if pattern == 'volatile':
            month_factor = random.uniform(0.5, 1.5)
        elif pattern == 'seasonal':
            if i in [0, 1, 5]:  # 冬季和春季
                month_factor = 1.2
            else:  # 夏季和秋季
                month_factor = 0.8
        elif pattern == 'spike':
            if i == 3:  # 4月份突然增加
                month_factor = 2.0
            else:
                month_factor = 0.8
        elif pattern == 'drop':
            if i == 3:  # 4月份突然减少
                month_factor = 0.3
            else:
                month_factor = 1.0
        
        total = int(base_consumption * month_factor)
        peak = int(total * 0.45)
        flat = int(total * 0.35)
        valley = int(total * 0.20)
        
        basic_fee = int(total * 0.1)
        total_fee = int(total * 0.8 + basic_fee)
        
        consumption_data = {
            'total': total,
            'peak': peak,
            'flat': flat,
            'valley': valley,
            'basic_fee': basic_fee,
            'total_fee': total_fee
        }
        
        # 创建目录
        customer_dir = os.path.join('input_data', customer_id)
        month_dir = os.path.join(customer_dir, month)
        os.makedirs(month_dir, exist_ok=True)
        
        # 创建用户档案
        profile = create_customer_profile(customer_id, month, user_category, voltage_level, industry_name, consumption_data)
        profile_df = pd.DataFrame([profile])
        profile_df.to_csv(os.path.join(month_dir, '用户档案.csv'), index=False, encoding='utf-8')
        
        # 创建月度明细
        details = create_monthly_detail(customer_id, month, consumption_data)
        detail_df = pd.DataFrame(details)
        detail_df.to_csv(os.path.join(month_dir, f'{month}.csv'), index=False, encoding='utf-8')
        
        print(f"创建 {customer_id} {month} 数据完成")


def update_industry_mapping():
    """更新行业映射文件"""
    mapping_path = 'input_data/industry_mapping.json'
    
    # 读取现有映射
    if os.path.exists(mapping_path):
        import json
        with open(mapping_path, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
    else:
        mapping = {}
    
    # 添加新的模拟客户映射
    new_customers = [
        {
            'customer_id': 'MOCK客户1',
            'industry_code': 'ICC1711',
            'industry_name': '大工业',
            'production_shifts': 24,
            'user_category': '大工业用电',
            'voltage_level': '交流10kV',
            'market_type': '电网代购用户'
        },
        {
            'customer_id': 'MOCK客户2',
            'industry_code': 'ICC1712',
            'industry_name': '大工业',
            'production_shifts': 16,
            'user_category': '大工业用电',
            'voltage_level': '交流10kV',
            'market_type': '电网代购用户'
        },
        {
            'customer_id': 'MOCK客户3',
            'industry_code': 'IM8405',
            'industry_name': '商业',
            'production_shifts': 12,
            'user_category': '商业',
            'voltage_level': '交流380V',
            'market_type': '电网代购用户'
        },
        {
            'customer_id': 'MOCK客户4',
            'industry_code': 'IM8406',
            'industry_name': '商业',
            'production_shifts': 8,
            'user_category': '商业',
            'voltage_level': '交流380V',
            'market_type': '电网代购用户'
        },
        {
            'customer_id': 'MOCK客户5',
            'industry_code': 'IN0003',
            'industry_name': '非工业',
            'production_shifts': 8,
            'user_category': '非工业',
            'voltage_level': '交流380V',
            'market_type': '电网代购用户'
        }
    ]
    
    for customer in new_customers:
        mapping[customer['customer_id']] = {
            'industry_code': customer['industry_code'],
            'industry_name': customer['industry_name'],
            'production_shifts': customer['production_shifts'],
            'user_category': customer['user_category'],
            'voltage_level': customer['voltage_level'],
            'market_type': customer['market_type']
        }
    
    # 保存更新后的映射
    with open(mapping_path, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    
    print(f"行业映射文件已更新，现在包含 {len(mapping)} 个客户")


def main():
    """主函数"""
    print("开始创建模拟数据...")
    
    # 创建5个模拟客户，每个客户6个月的数据
    mock_customers = [
        ('MOCK客户1', '大工业用电', '交流10kV', '大工业', 'normal'),
        ('MOCK客户2', '大工业用电', '交流10kV', '大工业', 'high_consumption'),
        ('MOCK客户3', '商业', '交流380V', '商业', 'volatile'),
        ('MOCK客户4', '商业', '交流380V', '商业', 'spike'),
        ('MOCK客户5', '非工业', '交流380V', '非工业', 'drop')
    ]
    
    for customer_id, user_category, voltage_level, industry_name, pattern in mock_customers:
        print(f"\n创建 {customer_id} ({pattern} 模式)...")
        create_mock_customer(customer_id, user_category, voltage_level, industry_name, pattern)
    
    # 更新行业映射
    print("\n更新行业映射文件...")
    update_industry_mapping()
    
    print("\n模拟数据创建完成！")


if __name__ == "__main__":
    main()
