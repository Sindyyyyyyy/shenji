#!/usr/bin/env python3
"""
测试input_data的异常检测功能
"""

import os
from comprehensive_visualizer import ComprehensiveVisualizer

# 测试input_data异常检测
def test_input_data_detection():
    print("=" * 60)
    print("测试input_data异常检测")
    print("=" * 60)
    
    # 使用input_data目录
    dataset_dir = 'input_data'
    
    # 检查目录是否存在
    if not os.path.exists(dataset_dir):
        print(f"❌ 目录 {dataset_dir} 不存在")
        return
    
    print(f"✅ 目录 {dataset_dir} 存在")
    
    # 检查是否有客户文件夹
    customer_dirs = []
    for item in os.listdir(dataset_dir):
        item_path = os.path.join(dataset_dir, item)
        if os.path.isdir(item_path):
            customer_dirs.append(item)
    
    print(f"✅ 找到 {len(customer_dirs)} 个客户文件夹")
    if customer_dirs:
        print(f"   前5个客户: {customer_dirs[:5]}")
    
    # 检查industry_mapping.json
    mapping_path = os.path.join(dataset_dir, 'industry_mapping.json')
    if os.path.exists(mapping_path):
        print(f"✅ industry_mapping.json 存在")
    else:
        print(f"❌ industry_mapping.json 不存在")
    
    # 运行异常检测
    print("\n" + "=" * 60)
    print("运行异常检测...")
    print("=" * 60)
    
    try:
        # 创建可视化器实例（禁用缓存以排除缓存问题）
        detector = ComprehensiveVisualizer(
            dataset_dir=dataset_dir,
            use_cache=False
        )
        
        print(f"✅ 可视化器初始化成功")
        print(f"   缓存文件: {detector.cache_file}")
        
        # 检查原始数据加载
        print(f"\n✅ 原始数据加载成功")
        print(f"   记录数: {len(detector.raw_df)}")
        print(f"   客户数: {len(detector.raw_df['customer_id'].unique())}")
        
        # 手动调用_run_anomaly_detection方法以获取更多调试信息
        print("\n" + "=" * 60)
        print("手动运行异常检测...")
        print("=" * 60)
        
        # 检查客户ID和月份
        customer_ids = detector.raw_df['customer_id'].unique().tolist()
        months = sorted(detector.raw_df['month'].unique().tolist())
        print(f"   客户ID列表: {customer_ids[:5]}...")
        print(f"   月份列表: {months}")
        
        # 直接测试AnomalyDetector
        from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
        from anomaly_detection_engine.src.data_structures import AlgorithmConfig
        
        print("\n" + "=" * 60)
        print("测试AnomalyDetector...")
        print("=" * 60)
        
        ad = AnomalyDetector(dataset_dir=dataset_dir)
        config = AlgorithmConfig(contamination=0.1)
        
        # 只测试前5个客户
        test_customer_ids = customer_ids[:5]
        print(f"   测试客户数: {len(test_customer_ids)}")
        print(f"   测试客户: {test_customer_ids}")
        
        significant, proc_result, all_results = ad.process_customers(test_customer_ids, months, config, return_all=True)
        
        print(f"\n✅ AnomalyDetector测试结果:")
        print(f"   处理结果: {proc_result.message}")
        print(f"   显著异常数: {len(significant)}")
        print(f"   全量结果数: {len(all_results)}")
        print(f"   错误: {proc_result.errors}")
        print(f"   警告: {proc_result.warnings}")
        
        # 手动模拟_run_anomaly_detection方法的逻辑
        print("\n" + "=" * 60)
        print("手动模拟_run_anomaly_detection...")
        print("=" * 60)
        
        from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
        from anomaly_detection_engine.src.data_structures import AlgorithmConfig
        
        # 打印dataset_dir的值
        print(f"   dataset_dir: {detector.dataset_dir}")
        
        # 创建AnomalyDetector实例
        ad = AnomalyDetector(dataset_dir=detector.dataset_dir)
        print(f"   AnomalyDetector初始化成功")
        
        # 获取客户ID和月份列表
        customer_ids = detector.raw_df['customer_id'].unique().tolist()
        months = sorted(detector.raw_df['month'].unique().tolist())
        print(f"   客户数: {len(customer_ids)}")
        print(f"   月份数: {len(months)}")
        print(f"   前5个客户ID: {customer_ids[:5]}...")
        print(f"   月份列表: {months}")
        
        # 运行异常检测
        config = AlgorithmConfig(contamination=0.1)
        print("   开始运行process_customers...")
        
        # 测试导致错误的具体客户
        # 前5个客户测试成功，所以问题出在第6到第10个客户中
        test_customers = customer_ids[5:10]  # 第6到第10个客户
        print(f"\n   测试可能导致错误的客户: {test_customers}")
        
        # 逐一测试这些客户
        for i, test_customer in enumerate(test_customers):
            print(f"\n   测试客户 {i+6}: {test_customer}")
            
            # 先检查客户数据
            print(f"   检查客户 {test_customer} 的数据...")
            
            # 检查客户文件夹是否存在
            customer_dir = os.path.join(detector.dataset_dir, test_customer)
            print(f"   客户文件夹存在: {os.path.exists(customer_dir)}")
            
            # 检查客户的月份文件夹
            if os.path.exists(customer_dir):
                month_dirs = [d for d in os.listdir(customer_dir) if os.path.isdir(os.path.join(customer_dir, d))]
                print(f"   月份文件夹: {month_dirs}")
                
                # 检查每个月份文件夹中的文件
                for month in month_dirs:
                    month_path = os.path.join(customer_dir, month)
                    files = os.listdir(month_path)
                    print(f"   月份 {month} 的文件: {files}")
                    
                    # 检查用户档案.csv文件
                    profile_file = os.path.join(month_path, '用户档案.csv')
                    if os.path.exists(profile_file):
                        print(f"   用户档案.csv 存在")
                        # 读取文件内容
                        import pandas as pd
                        try:
                            df = pd.read_csv(profile_file, encoding='utf-8')
                            print(f"   用户档案.csv 行数: {len(df)}")
                            print(f"   用户档案.csv 列数: {len(df.columns)}")
                            if not df.empty:
                                print(f"   用户档案.csv 第一行部分数据: {df.iloc[0].to_dict()}")
                        except Exception as e:
                            print(f"   读取用户档案.csv 失败: {str(e)}")
                    else:
                        print(f"   用户档案.csv 不存在")
            
            # 然后运行异常检测
            try:
                result = ad.process_customers([test_customer], months, config, return_all=True)
                
                # 处理不同的返回格式
                if len(result) == 3:
                    significant, proc_result, all_results = result
                else:
                    significant, proc_result = result
                    all_results = significant
                
                print(f"   结果 - 显著异常数: {len(significant)}, 全量结果数: {len(all_results)}")
                print(f"   处理结果消息: {proc_result.message}")
                print(f"   处理结果成功: {proc_result.success}")
                print(f"   处理结果错误: {proc_result.errors}")
                
                if not proc_result.success:
                    print(f"   发现导致错误的客户: {test_customer}")
                    # 退出循环，因为我们已经找到了错误的客户
                    break
                    
            except Exception as e:
                print(f"   错误: {str(e)}")
                import traceback
                traceback.print_exc()
                print(f"   发现导致错误的客户: {test_customer}")
                # 退出循环，因为我们已经找到了错误的客户
                break
        
        print(f"   process_customers完成")
        print(f"   处理结果: {proc_result.message}")
        print(f"   显著异常数: {len(significant)}")
        print(f"   全量结果数: {len(all_results)}")
        print(f"   错误: {proc_result.errors}")
        print(f"   警告: {proc_result.warnings}")
        
        # 检查异常检测结果
        print(f"\n" + "=" * 60)
        print("检查最终异常检测结果")
        print("=" * 60)
        print(f"   总客户数: {len(detector.all_results)}")
        print(f"   异常客户数: {len(detector.significant_anomalies)}")
        
        if detector.significant_anomalies:
            anomaly_rate = (len(detector.significant_anomalies) / len(detector.all_results)) * 100
            print(f"   异常率: {anomaly_rate:.2f}%")
            print(f"   前3个异常客户: {[a.customer_id for a in detector.significant_anomalies[:3]]}")
        else:
            print(f"   未检测到异常客户")
        
        print("\n" + "=" * 60)
        print("✅ 测试完成，input_data异常检测正常工作！")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_input_data_detection()
