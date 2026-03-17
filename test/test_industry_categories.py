#!/usr/bin/env python3
"""
测试脚本：验证input_data的行业类别读取和异常率计算
"""

import os
import json
import pandas as pd


def load_raw_df(dataset_dir):
    """加载原始月度数据"""
    data = []
    if not os.path.exists(dataset_dir):
        return pd.DataFrame()
    
    for customer_id in os.listdir(dataset_dir):
        customer_path = os.path.join(dataset_dir, customer_id)
        if not os.path.isdir(customer_path):
            continue
        
        for month in os.listdir(customer_path):
            profile_path = os.path.join(customer_path, month, '用户档案.csv')
            if os.path.exists(profile_path):
                try:
                    temp_df = pd.read_csv(profile_path, encoding='utf-8')
                    if not temp_df.empty:
                        row = temp_df.iloc[0].to_dict()
                        # 使用目录名作为customer_id
                        row['customer_id'] = customer_id
                        row['month'] = month
                        data.append(row)
                except Exception as e:
                    print(f"加载 {profile_path} 失败: {e}")
    
    return pd.DataFrame(data)


def load_industry_mapping(dataset_dir):
    """加载行业映射表"""
    mapping_path = os.path.join(dataset_dir, 'industry_mapping.json')
    if os.path.exists(mapping_path):
        try:
            with open(mapping_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ 警告：无法加载industry_mapping.json: {e}")
            return {}
    return {}


def get_customer_industry(customer_id, industry_mapping, raw_df):
    """获取客户的细分行业名"""
    if customer_id in industry_mapping:
        return industry_mapping[customer_id].get('industry_name', '未知')
    
    # 退化：从CSV读取用电类别
    cust_df = raw_df[raw_df['customer_id'] == customer_id]
    if not cust_df.empty:
        return cust_df.iloc[0].get('用电类别', '未知')
    return '未知'


def group_by_industry(raw_df, industry_mapping, selected_industries=None):
    """按行业分组数据"""
    industry_groups = {}
    
    # 1. 确定要处理的行业列表
    if selected_industries:
        target_industries = selected_industries
    else:
        # 收集所有客户的行业
        target_industries = set()
        customer_ids = raw_df['customer_id'].unique().tolist()
        for customer_id in customer_ids:
            ind = get_customer_industry(customer_id, industry_mapping, raw_df)
            if ind and ind != '未知':
                target_industries.add(ind)
        target_industries = sorted(list(target_industries))
    
    # 2. 初始化分组字典
    for ind in target_industries:
        industry_groups[ind] = {
            'customers': [],
            'anomalies': [],
            'total_customers': 0,
            'anomaly_count': 0,
            'high_risk_count': 0
        }
    
    # 3. 填充客户数据
    customer_ids = raw_df['customer_id'].unique().tolist()
    for customer_id in customer_ids:
        user_cat = get_customer_industry(customer_id, industry_mapping, raw_df)
        
        if user_cat in industry_groups:
            industry_groups[user_cat]['total_customers'] += 1
    
    # 4. 模拟异常数据（为了测试）
    # 假设每个行业有10%的异常客户
    for ind_name, data in industry_groups.items():
        anomaly_count = max(1, int(data['total_customers'] * 0.1))
        industry_groups[ind_name]['anomaly_count'] = anomaly_count
        industry_groups[ind_name]['high_risk_count'] = max(0, anomaly_count - 1)
    
    # 5. 移除没有客户的行业
    if not selected_industries:
        industry_groups = {k: v for k, v in industry_groups.items() if v['total_customers'] > 0}
        
    return industry_groups


def calculate_anomaly_rate(industry_groups):
    """计算异常率"""
    print("\n计算异常率...")
    for ind_name, data in industry_groups.items():
        total = data['total_customers']
        anomaly = data['anomaly_count']
        rate = (anomaly / total * 100) if total > 0 else 0
        print(f"- {ind_name}: 客户数={total}, 异常数={anomaly}, 异常率: {rate:.1f}%")
    
    # 计算总体异常率
    total_customers = sum(g['total_customers'] for g in industry_groups.values())
    total_anomalies = sum(g['anomaly_count'] for g in industry_groups.values())
    overall_rate = (total_anomalies / total_customers * 100) if total_customers > 0 else 0
    print(f"\n总体异常率: {overall_rate:.1f}%")


def test_industry_categories():
    """测试input_data的行业类别读取和异常率计算"""
    print("开始测试input_data的行业类别读取和异常率计算...")
    
    # 使用input_data目录
    dataset_dir = 'input_data'
    print(f"使用数据集目录: {dataset_dir}")
    
    # 加载原始数据
    print("\n1. 加载原始数据...")
    raw_df = load_raw_df(dataset_dir)
    print(f"成功加载 {len(raw_df)} 条月度记录")
    print(f"客户数量: {len(raw_df['customer_id'].unique())}")
    print(f"月份: {sorted(raw_df['month'].unique().tolist())}")
    
    # 加载行业映射
    print("\n2. 加载行业映射...")
    industry_mapping = load_industry_mapping(dataset_dir)
    print(f"行业映射客户数量: {len(industry_mapping)}")
    
    # 测试获取客户行业
    print("\n3. 测试获取客户行业...")
    customer_ids = raw_df['customer_id'].unique().tolist()[:5]  # 只测试前5个客户
    for customer_id in customer_ids:
        industry = get_customer_industry(customer_id, industry_mapping, raw_df)
        print(f"- {customer_id}: {industry}")
    
    # 测试行业分组
    print("\n4. 测试行业分组...")
    industry_groups = group_by_industry(raw_df, industry_mapping)
    print(f"行业数量: {len(industry_groups)}")
    
    # 计算异常率
    calculate_anomaly_rate(industry_groups)
    
    print("\n测试完成！")


if __name__ == "__main__":
    test_industry_categories()
