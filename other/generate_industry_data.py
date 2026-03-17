#!/usr/bin/env python3
"""
生成指定行业类别的模拟数据

要求包含：
- 大工业用电（至少250条）
- 非工业（至少250条）
- 农业灌溉（至少250条）
- 商业（至少250条）
- 居民生活（至少250条）
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

sys.path.append(os.path.dirname(__file__))


class IndustryDataGenerator:
    """行业数据生成器"""

    def __init__(self, output_dir='anomaly_detection_engine/mock_data/industry_data'):
        """初始化生成器"""
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 行业配置
        self.industry_config = self._load_industry_config()

        # 电价配置
        self.electricity_prices = {
            'peak': {'purchase': 0.8539, 'distribution': 0.2142, 'loss': 0.0274, 'system': 0.0512},
            'flat': {'purchase': 0.5023, 'distribution': 0.126, 'loss': 0.0161, 'system': 0.0301},
            'valley': {'purchase': 0.1909, 'distribution': 0.0479, 'loss': 0.0061, 'system': 0.0114}
        }

        # 基本费率
        self.fee_rates = {
            'water_fund_rate': 0.024,
            'reservoir_fund_rate': 0.002,
            'renewable_fund_rate': 0.005,
            'basic_fee_per_kva': 25.0
        }

        print(f"行业数据生成器初始化完成，输出目录: {output_dir}")

    def _load_industry_config(self):
        """加载行业配置"""
        return {
            '大工业用电': {
                'sub_industries': {
                    'ICC1710': '钢铁制造',
                    'ICC1720': '机械制造',
                    'ICC1730': '化工生产',
                    'ICC1740': '纺织业'
                },
                'base_load_range': (50000, 200000),
                'voltage_levels': ['交流10kV', '交流35kV', '交流110kV'],
                'shifts': 24,
                'seasonal_factors': {'winter': 1.1, 'spring': 1.0, 'summer': 1.2, 'autumn': 1.0},
                'peak_pattern': {
                    'workday': {
                        'peak_hours': [9, 10, 11, 14, 15, 16, 17, 18, 19, 20],
                        'peak_multiplier': [1.5, 1.6, 1.5, 1.4, 1.5, 1.6, 1.5, 1.4, 1.3, 1.2],
                        'flat_hours': [8, 12, 13, 21, 22],
                        'flat_multiplier': [1.0, 1.0, 1.0, 0.8, 0.6],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 23],
                        'valley_multiplier': [0.3, 0.3, 0.3, 0.3, 0.3, 0.4, 0.6, 0.8, 0.4]
                    },
                    'weekend': {
                        'peak_hours': [9, 10, 11, 14, 15, 16, 17, 18, 19, 20],
                        'peak_multiplier': [1.2, 1.3, 1.2, 1.1, 1.2, 1.3, 1.2, 1.1, 1.0, 0.9],
                        'flat_hours': [8, 12, 13, 21, 22],
                        'flat_multiplier': [0.8, 0.8, 0.8, 0.6, 0.5],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 23],
                        'valley_multiplier': [0.2, 0.2, 0.2, 0.2, 0.2, 0.3, 0.5, 0.8, 0.3]
                    }
                }
            },
            '非工业': {
                'sub_industries': {
                    'NI001': '机关单位',
                    'NI002': '事业单位',
                    'NI003': '公共设施',
                    'NI004': '医疗机构'
                },
                'base_load_range': (5000, 20000),
                'voltage_levels': ['交流380V', '交流10kV'],
                'shifts': 8,
                'seasonal_factors': {'winter': 1.0, 'spring': 1.0, 'summer': 1.1, 'autumn': 1.0},
                'peak_pattern': {
                    'workday': {
                        'peak_hours': [8, 9, 10, 11, 14, 15, 16, 17],
                        'peak_multiplier': [1.3, 1.5, 1.4, 1.3, 1.4, 1.5, 1.4, 1.3],
                        'flat_hours': [12, 13, 18, 19, 20],
                        'flat_multiplier': [1.0, 1.0, 0.9, 0.8, 0.7],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 21, 22, 23],
                        'valley_multiplier': [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.5, 0.8, 0.3, 0.2, 0.1]
                    },
                    'weekend': {
                        'peak_hours': [9, 10, 11, 14, 15, 16],
                        'peak_multiplier': [1.0, 1.1, 1.0, 1.0, 1.1, 1.0],
                        'flat_hours': [8, 12, 13, 17, 18, 19, 20],
                        'flat_multiplier': [0.6, 0.6, 0.6, 0.5, 0.5, 0.4, 0.3],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 21, 22, 23],
                        'valley_multiplier': [0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.3, 0.2, 0.1, 0.1]
                    }
                }
            },
            '农业灌溉': {
                'sub_industries': {
                    'IA01100': '农业灌溉',
                    'IA01200': '养殖业'
                },
                'base_load_range': (10000, 50000),
                'voltage_levels': ['交流380V', '交流10kV'],
                'shifts': 0,
                'seasonal_factors': {'winter': 0.3, 'spring': 2.5, 'summer': 1.5, 'autumn': 2.0},
                'peak_pattern': {
                    'workday': {
                        'peak_hours': [6, 7, 8, 9, 10, 11, 16, 17, 18, 19, 20],
                        'peak_multiplier': [1.5, 1.8, 2.0, 1.8, 1.5, 1.3, 1.3, 1.5, 1.8, 1.5, 1.2],
                        'flat_hours': [12, 13, 14, 15],
                        'flat_multiplier': [1.0, 1.0, 1.0, 1.0],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 21, 22, 23],
                        'valley_multiplier': [0.1, 0.1, 0.2, 0.3, 0.5, 0.8, 0.3, 0.2, 0.1]
                    },
                    'weekend': {
                        'peak_hours': [6, 7, 8, 9, 10, 11, 16, 17, 18, 19, 20],
                        'peak_multiplier': [1.4, 1.7, 1.9, 1.7, 1.4, 1.2, 1.2, 1.4, 1.7, 1.4, 1.1],
                        'flat_hours': [12, 13, 14, 15],
                        'flat_multiplier': [0.9, 0.9, 0.9, 0.9],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 21, 22, 23],
                        'valley_multiplier': [0.1, 0.1, 0.2, 0.3, 0.4, 0.7, 0.2, 0.1, 0.1]
                    }
                }
            },
            '商业': {
                'sub_industries': {
                    'IM8401': '商场',
                    'IM8402': '学校',
                    'IM8403': '写字楼',
                    'IM8404': '酒店'
                },
                'base_load_range': (8000, 30000),
                'voltage_levels': ['交流380V', '交流10kV'],
                'shifts': 12,
                'seasonal_factors': {'winter': 1.0, 'spring': 1.0, 'summer': 1.2, 'autumn': 1.0},
                'peak_pattern': {
                    'workday': {
                        'peak_hours': [10, 11, 12, 13, 14, 15, 18, 19, 20, 21],
                        'peak_multiplier': [1.3, 1.5, 1.6, 1.5, 1.4, 1.3, 1.5, 1.6, 1.5, 1.3],
                        'flat_hours': [8, 9, 16, 17, 22],
                        'flat_multiplier': [0.9, 1.0, 1.0, 1.0, 0.8],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 23],
                        'valley_multiplier': [0.2, 0.2, 0.2, 0.2, 0.3, 0.5, 0.7, 0.8, 0.3]
                    },
                    'weekend': {
                        'peak_hours': [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
                        'peak_multiplier': [1.5, 1.7, 1.8, 1.7, 1.6, 1.5, 1.4, 1.3, 1.5, 1.6, 1.5, 1.3],
                        'flat_hours': [8, 9, 22],
                        'flat_multiplier': [0.8, 0.9, 0.7],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 23],
                        'valley_multiplier': [0.1, 0.1, 0.1, 0.1, 0.2, 0.4, 0.6, 0.8, 0.2]
                    }
                }
            },
            '居民生活': {
                'sub_industries': {
                    'IR0001': '居民用电'
                },
                'base_load_range': (100, 500),
                'voltage_levels': ['交流220V', '交流380V'],
                'shifts': 0,
                'seasonal_factors': {'winter': 1.2, 'spring': 1.0, 'summer': 1.3, 'autumn': 1.0},
                'peak_pattern': {
                    'workday': {
                        'peak_hours': [7, 8, 18, 19, 20, 21],
                        'peak_multiplier': [1.5, 1.3, 1.6, 1.8, 1.7, 1.4],
                        'flat_hours': [9, 10, 11, 12, 13, 14, 15, 16, 17, 22],
                        'flat_multiplier': [0.8, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.8, 0.9, 1.0],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 23],
                        'valley_multiplier': [0.3, 0.3, 0.3, 0.3, 0.3, 0.5, 0.8, 0.4]
                    },
                    'weekend': {
                        'peak_hours': [8, 9, 10, 11, 18, 19, 20, 21],
                        'peak_multiplier': [1.4, 1.3, 1.2, 1.1, 1.7, 1.9, 1.8, 1.5],
                        'flat_hours': [12, 13, 14, 15, 16, 17, 22],
                        'flat_multiplier': [0.9, 0.9, 0.9, 0.9, 1.0, 1.1, 1.0],
                        'valley_hours': [0, 1, 2, 3, 4, 5, 6, 7, 23],
                        'valley_multiplier': [0.2, 0.2, 0.2, 0.2, 0.3, 0.5, 0.7, 0.8, 0.3]
                    }
                }
            }
        }

    def generate_data(self, customers_per_industry=250, months=None, anomaly_ratio=0.1):
        """
        生成数据

        Args:
            customers_per_industry: 每个行业的客户数量（默认250）
            months: 月份列表
            anomaly_ratio: 异常比例（默认10%）
        """
        if months is None:
            months = [f'2024{i:02d}' for i in range(1, 13)]

        print(f"\n开始生成数据...")
        print(f"每个行业客户数: {customers_per_industry}")
        print(f"月份: {len(months)}个月")
        print(f"异常比例: {anomaly_ratio*100}%")
        print()

        # 统计信息
        total_customers = 0
        total_anomalies = 0
        industry_mapping = {}

        # 为每个行业生成客户
        for industry_name, config in self.industry_config.items():
            print(f"\n{'='*60}")
            print(f"生成行业: {industry_name}")
            print(f"{'='*60}")

            sub_industries = config['sub_industries']
            num_sub_industries = len(sub_industries)

            # 计算每个子行业的客户数
            customers_per_sub = customers_per_industry // num_sub_industries
            remainder = customers_per_industry % num_sub_industries

            # 为每个子行业生成客户
            sub_industry_idx = 0
            for sub_industry_code, sub_industry_name in sub_industries.items():
                # 分配客户数（前几个子行业多分配一个）
                num_customers = customers_per_sub + (1 if sub_industry_idx < remainder else 0)

                print(f"\n  子行业: {sub_industry_name} ({sub_industry_code})")
                print(f"  客户数: {num_customers}")

                # 生成客户
                for i in range(num_customers):
                    customer_id = f"IND{industry_name[0]}{sub_industry_idx:02d}{i:04d}"

                    # 确定是否为异常客户
                    is_anomaly = np.random.random() < anomaly_ratio
                    if is_anomaly:
                        total_anomalies += 1

                    # 生成客户基本信息
                    customer_info = {
                        'customer_id': customer_id,
                        'industry_name': industry_name,
                        'sub_industry_code': sub_industry_code,
                        'sub_industry_name': sub_industry_name,
                        'voltage_level': np.random.choice(config['voltage_levels']),
                        'base_load': np.random.uniform(*config['base_load_range']),
                        'is_anomaly': is_anomaly
                    }

                    # 保存行业映射
                    industry_mapping[customer_id] = {
                        'industry_code': sub_industry_code,
                        'industry_name': sub_industry_name,
                        'production_shifts': config['shifts'],
                        'user_category': industry_name,
                        'voltage_level': customer_info['voltage_level'],
                        'market_type': '电网代购用户'
                    }

                    # 为每个月生成数据
                    for month in months:
                        self._generate_customer_month_data(customer_info, month, config)

                    total_customers += 1

                    if (i + 1) % 50 == 0:
                        print(f"    已生成 {i+1}/{num_customers} 个客户")

                sub_industry_idx += 1

        # 保存行业映射表
        self._save_industry_mapping(industry_mapping)

        print(f"\n{'='*60}")
        print(f"数据生成完成！")
        print(f"{'='*60}")
        print(f"总客户数: {total_customers}")
        print(f"异常客户数: {total_anomalies}")
        print(f"异常率: {total_anomalies/total_customers*100:.1f}%")
        print(f"输出目录: {self.output_dir}")
        print(f"行业映射表: {os.path.join(self.output_dir, 'industry_mapping.json')}")

        return {
            'total_customers': total_customers,
            'anomaly_customers': total_anomalies,
            'output_directory': self.output_dir
        }

    def _generate_customer_month_data(self, customer_info, month, config):
        """生成客户月度数据"""
        customer_id = customer_info['customer_id']
        is_anomaly = customer_info['is_anomaly']

        # 创建目录
        customer_dir = os.path.join(self.output_dir, customer_id, month)
        os.makedirs(customer_dir, exist_ok=True)

        # 生成负荷曲线
        load_data = self._generate_load_curve(customer_info, month, config, is_anomaly)

        # 生成电费明细
        detail_df = self._generate_monthly_detail(customer_id, month, load_data, customer_info)

        # 生成用户档案
        profile_df = self._generate_customer_profile(
            customer_id, month, customer_info, load_data, detail_df
        )

        # 保存文件
        detail_path = os.path.join(customer_dir, f'{month}.csv')
        profile_path = os.path.join(customer_dir, '用户档案.csv')

        detail_df.to_csv(detail_path, index=False, encoding='utf-8')
        profile_df.to_csv(profile_path, index=False, encoding='utf-8')

    def _generate_load_curve(self, customer_info, month, config, is_anomaly):
        """生成负荷曲线"""
        base_load = customer_info['base_load']

        # 确定季节
        month_num = int(month[-2:])
        if month_num in [12, 1, 2]:
            season = 'winter'
        elif month_num in [3, 4, 5]:
            season = 'spring'
        elif month_num in [6, 7, 8]:
            season = 'summer'
        else:
            season = 'autumn'

        # 季节调整
        seasonal_factor = config['seasonal_factors'][season]
        adjusted_base_load = base_load * seasonal_factor

        # 确定日期类型
        day_of_month = np.random.randint(1, 28)
        is_weekend = day_of_month <= 5
        day_type = 'weekend' if is_weekend else 'workday'

        # 生成24小时负荷
        pattern = config['peak_pattern'][day_type]
        hourly_load = []

        # 检查时段覆盖情况
        all_hours = set(range(24))
        covered_hours = set(pattern['peak_hours']) | set(pattern['flat_hours']) | set(pattern['valley_hours'])
        if len(covered_hours) < 24:
            print(f"警告: 时段覆盖不完整，缺失小时: {all_hours - covered_hours}")

        for hour in range(24):
            if hour in pattern['peak_hours']:
                idx = pattern['peak_hours'].index(hour)
                multiplier = pattern['peak_multiplier'][idx]
            elif hour in pattern['flat_hours']:
                idx = pattern['flat_hours'].index(hour)
                multiplier = pattern['flat_multiplier'][idx]
            elif hour in pattern['valley_hours']:
                idx = pattern['valley_hours'].index(hour)
                multiplier = pattern['valley_multiplier'][idx]
            else:
                # 默认使用谷时段倍率
                multiplier = 0.3

            base_hourly = adjusted_base_load * multiplier / 24
            noise = np.random.normal(1.0, 0.1)
            noise = np.clip(noise, 0.7, 1.3)

            hourly_load_val = base_hourly * noise

            if is_anomaly:
                hourly_load_val = self._apply_anomaly(hourly_load_val, hour, month)

            hourly_load.append(max(0, hourly_load_val))

        # 分类峰谷电量
        peak_hours = [11, 12, 13, 18, 19, 20]
        valley_hours = [0, 1, 2, 3, 4, 5, 6, 7, 21, 22, 23]

        peak_total = sum(hourly_load[h] for h in peak_hours)
        valley_total = sum(hourly_load[h] for h in valley_hours)
        flat_total = sum(hourly_load) - peak_total - valley_total

        return {
            'hourly_load': hourly_load,
            'peak_total': peak_total,
            'flat_total': flat_total,
            'valley_total': valley_total
        }

    def _apply_anomaly(self, load, hour, month):
        """应用异常模式"""
        anomaly_types = ['high_consumption', 'unusual_timing', 'peak_shift', 'seasonal_anomaly']
        anomaly_type = np.random.choice(anomaly_types)

        if anomaly_type == 'high_consumption':
            return load * np.random.uniform(1.5, 2.0)
        elif anomaly_type == 'unusual_timing':
            if hour in [2, 3, 4, 5]:
                return load * np.random.uniform(3.0, 5.0)
            else:
                return load * np.random.uniform(0.3, 0.6)
        elif anomaly_type == 'peak_shift':
            peak_hours = [11, 12, 13, 18, 19, 20]
            valley_hours = [0, 1, 2, 3, 4, 5, 6, 7, 21, 22, 23]
            if hour in peak_hours:
                return load * np.random.uniform(0.2, 0.4)
            elif hour in valley_hours:
                return load * np.random.uniform(2.0, 3.5)
        elif anomaly_type == 'seasonal_anomaly':
            month_num = int(month[-2:])
            if month_num in [12, 1, 2, 6, 7, 8]:
                return load * np.random.uniform(0.3, 0.5)

        return load

    def _generate_monthly_detail(self, customer_id, month, load_data, customer_info):
        """生成月度电费明细"""
        rows = []

        time_periods = [
            ('峰', load_data['peak_total'], 'peak'),
            ('平', load_data['flat_total'], 'flat'),
            ('谷', load_data['valley_total'], 'valley')
        ]

        for time_period, consumption, price_key in time_periods:
            if consumption > 0:
                prices = self.electricity_prices[price_key]

                row = {
                    '用户': customer_id,
                    '电费年月': month,
                    '计量点序号': 1,
                    '电量分段': '无',
                    '丰枯类型': '无',
                    '季节类型': '无',
                    '时段类型': time_period,
                    '电量': round(consumption, 0),
                    '代购（交易）电费电价': prices['purchase'],
                    '输配电费电价': prices['distribution'],
                    '电度电费': round(consumption * prices['purchase'], 2),
                    '重大水利基金': round(consumption * self.fee_rates['water_fund_rate'], 2),
                    '大中型水库移民后期扶持资金': round(consumption * self.fee_rates['reservoir_fund_rate'], 2),
                    '可再生能源发展基金': round(consumption * self.fee_rates['renewable_fund_rate'], 2),
                    '输配电费': round(consumption * prices['distribution'], 2),
                    '线损电费': round(consumption * prices['loss'], 2),
                    '政府性基金及附加': round(consumption * (self.fee_rates['water_fund_rate'] + self.fee_rates['reservoir_fund_rate'] + self.fee_rates['renewable_fund_rate']), 2),
                    '系统备用费': round(consumption * prices['system'], 2),
                    '合计': round(consumption * (prices['purchase'] + prices['distribution'] + prices['loss'] + prices['system'] + self.fee_rates['water_fund_rate'] + self.fee_rates['reservoir_fund_rate'] + self.fee_rates['renewable_fund_rate']), 2)
                }
                rows.append(row)

        return pd.DataFrame(rows)

    def _generate_customer_profile(self, customer_id, month, customer_info, load_data, detail_df):
        """生成用户档案"""
        total_consumption = load_data['peak_total'] + load_data['flat_total'] + load_data['valley_total']
        total_fee = detail_df['合计'].sum()

        # 标准格式的用户档案
        profile = {
            '用户': customer_id,
            '电费年月': month,
            '计量点序号': 1,
            '电费状态': '电费发行',
            '计量方式': '高供高计',
            '复核状态': '',
            '用户类别': '公线专变客户',
            '用电类别': customer_info['industry_name'],
            '阶梯类型': '非阶梯',
            '抄表次数': 1,
            '电压等级': customer_info['voltage_level'],
            '线路名称': f"线路{np.random.randint(1, 11):02d}",
            '市场化属性分类': '市场化交易用户',
            '1.5倍电价标志': '否',
            '表止码': round(10000 + total_consumption, 2),
            '计费电量': round(total_consumption, 2),
            '免费电量': 0,
            '有功总电量': round(total_consumption, 2),
            '无功总电量': round(total_consumption * 0.2, 2),
            '有功变损电量': 0.0,
            '无功变损电量': 0.0,
            '退补电量': 0,
            '线损电量': 0,
            '总电费': round(total_fee, 2),
            '附加费合计': round(total_fee * 0.05, 2),
            '力调电费': 0.0,
            '基本电费': round(np.random.uniform(0, 500), 2),
            '退补电费': 0.0,
            '需求响应总电费': 0.0,
            '电度电费': round(total_fee * 0.8, 2),
            '电能电费': round(total_fee * 0.9, 2),
            '代购电费': round(total_fee * 0.6, 2),
            '输配电费': round(total_fee * 0.2, 2),
            '输配电费损益': 0.0,
            '输配尖峰加价': 0.0,
            '上网环节线损电费': round(total_fee * 0.02, 2),
            '系统运行费': round(total_fee * 0.03, 2),
            '输配电价类别': '两部制',
            '需量是否9折': '否',
            '环境溢价电费': 0.0,
            '年累计电量': round(total_consumption, 2),
            '基本电费计算方式': '按变压器容量',
            '输配电价': '大工业10(20)千伏（珠三角五市）(两部制)',
            '目录电价': '大工业(1-10kV)',
            '代购电价名称': '01002011',
            '尖电量': 0.0,
            '峰电量': round(load_data['peak_total'], 2),
            '平电量': round(load_data['flat_total'], 2),
            '谷电量': round(load_data['valley_total'], 2)
        }

        return pd.DataFrame([profile])

    def _save_industry_mapping(self, industry_mapping):
        """保存行业映射表"""
        mapping_path = os.path.join(self.output_dir, 'industry_mapping.json')

        with open(mapping_path, 'w', encoding='utf-8') as f:
            json.dump(industry_mapping, f, ensure_ascii=False, indent=2)

        print(f"\n行业映射表已保存到: {mapping_path}")


def main():
    """主函数"""
    print("="*60)
    print("行业模拟数据生成器")
    print("="*60)

    # 创建生成器
    generator = IndustryDataGenerator()

    # 生成数据（每个行业250个客户）
    result = generator.generate_data(
        customers_per_industry=250,
        months=[f'2024{i:02d}' for i in range(1, 13)],
        anomaly_ratio=0.1
    )

    print("\n" + "="*60)
    print("生成完成！")
    print("="*60)
    print(f"输出目录: {result['output_directory']}")
    print(f"总客户数: {result['total_customers']}")
    print(f"异常客户数: {result['anomaly_customers']}")
    print("\n下一步：")
    print("1. 在Web应用中选择数据集: anomaly_detection_engine/mock_data/industry_data")
    print("2. 执行异常检测")
    print("="*60)


if __name__ == "__main__":
    main()
