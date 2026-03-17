import csv
import os
from datetime import datetime

# 输入文件路径
input_file = "input.csv"
# 输出根目录
output_root = "input"

# 字段映射：新格式字段名 -> 目标格式字段名
# 电费明细.csv字段映射
bill_fields_mapping = {
    '开户用户名称': '用户',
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

# 用户档案.csv字段映射
profile_fields_mapping = {
    '开户用户名称': '用户',
    '计量点编号': '计量点序号',
    '计量方式名称': '计量方式',
    '开户用户类别名称': '用户类别',
    '开户用电类别名称': '用电类别',
    '阶梯类型': '阶梯类型',
    '抄表周期名称': '抄表次数',
    '电压等级名称': '电压等级',
    '市场化属性分类': '市场化属性分类',
    '计费电量': '计费电量',
    '免费电量': '免费电量',
    '有功总电量': '有功总电量',
    '无功总电量': '无功总电量',
    '有功变损电量': '有功变损电量',
    '无功变损电量': '无功变损电量',
    '退补电量': '退补电量',
    '线损电量': '线损电量',
    '总电费': '总电费',
    '力调电费': '力调电费',
    '基本电费': '基本电费',
    '退补电费': '退补电费',
    '基本电费计算方式': '基本电费计算方式',
    '目录电价': '目录电价',
    '代购电价名称': '代购电价名称',
    '电度电费': '电度电费',
    '代购交易电费': '代购电费',
    '输配电费': '输配电费'
}

# 电费明细.csv目标字段顺序
bill_fields_order = [
    '用户', '电费年月', '计量点序号', '电量分段', '丰枯类型', '季节类型', '时段类型',
    '电量', '代购（交易）电费电价', '输配电费电价', '电度电费', '重大水利基金',
    '大中型水库移民后期扶持资金', '地方水库移民后期扶持资金', '可再生能源电价附加',
    '代购（交易）电费', '输配电费', '上网环节线损电费', '系统运行费',
    '上网环节线损电费电价', '系统运行费电价', '电价代码', '电价版本',
    '用电开始日期', '用电结束日期', '阶梯标准值'
]

# 用户档案.csv目标字段顺序
profile_fields_order = [
    '用户', '电费年月', '计量点序号', '电费状态', '计量方式', '复核状态', '用户类别',
    '用电类别', '阶梯类型', '抄表次数', '电压等级', '线路名称', '市场化属性分类',
    '1.5倍电价标志', '表止码', '计费电量', '免费电量', '有功总电量', '无功总电量',
    '有功变损电量', '无功变损电量', '退补电量', '线损电量', '总电费', '附加费合计',
    '力调电费', '基本电费', '退补电费', '需求响应总电费', '电度电费', '电能电费',
    '代购电费', '输配电费', '输配电费损益', '输配尖峰加价', '上网环节线损电费',
    '系统运行费', '输配电价类别', '需量是否9折', '环境溢价电费', '年累计电量',
    '基本电费计算方式', '输配电价', '目录电价', '代购电价名称', '尖电量', '峰电量',
    '平电量', '谷电量'
]

# 读取CSV文件
with open(input_file, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    headers = reader.fieldnames
    print("CSV文件表头:", headers[:10])  # 打印前10个字段名以调试
    rows = list(reader)

# 处理BOM字符，标准化字段名
def normalize_field_name(field_name):
    # 移除BOM字符和前后空格
    return field_name.replace('\ufeff', '').strip()

# 标准化所有行的字段名
normalized_rows = []
for row in rows:
    normalized_row = {}
    for key, value in row.items():
        normalized_key = normalize_field_name(key)
        normalized_row[normalized_key] = value
    normalized_rows.append(normalized_row)

# 按用户和月份分组，并计算尖峰平谷电量
user_monthly_data = {}
user_monthly_stats = {}

for row in normalized_rows:
    # 尝试获取用户名称，处理字段名可能的差异
    user_name = row.get('开户用户名称', row.get('用户', '未知用户'))
    # 解析用电开始日期
    start_date_str = row.get('用电开始日期', '')
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d %H:%M:%S.%f')
        year_month = start_date.strftime('%Y%m')
    except:
        # 如果日期格式不正确，尝试从电费年月字段读取
        year_month = row.get('电费年月', '202507')
        # 确保year_month是有效的格式（6位数字）
        if not (isinstance(year_month, str) and len(year_month) == 6 and year_month.isdigit()):
            year_month = '202507'
    
    # 构建用户-月份键
    key = (user_name, year_month)
    if key not in user_monthly_data:
        user_monthly_data[key] = []
        # 初始化统计数据
        user_monthly_stats[key] = {
            '尖电量': 0,
            '峰电量': 0,
            '平电量': 0,
            '谷电量': 0,
            '总电度电费': 0,
            '总代购交易电费': 0,
            '总输配电费': 0,
            '总上网环节线损电费': 0,
            '总系统运行费': 0
        }
    
    user_monthly_data[key].append(row)
    
    # 统计尖峰平谷电量
    时段类型 = row.get('时段类型', '')
    # 处理空字符串或非数字的情况
    电量_str = row.get('电量', '0')
    电度电费_str = row.get('电度电费', '0')
    代购交易电费_str = row.get('代购交易电费', '0')
    输配电费_str = row.get('输配电费', '0')
    
    try:
        电量 = float(电量_str) if 电量_str else 0.0
    except (ValueError, TypeError):
        电量 = 0.0
    try:
        电度电费 = float(电度电费_str) if 电度电费_str else 0.0
    except (ValueError, TypeError):
        电度电费 = 0.0
    try:
        代购交易电费 = float(代购交易电费_str) if 代购交易电费_str else 0.0
    except (ValueError, TypeError):
        代购交易电费 = 0.0
    try:
        输配电费 = float(输配电费_str) if 输配电费_str else 0.0
    except (ValueError, TypeError):
        输配电费 = 0.0
    
    if 时段类型 == '尖峰':
        user_monthly_stats[key]['尖电量'] += 电量
    elif 时段类型 == '峰':
        user_monthly_stats[key]['峰电量'] += 电量
    elif 时段类型 == '平':
        user_monthly_stats[key]['平电量'] += 电量
    elif 时段类型 == '谷':
        user_monthly_stats[key]['谷电量'] += 电量
    
    # 统计电费
    user_monthly_stats[key]['总电度电费'] += 电度电费
    user_monthly_stats[key]['总代购交易电费'] += 代购交易电费
    user_monthly_stats[key]['总输配电费'] += 输配电费
    
    # 统计上网环节线损电费和系统运行费
    上网环节线损电费_str = row.get('上网环节线损电费', '0')
    系统运行费_str = row.get('系统运行费', '0')
    # 处理空字符串或非数字的情况
    try:
        上网环节线损电费 = float(上网环节线损电费_str) if 上网环节线损电费_str else 0.0
    except (ValueError, TypeError):
        上网环节线损电费 = 0.0
    try:
        系统运行费 = float(系统运行费_str) if 系统运行费_str else 0.0
    except (ValueError, TypeError):
        系统运行费 = 0.0
    user_monthly_stats[key]['总上网环节线损电费'] += 上网环节线损电费
    user_monthly_stats[key]['总系统运行费'] += 系统运行费

# 处理每个用户-月份的数据
for (user_name, year_month), month_rows in user_monthly_data.items():
    # 构建用户文件夹路径
    user_folder = os.path.join(output_root, user_name)
    # 构建月份文件夹路径
    month_folder = os.path.join(user_folder, year_month)
    
    # 创建文件夹
    if not os.path.exists(month_folder):
        os.makedirs(month_folder)
    
    # 生成电费明细文件
    bill_file = os.path.join(month_folder, f'{year_month}.csv')
    with open(bill_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=bill_fields_order)
        writer.writeheader()
        
        for row in month_rows:
            # 构建目标格式的行
            bill_row = {}
            # 设置固定字段
            bill_row['电费年月'] = year_month
            bill_row['计量点序号'] = row.get('计量点编号', '1')
            
            # 映射字段
            for new_field, target_field in bill_fields_mapping.items():
                if new_field in row:
                    bill_row[target_field] = row[new_field]
                else:
                    bill_row[target_field] = ''
            
            # 填充缺失字段
            for field in bill_fields_order:
                if field not in bill_row:
                    bill_row[field] = ''
            
            writer.writerow(bill_row)
    
    # 生成用户档案文件
    profile_file = os.path.join(month_folder, '用户档案.csv')
    with open(profile_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=profile_fields_order)
        writer.writeheader()
        
        # 构建用户档案行（使用第一条记录作为基础）
        if month_rows:
            row = month_rows[0]
            profile_row = {}
            # 设置固定字段
            profile_row['用户'] = user_name
            profile_row['电费年月'] = year_month
            profile_row['计量点序号'] = row.get('计量点编号', '1')
            profile_row['电费状态'] = '电费发行'
            profile_row['复核状态'] = ''
            profile_row['线路名称'] = ''
            profile_row['1.5倍电价标志'] = '否'
            profile_row['表止码'] = ''
            profile_row['附加费合计'] = ''
            profile_row['需求响应总电费'] = ''
            profile_row['电能电费'] = ''
            profile_row['输配电费损益'] = ''
            profile_row['输配尖峰加价'] = ''
            profile_row['输配电价类别'] = '两部制'
            profile_row['需量是否9折'] = '否'
            profile_row['环境溢价电费'] = ''
            profile_row['年累计电量'] = ''
            profile_row['输配电价'] = ''
            
            # 映射字段
            for new_field, target_field in profile_fields_mapping.items():
                if new_field in row:
                    profile_row[target_field] = row[new_field]
                else:
                    profile_row[target_field] = ''
            
            # 填充统计数据
            key = (user_name, year_month)
            if key in user_monthly_stats:
                stats = user_monthly_stats[key]
                profile_row['尖电量'] = stats['尖电量']
                profile_row['峰电量'] = stats['峰电量']
                profile_row['平电量'] = stats['平电量']
                profile_row['谷电量'] = stats['谷电量']
                profile_row['电度电费'] = stats['总电度电费']
                profile_row['代购电费'] = stats['总代购交易电费']
                profile_row['输配电费'] = stats['总输配电费']
                profile_row['上网环节线损电费'] = stats['总上网环节线损电费']
                profile_row['系统运行费'] = stats['总系统运行费']
                # 计算电能电费（电度电费 + 代购交易电费 + 输配电费）
                profile_row['电能电费'] = stats['总电度电费'] + stats['总代购交易电费'] + stats['总输配电费']
            
            # 填充缺失字段
            for field in profile_fields_order:
                if field not in profile_row:
                    profile_row[field] = ''
            
            writer.writerow(profile_row)

print("转换完成！")
print(f"共处理 {len(user_monthly_data)} 个用户-月份组合的数据")
print(f"转换结果保存在 {output_root} 目录中")
