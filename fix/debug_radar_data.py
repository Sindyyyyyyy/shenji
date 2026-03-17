#!/usr/bin/env python3
"""
雷达图数据诊断脚本
打印前3个异常客户的雷达图数据，分析为什么所有雷达图看起来都一样
"""

import os
import numpy as np
import pandas as pd
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig

def load_raw_data():
    """加载原始数据"""
    dataset_dir = 'anomaly_detection_engine/mock_data/large_test'
    data = []
    if not os.path.exists(dataset_dir):
        return pd.DataFrame()
    
    for customer_id in os.listdir(dataset_dir):
        if not customer_id.startswith('MOCK'):
            continue
        customer_path = os.path.join(dataset_dir, customer_id)
        for month in os.listdir(customer_path):
            profile_path = os.path.join(customer_path, month, '用户档案.csv')
            if os.path.exists(profile_path):
                try:
                    temp_df = pd.read_csv(profile_path, encoding='utf-8')
                    if not temp_df.empty:
                        row = temp_df.iloc[0].to_dict()
                        row['customer_id'] = customer_id
                        row['month'] = month
                        data.append(row)
                except:
                    pass
    return pd.DataFrame(data)

def main():
    print("="*80)
    print("雷达图数据诊断脚本")
    print("="*80)
    
    # 1. 加载数据
    print("\n[步骤1] 加载原始数据...")
    raw_df = load_raw_data()
    print(f"成功加载 {len(raw_df)} 条月度记录，{raw_df['customer_id'].nunique()} 个客户")
    
    # 2. 运行异常检测
    print("\n[步骤2] 运行异常检测引擎...")
    detector = AnomalyDetector()
    customer_ids = raw_df['customer_id'].unique().tolist()
    months = sorted(raw_df['month'].unique().tolist())
    
    config = AlgorithmConfig(contamination=0.1)
    significant, proc_result, all_results = detector.process_customers(
        customer_ids, months, config, return_all=True
    )
    
    print(f"检测到 {len(significant)} 个显著异常客户")
    
    # 3. 分析前3个异常客户的雷达图数据
    print("\n"+"="*80)
    print("[步骤3] 分析前3个异常客户的雷达图数据")
    print("="*80)
    
    top_anomalies = sorted(significant, key=lambda x: x.anomaly_score, reverse=True)[:3]
    
    for idx, r in enumerate(top_anomalies, 1):
        print(f"\n{'─'*80}")
        print(f"异常客户 #{idx}")
        print(f"{'─'*80}")
        print(f"客户ID: {r.customer_id}")
        print(f"异常得分: {r.anomaly_score:.4f}")
        print(f"置信度: {r.confidence:.4f}")
        print(f"风险等级: {r.risk_level}")
        
        # 获取该客户的档案信息
        cust_df = raw_df[raw_df['customer_id'] == r.customer_id].sort_values('month')
        profile = cust_df.iloc[0].to_dict()
        print(f"用电类别: {profile.get('用电类别')}")
        
        # 获取完整的异常检测结果
        target_res = next((res for res in all_results if res.customer_id == r.customer_id), r)
        
        print(f"\n【数据源1：processed_features (归一化特征)】")
        print(f"全部8项特征:")
        feature_names = ['ts_mean', 'ts_volatility', 'ts_avg_mom_change', 'ts_seasonal_index',
                        'biz_peak_ratio', 'biz_valley_ratio', 'biz_unit_price', 'biz_basic_fee_ratio']
        for i, (name, val) in enumerate(zip(feature_names, target_res.processed_features)):
            print(f"  feature_{i} ({name}): {val:8.4f}")
        
        print(f"\n【数据源2：cluster_centroid (聚类中心)】")
        centroid = target_res.cluster_centroid
        if isinstance(centroid, (list, np.ndarray)):
            print(f"类型: numpy array/list, 长度={len(centroid)}")
            for i, val in enumerate(centroid):
                if i < 8:
                    print(f"  centroid_{i} ({feature_names[i]}): {val:8.4f}")
        elif isinstance(centroid, dict):
            print(f"类型: dict, 键={list(centroid.keys())}")
            for k, v in centroid.items():
                print(f"  {k}: {v:8.4f}")
        else:
            print(f"类型: {type(centroid)}, 值={centroid}")
        
        print(f"\n【雷达图实际使用的数据】")
        display_keys = ['feature_0', 'feature_1', 'feature_3', 'feature_4', 'feature_5']
        display_names = ['年度平均负荷', '用电波动率', '季节性指数', '峰电占比', '谷电占比']
        
        current_r = []
        reference_r = []
        
        for k in display_keys:
            idx = int(k.split('_')[1])
            val = target_res.processed_features[idx]
            current_r.append(float(val))
            
            if isinstance(centroid, (list, np.ndarray)):
                # 检查索引是否越界
                if idx < len(centroid):
                    reference_r.append(float(centroid[idx]))
                else:
                    print(f"  警告: centroid长度={len(centroid)}, 但尝试访问索引{idx}, 使用0填充")
                    reference_r.append(0.0)
            elif isinstance(centroid, dict):
                reference_r.append(float(centroid.get(k, 0)))
            else:
                reference_r.append(0.0)
        
        print(f"\n指标对比:")
        print(f"{'指标名称':<15} {'当前客户':>12} {'同类基准':>12} {'差异':>12}")
        print(f"{'-'*55}")
        for name, cur, ref in zip(display_names, current_r, reference_r):
            diff = cur - ref
            print(f"{name:<15} {cur:>12.4f} {ref:>12.4f} {diff:>12.4f}")
        
        # 闭合雷达图（首尾相接）
        current_r_closed = current_r + [current_r[0]]
        reference_r_closed = reference_r + [reference_r[0]]
        
        print(f"\n雷达图数组 (闭合后6个点):")
        print(f"  current_r:   {[f'{v:.3f}' for v in current_r_closed]}")
        print(f"  reference_r: {[f'{v:.3f}' for v in reference_r_closed]}")
        print(f"\n数值范围:")
        print(f"  current_r:   最小={min(current_r):.3f}, 最大={max(current_r):.3f}, 范围={max(current_r)-min(current_r):.3f}")
        print(f"  reference_r: 最小={min(reference_r):.3f}, 最大={max(reference_r):.3f}, 范围={max(reference_r)-min(reference_r):.3f}")
    
    # 4. 结论
    print("\n" + "="*80)
    print("诊断结论")
    print("="*80)
    print("""
如果发现：
1. current_r 的所有值都接近0（例如-0.2到0.2之间）
   → 说明归一化特征值太小，在雷达图上看起来就是缩在中间的红点
   
2. reference_r 的所有值也接近0
   → 说明这些异常客户被分到了同一个聚类，它们的聚类中心接近原点
   
3. 不同客户的current_r和reference_r都很相似
   → 说明所有异常客户在归一化特征空间中确实接近，无法区分
   
【解决方案】
不应该使用归一化后的processed_features绘制雷达图！
应该使用原始业务指标（总电量、单价、峰谷比等）进行对比。
    """)

if __name__ == "__main__":
    main()
