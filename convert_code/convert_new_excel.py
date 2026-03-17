import pandas as pd
import os
import re
from datetime import datetime

# 转换函数
def convert_new_excel_to_existing_format(excel_path, output_base_dir='input_data'):
    """
    将新格式的Excel文件转换为现有系统的目录结构和文件格式
    
    Args:
        excel_path: 新Excel文件路径
        output_base_dir: 输出基础目录，默认为input_data
    """
    print(f"开始转换文件: {excel_path}")
    
    # 读取Excel文件
    df = pd.read_excel(excel_path, sheet_name='0')
    
    # 确保输出目录存在
    os.makedirs(output_base_dir, exist_ok=True)
    
    # 提取月份信息（从用电开始日期）
    def extract_year_month(date_str):
        if pd.isna(date_str):
            return None
        try:
            # 处理不同格式的日期字符串
            if isinstance(date_str, str):
                # 匹配2025-06-01 00:00:00.0格式
                match = re.search(r'(\d{4})-(\d{2})', date_str)
                if match:
                    return f"{match.group(1)}{match.group(2)}"
            return None
        except Exception:
            return None
    
    # 提取月份
    df['电费年月'] = df['用电开始日期'].apply(extract_year_month)
    
    # 按用户编号和月份分组
    grouped = df.groupby(['用户编号', '电费年月'])
    
    total_groups = len(grouped)
    print(f"共发现 {total_groups} 个用户-月份组合")
    
    processed_count = 0
    
    for (user_id, year_month), group in grouped:
        if user_id is None or year_month is None:
            continue
        
        processed_count += 1
        print(f"处理 {processed_count}/{total_groups}: 用户={user_id}, 月份={year_month}")
        
        # 创建目录结构
        user_dir = os.path.join(output_base_dir, str(user_id))
        month_dir = os.path.join(user_dir, year_month)
        os.makedirs(month_dir, exist_ok=True)
        
        # 生成电费明细CSV
        bill_csv_path = os.path.join(month_dir, f"{year_month}.csv")
        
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
        bill_df = group[[col for col in bill_columns_mapping.keys() if col in group.columns]].copy()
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
        bill_df.to_csv(bill_csv_path, index=False, encoding='utf-8-sig')
        
        # 生成用户档案CSV
        profile_csv_path = os.path.join(month_dir, "用户档案.csv")
        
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
        profile_df = group[[col for col in profile_columns_mapping.keys() if col in group.columns]].copy()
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
        if '时段类型' in group.columns and '电量' in group.columns:
            for 时段, 电量 in zip(group['时段类型'], group['电量']):
                if 时段 == '峰':
                    profile_df['峰电量'] = 电量
                elif 时段 == '平':
                    profile_df['平电量'] = 电量
                elif 时段 == '谷':
                    profile_df['谷电量'] = 电量
        
        # 只保留一行用户档案
        profile_df = profile_df.head(1)
        
        # 保存用户档案CSV
        profile_df.to_csv(profile_csv_path, index=False, encoding='utf-8-sig')
    
    print(f"转换完成! 共处理 {processed_count} 个用户-月份组合")

# 测试转换函数
if __name__ == "__main__":
    excel_path = '电量电费明细清单-20260202-01脱敏.xlsx'
    convert_new_excel_to_existing_format(excel_path)
