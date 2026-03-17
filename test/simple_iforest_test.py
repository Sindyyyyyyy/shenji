#!/usr/bin/env python3
"""
简化的Isolation Forest测试
"""

import numpy as np
from sklearn.ensemble import IsolationForest

def test_simple_anomaly():
    """测试简单的异常检测"""
    print("测试Isolation Forest基本功能")

    # 创建明显异常的数据
    np.random.seed(42)

    # 正常数据: 10个样本
    normal_data = np.random.uniform(0, 1, (10, 2))

    # 异常数据: 1个样本，明显偏离
    anomaly_data = np.array([[10.0, 10.0]])  # 明显异常

    # 合并数据
    all_data = np.vstack([normal_data, anomaly_data])

    print(f"数据形状: {all_data.shape}")
    print(f"正常数据范围: [{normal_data.min():.2f}, {normal_data.max():.2f}]")
    print(f"异常数据: {anomaly_data[0]}")

    # 测试Isolation Forest
    clf = IsolationForest(contamination=0.1, random_state=42)
    clf.fit(all_data)

    scores = clf.decision_function(all_data)
    predictions = clf.predict(all_data)

    print("\n结果:")
    print(f"异常得分范围: [{scores.min():.3f}, {scores.max():.3f}]")
    print(f"预测结果: {predictions}")
    print(f"异常数量: {np.sum(predictions == -1)}")

    # 检查是否检测到异常（最后一个样本）
    if predictions[-1] == -1:
        print("✅ 成功检测到明显异常")
    else:
        print("❌ 未检测到明显异常")

if __name__ == "__main__":
    test_simple_anomaly()
