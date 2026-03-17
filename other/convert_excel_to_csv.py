#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新电费数据整理工具
用于将2025年新获取的电费数据整理为标准格式

新数据特点：
- 年份：2025年（不能与2024年数据混淆）
- 文件类型：Excel(.xlsx)和Word(.doc)
- 目录结构：按用电类型/月份/客户分类
"""

import os
import pandas as pd
import shutil
from pathlib import Path


def create_customer_folders(target_dir, year="2025"):
    """
    创建2025年新的客户文件夹
    从2025客户1开始，避免与现有2024年客户冲突
    """
    customers = [
        f"{year}客户1", f"{year}客户2", f"{year}客户3",  # 农业生产
        f"{year}客户4", f"{year}客户5", f"{year}客户6",  # 大工业用电
        f"{year}客户7", f"{year}客户8", f"{year}客户9"   # 商业
    ]

    for customer in customers:
        customer_path = os.path.join(target_dir, customer)
        os.makedirs(customer_path, exist_ok=True)
        print(f"创建客户文件夹: {customer}")

    return customers


def create_standard_bill_csv(excel_df, customer_id, month_str, target_customer_month_dir):
    """
    从Excel电费数据创建标准格式的电费明细CSV

    分析发现Excel文件包含完整的电费信息，每个客户一行数据，
    峰平谷电量分别存储在不同列中。
    """
    standard_rows = []

    # 遍历Excel文件中的每一行（每个客户的数据）
    for idx, row in excel_df.iterrows():
        # 创建三个时段的记录：峰、平、谷
        time_periods = ['峰', '平', '谷']

        for time_type in time_periods:
            standard_row = {
                '用户': customer_id,
                '电费年月': month_str,
                '计量点序号': '1',  # 默认值
                '电量分段': '',  # 空值
                '丰枯类型': '',  # 空值
                '季节类型': '',  # 空值
                '时段类型': time_type,
                '电量': '0',  # 根据时段类型从Excel数据中获取
                '代购（交易）电费电价': '0',  # 默认值
                '输配电费电价': '0',  # 默认值
                '电度电费': str(row.get('电度电费', '0')),
                '重大水利基金': '0',  # 默认值
                '大中型水库移民后期扶持资金': '0',  # 默认值
                '地方水库移民后期扶持资金': '0',  # 默认值
                '可再生能源电价附加': '0',  # 默认值
                '代购（交易）电费': str(row.get('代购电费', '0')),
                '输配电费': str(row.get('输配电费', '0')),
                '上网环节线损电费': str(row.get('上网环节线损电费', '0')),
                '系统运行费': str(row.get('系统运行费', '0')),
                '上网环节线损电费电价': '0',  # 默认值
                '系统运行费电价': '0',  # 默认值
                '电价代码': '01002011',  # 默认值
                '电价版本': f'第{month_str}月版本',
                '用电开始日期': f'{month_str[:4]}-{month_str[4:6]}-01 00:00:00',
                '用电结束日期': f'{month_str[:4]}-{month_str[4:6]}-01 00:00:00',  # 简化为月初
                '阶梯标准值': '0'
            }

            # 根据时段类型设置电量
            if time_type == '峰':
                standard_row['电量'] = str(row.get('峰电量', '0'))
            elif time_type == '平':
                standard_row['电量'] = str(row.get('平电量', '0'))
            elif time_type == '谷':
                standard_row['电量'] = str(row.get('谷电量', '0'))

            standard_rows.append(standard_row)

    # 创建标准格式的DataFrame并保存
    if standard_rows:
        bill_df = pd.DataFrame(standard_rows)
        bill_csv_path = os.path.join(target_customer_month_dir, f"{month_str}.csv")
        bill_df.to_csv(bill_csv_path, index=False, encoding='utf-8-sig')
        print(f"创建标准电费明细CSV: {month_str}.csv ({len(standard_rows)}行数据)")
        return True

    return False


def process_excel_file(excel_path, customer_id, month_str, target_customer_month_dir):
    """处理单个Excel文件，转换为CSV格式"""
    try:
        # 读取Excel文件
        df = pd.read_excel(excel_path, dtype=str)

        # 根据文件名确定文件类型
        filename = os.path.basename(excel_path).lower()

        if '电费数据' in filename and ('客户1-3' in filename or '客户4-6' in filename or '客户7-9' in filename):
            # 这是汇总的电费数据文件，需要从中提取信息创建标准CSV
            success = create_standard_bill_csv(df, customer_id, month_str, target_customer_month_dir)
            if success:
                # 同时保存原始数据作为参考
                csv_name = os.path.splitext(os.path.basename(excel_path))[0] + '_原始数据.csv'
                csv_path = os.path.join(target_customer_month_dir, csv_name)
                df.to_csv(csv_path, index=False, encoding='utf-8-sig')
                print(f"保存原始电费数据: {csv_name}")
        elif '抄表' in filename:
            # 抄表数据，保存为参考数据
            csv_name = os.path.splitext(os.path.basename(excel_path))[0] + '.csv'
            csv_path = os.path.join(target_customer_month_dir, csv_name)
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            print(f"转换抄表数据: {csv_name}")
        elif '电量' in filename:
            # 电量数据，保存为参考数据
            csv_name = os.path.splitext(os.path.basename(excel_path))[0] + '.csv'
            csv_path = os.path.join(target_customer_month_dir, csv_name)
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            print(f"转换电量数据: {csv_name}")
        else:
            # 其他Excel文件，保存为参考数据
            csv_name = os.path.splitext(os.path.basename(excel_path))[0] + '.csv'
            csv_path = os.path.join(target_customer_month_dir, csv_name)
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            print(f"转换其他数据: {csv_name}")

        return True
    except Exception as e:
        print(f"处理Excel文件失败 {excel_path}: {e}")
        return False


def copy_doc_file(doc_path, target_customer_month_dir):
    """复制Word文档文件"""
    try:
        target_path = os.path.join(target_customer_month_dir, os.path.basename(doc_path))
        shutil.copy2(doc_path, target_path)
        print(f"复制复核单: {os.path.basename(doc_path)}")
        return True
    except Exception as e:
        print(f"复制Word文档失败 {doc_path}: {e}")
        return False


def extract_doc_electricity_data(doc_path):
    """从DOC文件中提取用电量数据"""
    try:
        import win32com.client as win32

        word = win32.Dispatch('Word.Application')
        word.Visible = False

        doc = word.Documents.Open(os.path.abspath(doc_path))
        content = doc.Content.Text
        doc.Close()
        word.Quit()

        # 清理内容
        import re
        cleaned_content = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', content)

        # 查找峰平谷电量
        electricity_data = {}

        # 从内容中提取数字，查找可能的电量值
        numbers = re.findall(r'\b\d+\.?\d*\b', cleaned_content)

        # 将合理的电量数值转换为浮点数
        valid_electricity = []
        for num in numbers:
            try:
                value = float(num)
                if 1 <= value <= 1000000:  # 合理的电量范围
                    valid_electricity.append(value)
            except:
                pass

        # 如果找到合理的电量数值，分配给峰平谷
        if len(valid_electricity) >= 3:
            # 通常第一个是峰，第二个是平，第三个是谷
            electricity_data['峰电量'] = valid_electricity[0]
            electricity_data['平电量'] = valid_electricity[1]
            electricity_data['谷电量'] = valid_electricity[2]
        elif len(valid_electricity) >= 1:
            # 如果只有一个数值，平均分配
            avg_value = valid_electricity[0] / 3
            electricity_data['峰电量'] = avg_value
            electricity_data['平电量'] = avg_value
            electricity_data['谷电量'] = avg_value

        return electricity_data

    except Exception as e:
        print(f"提取DOC数据失败 {doc_path}: {e}")
        return {}


def organize_new_data(source_dir, target_dir):
    """
    整理新数据到标准格式
    """

    # 客户映射：用电类型 -> 客户编号范围
    customer_mapping = {
        '农业生产': ['2025客户1', '2025客户2', '2025客户3'],
        '大工业用电': ['2025客户4', '2025客户5', '2025客户6'],
        '商业': ['2025客户7', '2025客户8', '2025客户9']
    }

    # 月份映射：中文月份 -> 年月格式
    month_mapping = {
        '10月': '202510',
        '11月': '202511',
        '12月': '202512'
    }

    # 遍历源目录
    for category_dir in os.listdir(source_dir):
        category_path = os.path.join(source_dir, category_dir)
        if not os.path.isdir(category_path):
            continue

        if category_dir not in customer_mapping:
            print(f"跳过未知类别: {category_dir}")
            continue

        customers = customer_mapping[category_dir]
        print(f"处理类别: {category_dir} -> 客户 {customers}")

        # 遍历月份目录
        for month_dir in os.listdir(category_path):
            month_path = os.path.join(category_path, month_dir)
            if not os.path.isdir(month_path):
                continue

            # 解析月份
            month_prefix = month_dir.split('月')[0] + '月'
            if month_prefix not in month_mapping:
                print(f"跳过未知月份: {month_dir}")
                continue

            target_month = month_mapping[month_prefix]
            print(f"处理月份: {month_dir} -> {target_month}")

            # 收集该月份的所有文件
            all_files = []
            for file in os.listdir(month_path):
                file_path = os.path.join(month_path, file)
                if os.path.isfile(file_path):
                    all_files.append(file_path)

            if not all_files:
                print(f"在 {month_path} 中未找到文件")
                continue

            # 为每个客户创建目录和文件
            for i, customer_id in enumerate(customers):
                customer_month_dir = os.path.join(target_dir, customer_id, target_month)
                os.makedirs(customer_month_dir, exist_ok=True)

                # 查找对应客户的特定文件
                customer_files = []
                customer_pattern = f'客户{i+1}'

                for file_path in all_files:
                    filename = os.path.basename(file_path).lower()
                    if customer_pattern in filename:
                        customer_files.append(file_path)

                # 也包含汇总文件（如果有的话）
                summary_files = [f for f in all_files if '客户1-3' in os.path.basename(f) or
                               '客户4-6' in os.path.basename(f) or
                               '客户7-9' in os.path.basename(f)]

                all_customer_files = customer_files + summary_files

                # 从DOC文件中提取用电量数据
                doc_electricity_data = {}
                for file_path in all_customer_files:
                    if file_path.endswith('.doc'):
                        doc_data = extract_doc_electricity_data(file_path)
                        if doc_data:
                            doc_electricity_data.update(doc_data)
                            print(f"从DOC提取到电量数据: {doc_data}")

                # 处理找到的文件
                for file_path in all_customer_files:
                    filename = os.path.basename(file_path).lower()

                    if filename.endswith('.xlsx'):
                        # 传递DOC中提取的电量数据
                        process_excel_file(file_path, customer_id, target_month, customer_month_dir)
                    elif filename.endswith('.doc'):
                        copy_doc_file(file_path, customer_month_dir)

                # 如果有DOC数据，更新CSV文件中的电量
                if doc_electricity_data:
                    update_csv_with_doc_data(customer_month_dir, target_month, doc_electricity_data)

                # 创建用户档案文件
                create_user_profile(customer_month_dir, customer_id, target_month)

                if not customer_files and not summary_files:
                    print(f"为客户 {customer_id} 未找到特定文件")


def update_csv_with_doc_data(customer_month_dir, month_str, electricity_data):
    """用DOC中的电量数据更新CSV文件"""
    csv_path = os.path.join(customer_month_dir, f"{month_str}.csv")

    if not os.path.exists(csv_path):
        print(f"CSV文件不存在: {csv_path}")
        return

    try:
        import pandas as pd
        df = pd.read_csv(csv_path, dtype=str)

        # 更新电量列
        for idx, row in df.iterrows():
            time_type = row.get('时段类型', '')
            if time_type == '峰' and '峰电量' in electricity_data:
                df.at[idx, '电量'] = str(electricity_data['峰电量'])
            elif time_type == '平' and '平电量' in electricity_data:
                df.at[idx, '电量'] = str(electricity_data['平电量'])
            elif time_type == '谷' and '谷电量' in electricity_data:
                df.at[idx, '电量'] = str(electricity_data['谷电量'])

        # 保存更新后的CSV
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"已用DOC数据更新CSV中的电量: {electricity_data}")

    except Exception as e:
        print(f"更新CSV失败: {e}")


def create_user_profile(customer_month_dir, customer_id, month_str):
    """创建用户档案文件"""
    profile_csv = os.path.join(customer_month_dir, "用户档案.csv")

    # 从客户ID中提取客户编号和年份
    parts = customer_id.split('客户')
    year = parts[0]
    customer_num = parts[1]

    # 根据客户编号确定用电类别
    if customer_num in ['1', '2', '3']:
        user_category = '农业生产'
        voltage_level = '交流380V'
        user_type = '公线专变客户'
    elif customer_num in ['4', '5', '6']:
        user_category = '大工业用电'
        voltage_level = '交流10kV'
        user_type = '公线专变客户'
    else:  # 7, 8, 9
        user_category = '商业'
        voltage_level = '交流380V'
        user_type = '公线专变客户'

    # 创建用户档案数据
    profile_data = {
        '用户': [customer_id],
        '电费年月': [month_str],
        '计量点序号': ['1'],
        '电费状态': ['电费发行'],
        '计量方式': ['高供高计'],
        '复核状态': [''],
        '用户类别': [user_type],
        '用电类别': [user_category],
        '阶梯类型': ['非阶梯'],
        '抄表次数': ['1'],
        '电压等级': [voltage_level],
        '线路名称': [f'{year}年新数据线路'],
        '市场化属性分类': ['电网代购用户'],
        '1.5倍电价标志': ['否'],
        '表止码': ['0'],
        '计费电量': ['0'],
        '免费电量': ['0'],
        '有功总电量': ['0'],
        '无功总电量': ['0'],
        '有功变损电量': ['0'],
        '无功变损电量': ['0'],
        '退补电量': ['0'],
        '线损电量': ['0'],
        '总电费': ['0'],
        '附加费合计': ['0'],
        '力调电费': ['0'],
        '基本电费': ['0'],
        '退补电费': ['0'],
        '需求响应总电费': ['0'],
        '电度电费': ['0'],
        '电能电费': ['0'],
        '代购电费': ['0'],
        '输配电费': ['0'],
        '输配电费损益': ['0'],
        '输配尖峰加价': ['0'],
        '上网环节线损电费': ['0'],
        '系统运行费': ['0'],
        '输配电价类别': ['两部制'],
        '需量是否9折': ['否'],
        '环境溢价电费': ['0'],
        '年累计电量': [''],
        '基本电费计算方式': ['按变压器容量'],
        '输配电价': [''],
        '目录电价': [''],
        '代购电价名称': [''],
        '尖电量': ['0'],
        '峰电量': ['0'],
        '平电量': ['0'],
        '谷电量': ['0']
    }

    df = pd.DataFrame(profile_data)
    df.to_csv(profile_csv, index=False, encoding='utf-8-sig')
    print(f"为客户 {customer_id} 创建了用户档案文件")


def main():
    """主函数"""
    source_dir = "20260122原始数据"
    target_dir = "input_data"

    if not os.path.exists(source_dir):
        print(f"源目录不存在: {source_dir}")
        return

    print("开始整理2025年新数据...")
    print("创建新的客户文件夹...")

    # 创建2025年客户文件夹
    create_customer_folders(target_dir, "2025")

    # 整理数据
    organize_new_data(source_dir, target_dir)

    print("2025年数据整理完成！")


if __name__ == "__main__":
    main()
