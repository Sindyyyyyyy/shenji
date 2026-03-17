import os
import random
import csv
from datetime import datetime

# 输出根目录
output_root = "converted_data"

# 用电类别选项
ELECTRICITY_TYPES = ['大工业用电', '居民生活', '农业灌溉', '商业', '非工业']

# 月份选项
MONTHS = ['202501', '202502', '202503', '202504', '202505', '202506',
          '202507', '202508', '202509', '202510', '202511', '202512']

# 用户档案.csv字段顺序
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

# 电费明细.csv字段顺序
bill_fields_order = [
    '用户', '电费年月', '计量点序号', '电量分段', '丰枯类型', '季节类型', '时段类型',
    '电量', '代购（交易）电费电价', '输配电费电价', '电度电费', '重大水利基金',
    '大中型水库移民后期扶持资金', '地方水库移民后期扶持资金', '可再生能源电价附加',
    '代购（交易）电费', '输配电费', '上网环节线损电费', '系统运行费',
    '上网环节线损电费电价', '系统运行费电价', '电价代码', '电价版本',
    '用电开始日期', '用电结束日期', '阶梯标准值'
]

# 时段类型
TIME_PERIODS = ['尖峰', '峰', '平', '谷']

# 生成随机数值的函数
def random_float(min_val, max_val, decimal=2):
    return round(random.uniform(min_val, max_val), decimal)

def random_int(min_val, max_val):
    return random.randint(min_val, max_val)

