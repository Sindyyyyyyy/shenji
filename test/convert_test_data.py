#!/usr/bin/env python3
"""
将test_0204文件夹下的模拟数据标准化为系统标准格式

仿照convert_new_excel.py的逻辑，将每个用户的电费电量明细数据转换为标准格式
输出到新数据格式模拟数据文件夹
"""

import pandas as pd
import os
import re
from datetime import datetime

# 转换函数
def convert_test_data_to_standard_format(input_base_dir='test_0204', output_base_dir='新数据格式模拟数据'):
    """
    将test_0204文件夹下的模拟数据转换为现有系统的目录结构和文件格式
    
    Args:
        input_base_dir: 输入基础目录，默认为test_0204
        output_base_dir: 输出基础目录，默认为新数据格式模拟数据
    """
    print(f"开始转换 {input_base_dir} 下的模拟数据...")
    
    # 确保输出目录存在
    os.makedirs(output_base_dir, exist_ok=True)
    
    # 遍历用户文件夹
    user_folders = [f for f in os.listdir(input_base_dir) if os.path.isdir(os.path.join(input_base_dir, f))]
    total_users = len(user_folders)
    print(f"共发现 {total_users} 个用户文件夹")
    
    processed_users = 0
    processed_month_groups = 0
    
    for user_folder in user_folders:
        user_path = os.path.join(input_base_dir, user_folder)
        
        # 遍历月份文件夹
        month_folders = [f for f in os.listdir(user_path) if os.path.isdir(os.path.join(user_path, f))]
        
        if not month_folders:
            continue
        
        processed_users += 1
        print(f"处理用户 {processed_users}/{total_users}: {user_folder}")
        
        for month_folder in month_folders:
            month_path = os.path.join(user_path, month_folder)
            
            # 查找Excel文件
            excel_file = os.path.join(month_path, "电费电量明细.xlsx")
            if not os.path.exists(excel_file):
                # 尝试查找JSON文件
                json_file = os.path.join(month_path, "电费电量明细.json")
                if not os.path.exists(json_file):
                    print(f"跳过 {user_folder}/{month_folder}: 未找到数据文件")
                    continue
                
                # 从JSON文件读取数据
                try:
                    import json
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # 从JSON数据创建DataFrame
                    df = create_dataframe_from_json(data, user_folder, month_folder)
                except Exception as e:
                    print(f"读取JSON文件失败 {json_file}: {e}")
                    continue
            else:
                # 从Excel文件读取数据
                try:
                    df = pd.read_excel(excel_file)
                except Exception as e:
                    print(f"读取Excel文件失败 {excel_file}: {e}")
                    continue
            
            processed_month_groups += 1
            print(f"  处理月份: {month_folder}")
            
            # 提取用户编号
            user_id = extract_user_id(user_folder)
            if not user_id:
                user_id = user_folder
            
            # 创建目录结构
            user_dir = os.path.join(output_base_dir, str(user_id))
            month_dir = os.path.join(user_dir, month_folder)
            os.makedirs(month_dir, exist_ok=True)
            
            # 生成电费明细CSV
            bill_csv_path = os.path.join(month_dir, f"{month_folder}.csv")
            generate_bill_csv(df, bill_csv_path, user_id, month_folder)
            
            # 生成用户档案CSV
            profile_csv_path = os.path.join(month_dir, "用户档案.csv")
            generate_profile_csv(df, profile_csv_path, user_id, month_folder, data if 'data' in locals() else None)
    
    print(f"转换完成! 共处理 {processed_users} 个用户，{processed_month_groups} 个用户-月份组合")

def extract_user_id(user_folder):
    """从用户文件夹名提取用户编号"""
    match = re.search(r'用户(\d+)', user_folder)
    if match:
        user_num = int(match.group(1))
        return f"8001300528{user_num:06d}"
    return user_folder

