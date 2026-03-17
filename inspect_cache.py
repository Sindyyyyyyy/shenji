#!/usr/bin/env python3
"""检查缓存文件内容"""
import pickle

cache = pickle.load(open('anomaly_detection_cache.pkl', 'rb'))

print("===== 缓存文件内容 =====")
print(f"缓存键: {list(cache.keys())}")
print(f"\nall_results数量: {len(cache.get('all_results', []))}")
print(f"significant_anomalies数量: {len(cache.get('significant_anomalies', []))}")
print(f"customer_ids数量: {len(cache.get('customer_ids', []))}")

if 'processing_result' in cache:
    pr = cache['processing_result']
    print(f"\nprocessing_result:")
    print(f"  success: {pr.success}")
    print(f"  processed_customers: {pr.processed_customers}")
    print(f"  anomalies_found: {pr.anomalies_found}")
    print(f"  processing_time: {pr.processing_time:.2f}s")

# 检查行业分布
if 'all_results' in cache:
    from collections import Counter
    # 尝试从结果中统计每个客户的行业
    # 但all_results只有customer_id，没有行业信息
    customer_ids = [r.customer_id for r in cache['all_results']]
    print(f"\n检测到的唯一客户数: {len(set(customer_ids))}")
    print(f"前10个客户ID: {list(set(customer_ids))[:10]}")
