#!/usr/bin/env python3
"""
生成500个客户的单月测试数据
并将其添加到input_data目录中
"""

import os
import sys
import json
import shutil
sys.path.insert(0, os.path.abspath('.'))

from anomaly_detection_engine.mock_data.generator import MockDataGenerator

def generate_single_month_data():
    """生成单月测试数据"""
    print("=" * 60)
    print("开始生成500个客户的单月测试数据")
    print("=" * 60)
    
    # 创建临时生成器配置
    temp_config = {
        "generator": {
            "output_dir": "temp_single_month_data",
            "customer_prefix": "TEST",
            "default_months": ["202401"],  # 只生成1月份数据
            "min_customers_per_cluster": 100,
            "batch_size": 100
        },
        "industry_distribution": {
            "大工业用电": {
                "ICC1710": {"name": "钢铁制造", "weight": 0.25, "shifts": 24},
                "ICC1720": {"name": "机械制造", "weight": 0.25, "shifts": 16},
                "ICC1730": {"name": "化工生产", "weight": 0.25, "shifts": 24},
                "ICC1740": {"name": "纺织业", "weight": 0.25, "shifts": 8}
            },
            "一般工商业": {
                "IM8401": {"name": "商场", "weight": 0.25, "shifts": 12},
                "IM8402": {"name": "学校", "weight": 0.25, "shifts": 8},
                "IM8403": {"name": "写字楼", "weight": 0.25, "shifts": 10},
                "IM8404": {"name": "酒店", "weight": 0.25, "shifts": 24}
            },
            "农业生产": {
                "IA01100": {"name": "农业灌溉", "weight": 0.5, "shifts": 0},
                "IA01200": {"name": "养殖业", "weight": 0.5, "shifts": 24}
            },
            "居民": {
                "IR0001": {"name": "居民用电", "weight": 1.0, "shifts": 0}
            }
        },
        "customer_distribution": {
            "大工业用电": 0.2,
            "一般工商业": 0.5,
            "农业生产": 0.15,
            "居民": 0.15
        },
        "voltage_distribution": {
            "交流10kV": 0.3,
            "交流380V": 0.4,
            "交流220V": 0.2,
            "交流110V": 0.1
        },
        "market_distribution": {
            "电网代购用户": 0.7,
            "市场化交易用户": 0.3
        },
        "anomaly_injection": {
            "enabled": True,
            "anomaly_ratio": 0.05,  # 提高异常比例到5%
            "anomaly_types": {
                "high_consumption": 0.25,
                "unusual_timing": 0.2,
                "peak_shift": 0.2,
                "seasonal_anomaly": 0.15,
                "fee_anomaly": 0.1,
                "efficiency_anomaly": 0.1
            }
        },
        "electricity_prices": {
            "peak": {
                "purchase": 0.8539,
                "distribution": 0.2142,
                "loss": 0.0274,
                "system": 0.0512
            },
            "flat": {
                "purchase": 0.5023,
                "distribution": 0.126,
                "loss": 0.0161,
                "system": 0.0301
            },
            "valley": {
                "purchase": 0.1909,
                "distribution": 0.0479,
                "loss": 0.0061,
                "system": 0.0114
            }
        },
        "fee_components": {
            "basic_fee_per_kva": 25.0,
            "water_fund_rate": 0.024,
            "reservoir_fund_rate": 0.002,
            "renewable_fund_rate": 0.005
        },
        "random_seed": 42
    }
    
    # 保存临时配置文件
    temp_config_path = "temp_config.json"
    with open(temp_config_path, 'w', encoding='utf-8') as f:
        json.dump(temp_config, f, ensure_ascii=False, indent=2)
    
    try:
        # 创建生成器
        generator = MockDataGenerator(temp_config_path)
        
        # 生成500个客户的单月数据
        result = generator.generate_customers(
            num_customers=500,
            months=["202401"],  # 只生成1月份数据
            include_anomalies=True
        )
        
        print("\n生成结果:")
        print(f"- 生成客户数: {result['total_customers']}")
        print(f"- 异常客户数: {result['anomaly_customers']}")
        print(f"- 生成目录: {result['output_directory']}")
        
        # 复制到input_data目录
        input_data_dir = "input_data"
        os.makedirs(input_data_dir, exist_ok=True)
        
        # 复制客户数据
        temp_output_dir = temp_config["generator"]["output_dir"]
        customer_dirs = [d for d in os.listdir(temp_output_dir) 
                       if os.path.isdir(os.path.join(temp_output_dir, d)) 
                       and d.startswith("TEST")]
        
        print(f"\n开始复制 {len(customer_dirs)} 个客户数据到input_data目录...")
        
        copied_count = 0
        for customer_dir in customer_dirs:
            src_path = os.path.join(temp_output_dir, customer_dir)
            dst_path = os.path.join(input_data_dir, customer_dir)
            
            # 复制目录
            shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
            copied_count += 1
            
            if copied_count % 50 == 0:
                print(f"已复制 {copied_count}/{len(customer_dirs)} 个客户")
        
        # 复制行业映射表
        temp_mapping_path = os.path.join(temp_output_dir, "industry_mapping.json")
        if os.path.exists(temp_mapping_path):
            input_mapping_path = os.path.join(input_data_dir, "industry_mapping.json")
            
            # 如果input_data目录已有industry_mapping.json，合并数据
            if os.path.exists(input_mapping_path):
                with open(input_mapping_path, 'r', encoding='utf-8') as f:
                    existing_mapping = json.load(f)
                
                with open(temp_mapping_path, 'r', encoding='utf-8') as f:
                    new_mapping = json.load(f)
                
                # 合并映射表
                merged_mapping = {**existing_mapping, **new_mapping}
                
                with open(input_mapping_path, 'w', encoding='utf-8') as f:
                    json.dump(merged_mapping, f, ensure_ascii=False, indent=2)
                
                print(f"\n已合并行业映射表，总客户数: {len(merged_mapping)}")
            else:
                shutil.copy2(temp_mapping_path, input_mapping_path)
                print(f"\n已复制行业映射表")
        
        print(f"\n复制完成！成功复制 {copied_count} 个客户数据到input_data目录")
        
        # 清理临时文件
        if os.path.exists(temp_output_dir):
            shutil.rmtree(temp_output_dir)
        if os.path.exists(temp_config_path):
            os.remove(temp_config_path)
        
        print("\n临时文件已清理")
        print("\n" + "=" * 60)
        print("测试数据生成完成！")
        print("=" * 60)
        print(f"- 生成客户数: {result['total_customers']}")
        print(f"- 异常客户数: {result['anomaly_customers']}")
        print(f"- 数据保存目录: {input_data_dir}")
        print(f"- 月份数据: 202401")
        
    except Exception as e:
        print(f"\n生成数据时出错: {e}")
        import traceback
        traceback.print_exc()
        
        # 清理临时文件
        if os.path.exists(temp_output_dir):
            shutil.rmtree(temp_output_dir)
        if os.path.exists(temp_config_path):
            os.remove(temp_config_path)
        
        sys.exit(1)

if __name__ == "__main__":
    generate_single_month_data()