def create_dataframe_from_json(data, user_folder, month_folder):
    """从JSON数据创建DataFrame"""
    # 提取基本信息
    basic_info = data.get("基本信息", {})
    electricity_info = data.get("电量电费数据", {})
    period_data = data.get("时段数据", [])
    
    # 创建DataFrame
    rows = []
    for period in period_data:
        row = {
            '用户编号': basic_info.get('用户编号', extract_user_id(user_folder)),
            '电费年月': month_folder,
            '计量点编号': basic_info.get('计量点编号', '1111111115568983'),
            '电量分段': basic_info.get('电量分段', '无'),
            '丰枯类型': basic_info.get('丰枯类型', '无'),
            '季节类型': basic_info.get('季节类型', '无'),
            '时段类型': period.get('period', ''),
            '电量': period.get('electricity', 0),
            '代购交易电费电价': period.get('price', 0),
            '输配电费电价': 0.2678,  # 默认值
            '电度电费': 0,
            '重大水利基金': 0,
            '大中型水库移民后期扶持资金': 0,
            '地方水库移民后期扶持资金': 0,
            '可再生能源电价附加': 0,
            '代购交易电费': period.get('fee', 0),
            '输配电费': 0,
            '上网环节线损电费': 0,
            '系统运行费': 0,
            '上网环节线损电费电价': 0,
            '系统运行费电价': 0,
            '电价代码': basic_info.get('电价代码', '01002011'),
            '电价版本': basic_info.get('电价版本', '第202501月版本'),
            '用电开始日期': basic_info.get('用电开始日期', f"{month_folder[:4]}-{month_folder[4:]}-01 00:00:00.0"),
            '用电结束日期': basic_info.get('用电结束日期', f"{month_folder[:4]}-{int(month_folder[4:])+1:02d}-01 00:00:00.0"),
            '阶梯标准值': 0,
            '计费电量': electricity_info.get('计费电量', 0),
            '有功总电量': electricity_info.get('有功总电量', 0),
            '无功总电量': electricity_info.get('无功总电量', 0),
            '有功变损电量': electricity_info.get('有功变损电量', 0),
            '无功变损电量': electricity_info.get('无功变损电量', 0),
            '免费电量': electricity_info.get('免费电量', 0),
            '退补电量': electricity_info.get('退补电量', 0),
            '线损电量': electricity_info.get('线损电量', 0),
            '总电费': electricity_info.get('总电费', 0),
            '力调电费': electricity_info.get('力调电费', 0),
            '基本电费': electricity_info.get('基本电费', 0),
            '退补电费': electricity_info.get('退补电费', 0),
            '基本电费计算方式': basic_info.get('基本电费计算方式', '无'),
            '代购电价名称': basic_info.get('代购电价名称', '.....'),
            '目录电价': basic_info.get('目录电价', ''),
            '电压等级名称': basic_info.get('电压等级名称', '交流10KV'),
            '开户用电类别名称': basic_info.get('开户用电类别名称', '大工业用电'),
            '开户用户类别名称': basic_info.get('开户用户类别名称', '专线专变客户')
        }
        rows.append(row)
    
    return pd.DataFrame(rows)

def generate_bill_csv(df, output_path, user_id, year_month):
    """生成电费明细CSV"""
    # 映射列名
    bill_columns_mapping = {
        '用户编号': '用户',
        '电费年月': '电费年月',
        '计量点编号': '计量点序号',
        '电量分段': '电量分段',
        '丰枯类型': '丰枯类型',
        '季节类型': '季节类型',
        '时段类型': '时段类型',
        '电量': '电量',
        '代购交易电费电价': '代购（交易）电费电价',
        '输配电费电价': '输配电费电价',
        '电度电费': '电度电费',
        '重大水利基金': '重大水利基金',
        '大中型水库移民后期扶持资金': '大中型水库移民后期扶持资金',
        '地方水库移民后期扶持资金': '地方水库移民后期扶持资金',
        '可再生能源电价附加': '可再生能源电价附加',
        '代购交易电费': '代购（交易）电费',
        '输配电费': '输配电费',
        '上网环节线损电费': '上网环节线损电费',
        '系统运行费': '系统运行费',
        '上网环节线损电费电价': '上网环节线损电费电价',
        '系统运行费电价': '系统运行费电价',
        '电价代码': '电价代码',
        '电价版本': '电价版本',
        '用电开始日期': '用电开始日期',
        '用电结束日期': '用电结束日期',
        '阶梯标准值': '阶梯标准值'
    }
    
    # 选择需要的列并重命名
    bill_df = df[[col for col in bill_columns_mapping.keys() if col in df.columns]].copy()
    bill_df.rename(columns=bill_columns_mapping, inplace=True)
    
    # 填充缺失列
    required_bill_columns = ['用户', '电费年月', '计量点序号', '电量分段', '丰枯类型', '季节类型', 
                            '时段类型', '电量', '代购（交易）电费电价', '输配电费电价', '电度电费', 
                            '重大水利基金', '大中型水库移民后期扶持资金', '地方水库移民后期扶持资金', 
                            '可再生能源电价附加', '代购（交易）电费', '输配电费', '上网环节线损电费', 
                            '系统运行费', '上网环节线损电费电价', '系统运行费电价', '电价代码', 
                            '电价版本', '用电开始日期', '用电结束日期', '阶梯标准值']
    
    for col in required_bill_columns:
        if col not in bill_df.columns:
            bill_df[col] = ''
    
    # 保存电费明细CSV
    bill_df.to_csv(output_path, index=False, encoding='utf-8-sig')