# 生成新用户数据
def generate_new_users(start_id, count):
    for i in range(start_id, start_id + count):
        user_name = f"客户{i}"
        # 随机选择月份
        year_month = random.choice(MONTHS)
        # 随机选择用电类别
        electricity_type = random.choice(ELECTRICITY_TYPES)
        
        # 构建用户文件夹路径
        user_folder = os.path.join(output_root, user_name)
        # 构建月份文件夹路径
        month_folder = os.path.join(user_folder, year_month)
        
        # 创建文件夹
        if not os.path.exists(month_folder):
            os.makedirs(month_folder)
        
        # 生成计量点编号
        meter_id = str(random_int(1000000000000000, 9999999999999999))
        
        # 生成电量数据（尖峰平谷）
        peak_electricity = random_int(50000, 200000)
        normal_electricity = random_int(100000, 500000)
        flat_electricity = random_int(30000, 100000)
        valley_electricity = random_int(100000, 300000)
        
        total_electricity = peak_electricity + normal_electricity + flat_electricity + valley_electricity
        
        # 生成电费数据
        peak_price = random_float(0.8, 1.2, 6)
        normal_price = random_float(0.6, 0.9, 6)
        flat_price = random_float(0.3, 0.6, 6)
        valley_price = random_float(0.1, 0.3, 6)
        
        transmission_price = random_float(0.2, 0.4, 4)
        
        peak_fee = round(peak_electricity * peak_price, 2)
        normal_fee = round(normal_electricity * normal_price, 2)
        flat_fee = round(flat_electricity * flat_price, 2)
        valley_fee = round(valley_electricity * valley_price, 2)
        
        peak_transmission_fee = round(peak_electricity * transmission_price, 2)
        normal_transmission_fee = round(normal_electricity * transmission_price, 2)
        flat_transmission_fee = round(flat_electricity * transmission_price, 2)
        valley_transmission_fee = round(valley_electricity * transmission_price, 2)
        
        # 生成线损和系统运行费
        line_loss_fee = random_float(10000, 50000, 2)
        system_fee = random_float(20000, 60000, 2)
        
        # 计算总电费相关
        total_energy_fee = peak_fee + normal_fee + flat_fee + valley_fee
        total_transmission_fee = peak_transmission_fee + normal_transmission_fee + flat_transmission_fee + valley_transmission_fee
        total_electricity_fee = total_energy_fee + total_transmission_fee
        
        # 生成力调电费和基本电费
        power_factor_fee = random_float(-10000, 5000, 2)
        basic_fee = random_float(80000, 120000, 2)
        total_fee = round(total_electricity_fee + power_factor_fee + basic_fee, 2)
        
        # 生成用户档案文件
        profile_file = os.path.join(month_folder, '用户档案.csv')
        with open(profile_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=profile_fields_order)
            writer.writeheader()
            
            profile_row = {
                '用户': user_name,
                '电费年月': year_month,
                '计量点序号': meter_id,
                '电费状态': '电费发行',
                '计量方式': '高供高计',
                '复核状态': '',
                '用户类别': '专线专变客户',
                '用电类别': electricity_type,
                '阶梯类型': 'F',
                '抄表次数': '每月一次抄表',
                '电压等级': '交流10KV',
                '线路名称': '',
                '市场化属性分类': '市场化交易用户',
                '1.5倍电价标志': '否',
                '表止码': '',
                '计费电量': total_electricity,
                '免费电量': 0,
                '有功总电量': total_electricity,
                '无功总电量': random_int(10000, 50000),
                '有功变损电量': 0,
                '无功变损电量': 0,
                '退补电量': 0,
                '线损电量': random_int(100, 500),
                '总电费': total_fee,
                '附加费合计': '',
                '力调电费': power_factor_fee,
                '基本电费': basic_fee,
                '退补电费': '',
                '需求响应总电费': '',
                '电度电费': 0.0,
                '电能电费': total_electricity_fee,
                '代购电费': total_energy_fee,
                '输配电费': total_transmission_fee,
                '输配电费损益': '',
                '输配尖峰加价': '',
                '上网环节线损电费': line_loss_fee,
                '系统运行费': system_fee,
                '输配电价类别': '两部制',
                '需量是否9折': '否',
                '环境溢价电费': '',
                '年累计电量': '',
                '基本电费计算方式': '按实际最大需量',
                '输配电价': '',
                '目录电价': f'{electricity_type}({"1-10kV" if electricity_type == "大工业用电" else "不满1kV"})',
                '代购电价名称': '.....',
                '尖电量': peak_electricity,
                '峰电量': normal_electricity,
                '平电量': flat_electricity,
                '谷电量': valley_electricity
            }
            
            writer.writerow(profile_row)
        
        # 生成电费明细文件
        bill_file = os.path.join(month_folder, f'{year_month}.csv')
        with open(bill_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=bill_fields_order)
            writer.writeheader()
            
            # 生成尖峰时段数据
            bill_row = {
                '用户': user_name,
                '电费年月': year_month,
                '计量点序号': meter_id,
                '电量分段': '无',
                '丰枯类型': '无',
                '季节类型': '无',
                '时段类型': '尖峰',
                '电量': peak_electricity,
                '代购（交易）电费电价': peak_price,
                '输配电费电价': transmission_price,
                '电度电费': 0,
                '重大水利基金': '',
                '大中型水库移民后期扶持资金': '',
                '地方水库移民后期扶持资金': '',
                '可再生能源电价附加': '',
                '代购（交易）电费': peak_fee,
                '输配电费': peak_transmission_fee,
                '上网环节线损电费': round(line_loss_fee * 0.3, 2),
                '系统运行费': round(system_fee * 0.3, 2),
                '上网环节线损电费电价': '0.0306',
                '系统运行费电价': '0.0486',
                '电价代码': '01002011',
                '电价版本': '第202501月版本',
                '用电开始日期': f'{year_month[:4]}-{year_month[4:]}-01 00:00:00.000',
                '用电结束日期': f'{year_month[:4]}-{str(int(year_month[4:])+1).zfill(2)}-01 00:00:00.000',
                '阶梯标准值': '0'
            }
            writer.writerow(bill_row)
            
            # 生成峰时段数据
            bill_row = {
                '用户': user_name,
                '电费年月': year_month,
                '计量点序号': meter_id,
                '电量分段': '无',
                '丰枯类型': '无',
                '季节类型': '无',
                '时段类型': '峰',
                '电量': normal_electricity,
                '代购（交易）电费电价': normal_price,
                '输配电费电价': transmission_price,
                '电度电费': 0,
                '重大水利基金': '',
                '大中型水库移民后期扶持资金': '',
                '地方水库移民后期扶持资金': '',
                '可再生能源电价附加': '',
                '代购（交易）电费': normal_fee,
                '输配电费': normal_transmission_fee,
                '上网环节线损电费': round(line_loss_fee * 0.4, 2),
                '系统运行费': round(system_fee * 0.4, 2),
                '上网环节线损电费电价': '0.0245',
                '系统运行费电价': '0.0389',
                '电价代码': '01002011',
                '电价版本': '第202501月版本',
                '用电开始日期': f'{year_month[:4]}-{year_month[4:]}-01 00:00:00.000',
                '用电结束日期': f'{year_month[:4]}-{str(int(year_month[4:])+1).zfill(2)}-01 00:00:00.000',
                '阶梯标准值': '0'
            }
            writer.writerow(bill_row)
            
            # 生成平时段数据
            bill_row = {
                '用户': user_name,
                '电费年月': year_month,
                '计量点序号': meter_id,
                '电量分段': '无',
                '丰枯类型': '无',
                '季节类型': '无',
                '时段类型': '平',
                '电量': flat_electricity,
                '代购（交易）电费电价': flat_price,
                '输配电费电价': transmission_price,
                '电度电费': 0,
                '重大水利基金': '',
                '大中型水库移民后期扶持资金': '',
                '地方水库移民后期扶持资金': '',
                '可再生能源电价附加': '',
                '代购（交易）电费': flat_fee,
                '输配电费': flat_transmission_fee,
                '上网环节线损电费': round(line_loss_fee * 0.2, 2),
                '系统运行费': round(system_fee * 0.2, 2),
                '上网环节线损电费电价': '0.0144',
                '系统运行费电价': '0.0229',
                '电价代码': '01002011',
                '电价版本': '第202501月版本',
                '用电开始日期': f'{year_month[:4]}-{year_month[4:]}-01 00:00:00.000',
                '用电结束日期': f'{year_month[:4]}-{str(int(year_month[4:])+1).zfill(2)}-01 00:00:00.000',
                '阶梯标准值': '0'
            }
            writer.writerow(bill_row)
            
            # 生成谷时段数据
            bill_row = {
                '用户': user_name,
                '电费年月': year_month,
                '计量点序号': meter_id,
                '电量分段': '无',
                '丰枯类型': '无',
                '季节类型': '无',
                '时段类型': '谷',
                '电量': valley_electricity,
                '代购（交易）电费电价': valley_price,
                '输配电费电价': transmission_price,
                '电度电费': 0,
                '重大水利基金': '',
                '大中型水库移民后期扶持资金': '',
                '地方水库移民后期扶持资金': '',
                '可再生能源电价附加': '',
                '代购（交易）电费': valley_fee,
                '输配电费': valley_transmission_fee,
                '上网环节线损电费': round(line_loss_fee * 0.1, 2),
                '系统运行费': round(system_fee * 0.1, 2),
                '上网环节线损电费电价': '0.0055',
                '系统运行费电价': '0.0087',
                '电价代码': '01002011',
                '电价版本': '第202501月版本',
                '用电开始日期': f'{year_month[:4]}-{year_month[4:]}-01 00:00:00.000',
                '用电结束日期': f'{year_month[:4]}-{str(int(year_month[4:])+1).zfill(2)}-01 00:00:00.000',
                '阶梯标准值': '0'
            }
            writer.writerow(bill_row)
        
        # 打印进度
        if i % 100 == 0:
            print(f"已生成 {i - start_id + 1} 个新用户数据")

if __name__ == "__main__":
    # 确定起始用户ID（在现有500个用户之后）
    existing_users = []
    if os.path.exists(output_root):
        for item in os.listdir(output_root):
            if item.startswith('客户'):
                try:
                    user_id = int(item[2:])
                    existing_users.append(user_id)
                except:
                    pass
    
    if existing_users:
        start_id = max(existing_users) + 1
    else:
        start_id = 1
    
    # 生成1500个新用户数据
    print(f"开始生成1500个新用户数据，起始ID: {start_id}")
    generate_new_users(start_id, 1500)
    print("生成完成！")
