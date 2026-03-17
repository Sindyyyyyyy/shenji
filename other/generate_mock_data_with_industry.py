#!/usr/bin/env python3
"""
生成带行业分类的模拟数据

根据孤立森林算法要求，生成足够的样本量（每个聚类≥256个）
"""

import sys
import os

# 添加路径
sys.path.append(os.path.dirname(__file__))

from anomaly_detection_engine.mock_data.generator import MockDataGenerator


def calculate_required_customers():
    """计算需要生成的客户数量"""
    # 行业分布：
    # 大工业用电(20%): 4个行业 × 256 = 1024个
    # 一般工商业(50%): 4个行业 × 256 = 1024个
    # 农业生产(15%): 2个行业 × 256 = 512个  
    # 居民(15%): 1个行业 × 256 = 256个
    # 总计：2816个
    
    min_per_cluster = 256
    industry_counts = {
        '大工业用电': 4,
        '一般工商业': 4,
        '农业生产': 2,
        '居民': 1
    }
    
    total_clusters = sum(industry_counts.values())
    required_customers = total_clusters * min_per_cluster
    
    print(f"=== 客户数量计算 ===")
    print(f"最小聚类样本数: {min_per_cluster}")
    print(f"总行业群体数: {total_clusters}")
    print(f"需要生成客户数: {required_customers}")
    print()
    
    return required_customers


def main():
    """主函数"""
    print("=" * 60)
    print("开始生成带行业分类的大规模模拟数据")
    print("=" * 60)
    print()
    
    # 计算需要的客户数
    num_customers = calculate_required_customers()
    
    # 添加10%安全边际
    num_customers_with_buffer = int(num_customers * 1.1)
    print(f"添加10%安全边际后: {num_customers_with_buffer}个客户")
    print()
    
    # 创建生成器
    print("初始化数据生成器...")
    generator = MockDataGenerator()
    print()
    
    # 12个月完整数据
    months = [f'2024{i:02d}' for i in range(1, 13)]
    print(f"生成月份: {', '.join(months)}")
    print()
    
    # 估算时间
    print("预计耗时: 10-15分钟（取决于机器性能）")
    print("=" * 60)
    print()
    
    input("按Enter键开始生成（或Ctrl+C取消）...")
    print()
    
    # 生成数据
    result = generator.generate_customers(
        num_customers=num_customers_with_buffer,
        months=months,
        include_anomalies=True
    )
    
    print()
    print("=" * 60)
    print("数据生成完成！")
    print("=" * 60)
    print(f"✓ 生成客户数: {result['total_customers']}")
    print(f"✓ 异常客户数: {result['anomaly_customers']}")
    print(f"✓ 生成月份数: {len(result['months_generated'])}")
    print(f"✓ 输出目录: {result['output_directory']}")
    print(f"✓ 行业映射表: {os.path.join(result['output_directory'], 'industry_mapping.json')}")
    print()
    
    # 统计每个行业的客户数
    print("正在统计行业分布...")
    try:
        import json
        mapping_path = os.path.join(result['output_directory'], 'industry_mapping.json')
        with open(mapping_path, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
        
        industry_stats = {}
        for customer_id, info in mapping.items():
            industry_key = f"{info['industry_code']}_{info['industry_name']}"
            industry_stats[industry_key] = industry_stats.get(industry_key, 0) + 1
        
        print("\n行业分布统计：")
        print("-" * 60)
        for industry_key, count in sorted(industry_stats.items()):
            code, name = industry_key.split('_', 1)
            status = "✓" if count >= 256 else "⚠"
            print(f"{status} {code} {name}: {count}个客户")
        print("-" * 60)
        
        # 检查是否所有行业都满足要求
        min_count = min(industry_stats.values())
        if min_count >= 256:
            print("✓ 所有行业均满足孤立森林算法要求（≥256个样本）")
        else:
            print(f"⚠ 警告：有行业样本不足256个（最小:{min_count}）")
            print("  建议重新生成或增加客户数量")
    
    except Exception as e:
        print(f"统计行业分布时出错: {e}")
    
    print()
    print("=" * 60)
    print("下一步：运行异常检测测试")
    print("命令：python test_anomaly_detection.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