def generate_profile_csv(df, output_path, user_id, year_month, json_data=None):
    """生成用户档案CSV"""
    # 映射用户档案列名
    profile_columns_mapping = {
        '用户编号': '用户',
        '电费年月': '电费年月',
        '计量点编号': '计量点序号',
        '计费电量': '计费电量',
        '有功总电量': '有功总电量',
        '无功总电量': '无功总电量',
        '有功变损电量': '有功变损电量',
        '无功变损电量': '无功变损电量',
        '免费电量': '免费电量',
        '退补电量': '退补电量',
        '线损电量': '线损电量',
        '总电费': '总电费',
        '力调电费': '力调电费',
        '基本电费': '基本电费',
        '退补电费': '退补电费',
        '基本电费计算方式': '基本电费计算方式',
        '代购电价名称': '代购电价名称',
        '目录电价': '目录电价',
        '电压等级名称': '电压等级',
        '开户用电类别名称': '用电类别',
        '开户用户类别名称': '用户类别'
    }
    
    # 选择需要的列并重命名
    profile_df = df[[col for col in profile_columns_mapping.keys() if col in df.columns]].copy()
    profile_df.rename(columns=profile_columns_mapping, inplace=True)
    
    # 填充缺失列
    required_profile_columns = ['用户', '电费年月', '计量点序号', '电费状态', '计量方式', '复核状态', 
                               '用户类别', '用电类别', '阶梯类型', '抄表次数', '电压等级', '线路名称', 
                               '市场化属性分类', '1.5倍电价标志', '表止码', '计费电量', '免费电量', 
                               '有功总电量', '无功总电量', '有功变损电量', '无功变损电量', '退补电量', 
                               '线损电量', '总电费', '附加费合计', '力调电费', '基本电费', '退补电费', 
                               '需求响应总电费', '电度电费', '电能电费', '代购电费', '输配电费', 
                               '输配电费损益', '输配尖峰加价', '上网环节线损电费', '系统运行费', 
                               '输配电价类别', '需量是否9折', '环境溢价电费', '年累计电量', 
                               '基本电费计算方式', '输配电价', '目录电价', '代购电价名称', '尖电量', 
                               '峰电量', '平电量', '谷电量']
    
    for col in required_profile_columns:
        if col not in profile_df.columns:
            profile_df[col] = ''
    
    # 计算峰谷平电量
    if '时段类型' in df.columns and '电量' in df.columns:
        for 时段, 电量 in zip(df['时段类型'], df['电量']):
            if 时段 == '尖峰':
                profile_df['尖电量'] = 电量
            elif 时段 == '峰 ':
                profile_df['峰电量'] = 电量
            elif 时段 == '平 ':
                profile_df['平电量'] = 电量
            elif 时段 == '谷 ':
                profile_df['谷电量'] = 电量
    
    # 只保留一行用户档案
    profile_df = profile_df.head(1)
    
    # 如果有JSON数据，补充更多信息
    if json_data:
        basic_info = json_data.get('基本信息', {})
        electricity_info = json_data.get('电量电费数据', {})
        
        if '市场化属性分类' in profile_df.columns:
            profile_df['市场化属性分类'] = basic_info.get('市场化属性分类', '市场化交易用户')
        if '电压等级' in profile_df.columns and '电压等级名称' in basic_info:
            profile_df['电压等级'] = basic_info.get('电压等级名称', '')
        if '用电类别' in profile_df.columns and '开户用电类别名称' in basic_info:
            profile_df['用电类别'] = basic_info.get('开户用电类别名称', '')
        if '用户类别' in profile_df.columns and '开户用户类别名称' in basic_info:
            profile_df['用户类别'] = basic_info.get('开户用户类别名称', '')
    
    # 保存用户档案CSV
    profile_df.to_csv(output_path, index=False, encoding='utf-8-sig')

# 测试转换函数
if __name__ == "__main__":
    convert_test_data_to_standard_format()
