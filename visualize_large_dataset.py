#!/usr/bin/env python3
"""
大规模数据集可视化工具
展示客户特征分布和异常模式
"""

import sys
import os
import json
import numpy as np
import pandas as pd

# 设置matplotlib后端为Agg（非交互式，避免tkinter多线程问题）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 添加异常检测模块到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anomaly_detection_engine'))

from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig


class DatasetVisualizer:
    """数据集可视化器"""

    def __init__(self, dataset_dir: str = 'anomaly_detection_engine/mock_data/large_test'):
        """
        初始化可视化器

        Args:
            dataset_dir: 数据集目录
        """
        self.dataset_dir = dataset_dir
        self.stats_file = os.path.join(dataset_dir, 'dataset_stats.json')
        self.customers_data = []
        self.anomaly_data = []
        self.normal_data = []

        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        # 加载数据
        self._load_dataset()

    def _load_dataset(self):
        """加载数据集"""
        print(f"加载数据集: {self.dataset_dir}")

        # 加载统计信息
        if os.path.exists(self.stats_file):
            with open(self.stats_file, 'r', encoding='utf-8') as f:
                self.stats = json.load(f)
        else:
            print("警告: 未找到统计文件")
            self.stats = {}

        # 扫描客户数据
        for customer_dir in os.listdir(self.dataset_dir):
            if not customer_dir.startswith(('NORMAL', 'ANOMALY')):
                continue

            profile_path = os.path.join(self.dataset_dir, customer_dir, '202401', '用户档案.csv')
            if os.path.exists(profile_path):
                try:
                    df = pd.read_csv(profile_path, encoding='utf-8')
                    if len(df) > 0:
                        row = df.iloc[0].to_dict()
                        row['customer_id'] = customer_dir
                        self.customers_data.append(row)

                        # 分类存储
                        is_anomaly = row.get('_is_anomaly', False)
                        if is_anomaly:
                            self.anomaly_data.append(row)
                        else:
                            self.normal_data.append(row)

                except Exception as e:
                    print(f"读取 {profile_path} 失败: {e}")

        print(f"成功加载 {len(self.customers_data)} 个客户数据")
        print(f"正常客户: {len(self.normal_data)}")
        print(f"异常客户: {len(self.anomaly_data)}")

    def show_dataset_overview(self):
        """显示数据集概览"""
        print("\n" + "="*60)
        print("数据集概览")
        print("="*60)

        if self.stats:
            print(f"总客户数: {self.stats.get('total_customers', 0)}")
            print(f"正常客户: {self.stats.get('normal_customers', 0)}")
            print(f"异常客户: {self.stats.get('anomalous_customers', 0)}")

            print("\n产业分布:")
            industry_dist = self.stats.get('industry_distribution', {})
            for industry, count in industry_dist.items():
                print(f"{industry:20s} | {count:4d} 个客户")

            print("\n异常分布:")
            anomaly_dist = self.stats.get('anomaly_distribution', {})
            for anomaly_type, count in anomaly_dist.items():
                if anomaly_type != 'normal':
                    print(f"{anomaly_type:20s} | {count:4d} 个客户")

    def plot_industry_distribution(self):
        """绘制产业分布图"""
        if not self.stats:
            print("无统计数据")
            return

        industry_dist = self.stats.get('industry_distribution', {})
        if not industry_dist:
            print("无产业分布数据")
            return

        # 使用matplotlib
        plt.figure(figsize=(10, 6))
        industries = list(industry_dist.keys())
        counts = list(industry_dist.values())

        bars = plt.bar(industries, counts, color='skyblue', alpha=0.7)
        plt.title('客户产业分布', fontsize=14, fontweight='bold')
        plt.xlabel('产业类型', fontsize=12)
        plt.ylabel('客户数量', fontsize=12)
        plt.xticks(rotation=45, ha='right')

        # 添加数值标签
        for bar, count in zip(bars, counts):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                    f'{count}', ha='center', va='bottom', fontweight='bold')

        plt.tight_layout()
        plt.savefig('industry_distribution.png', dpi=300, bbox_inches='tight')
        plt.show()
        plt.close('all')

    def plot_consumption_distribution(self):
        """绘制用电量分布图"""
        if not self.customers_data:
            print("无客户数据")
            return

        # 提取用电量数据
        normal_consumption = [c.get('有功总电量', 0) for c in self.normal_data]
        anomaly_consumption = [c.get('有功总电量', 0) for c in self.anomaly_data]

        plt.figure(figsize=(12, 6))

        # 正常客户分布
        plt.subplot(1, 2, 1)
        plt.hist(normal_consumption, bins=50, alpha=0.7, color='blue', edgecolor='black')
        plt.title('正常客户用电量分布', fontsize=12, fontweight='bold')
        plt.xlabel('用电量 (kWh)')
        plt.ylabel('客户数量')
        plt.grid(True, alpha=0.3)

        # 异常客户分布
        plt.subplot(1, 2, 2)
        if anomaly_consumption:
            plt.hist(anomaly_consumption, bins=20, alpha=0.7, color='red', edgecolor='black')
            plt.title('异常客户用电量分布', fontsize=12, fontweight='bold')
            plt.xlabel('用电量 (kWh)')
            plt.ylabel('客户数量')
            plt.grid(True, alpha=0.3)

            # 标记异常值
            for i, consumption in enumerate(anomaly_consumption):
                if consumption > np.percentile(normal_consumption, 95):  # 高于正常客户的95分位数
                    plt.axvline(consumption, color='darkred', linestyle='--', alpha=0.7, linewidth=2)

        plt.tight_layout()
        plt.savefig('consumption_distribution.png', dpi=300, bbox_inches='tight')
        plt.show()
        plt.close('all')

        # 打印统计信息
        if normal_consumption:
            print("\n用电量统计:")
            print(f"正常客户 - 均值: {np.mean(normal_consumption):.0f}, 中位数: {np.median(normal_consumption):.0f}")
            print(f"正常客户 - 范围: {np.min(normal_consumption):.0f} - {np.max(normal_consumption):.0f}")

        if anomaly_consumption:
            print(f"异常客户 - 均值: {np.mean(anomaly_consumption):.0f}, 中位数: {np.median(anomaly_consumption):.0f}")
            print(f"异常客户 - 范围: {np.min(anomaly_consumption):.0f} - {np.max(anomaly_consumption):.0f}")

    def plot_anomaly_scatter(self):
        """绘制异常散点图"""
        if not self.customers_data:
            print("无客户数据")
            return

        # 准备数据
        plot_data = []
        for customer in self.customers_data:
            plot_data.append({
                'customer_id': customer.get('customer_id', ''),
                'consumption': customer.get('有功总电量', 0),
                'fee': customer.get('总电费', 0),
                'industry': customer.get('用电类别', '未知'),
                'is_anomaly': customer.get('_is_anomaly', False),
                'anomaly_type': customer.get('_anomaly_type', 'normal')
            })

        df = pd.DataFrame(plot_data)

        # 创建Plotly散点图
        fig = px.scatter(
            df,
            x='consumption',
            y='fee',
            color='is_anomaly',
            symbol='industry',
            hover_data=['customer_id', 'anomaly_type'],
            title='客户用电特征散点图',
            labels={
                'consumption': '用电量 (kWh)',
                'fee': '电费 (元)',
                'is_anomaly': '是否异常'
            }
        )

        # 更新颜色
        fig.update_traces(marker=dict(size=8))
        fig.update_layout(
            width=1000,
            height=600,
            legend_title_text='客户类型'
        )

        fig.write_html('anomaly_scatter.html')
        fig.show()
        plt.close('all')

    def plot_feature_correlations(self):
        """绘制特征相关性热力图"""
        if not self.customers_data:
            print("无客户数据")
            return

        # 提取数值特征
        features = ['有功总电量', '峰电量', '平电量', '谷电量', '总电费', '基本电费', '代购电费', '输配电费']

        feature_data = []
        for customer in self.customers_data[:500]:  # 只取前500个客户计算相关性
            row = []
            for feature in features:
                value = customer.get(feature, 0)
                row.append(value)
            feature_data.append(row)

        if not feature_data:
            print("无特征数据")
            return

        df = pd.DataFrame(feature_data, columns=features)

        # 计算相关性矩阵
        corr_matrix = df.corr()

        # 绘制热力图
        plt.figure(figsize=(10, 8))
        sns.heatmap(
            corr_matrix,
            annot=True,
            cmap='coolwarm',
            center=0,
            fmt='.2f',
            square=True,
            cbar_kws={'shrink': 0.8}
        )
        plt.title('特征相关性热力图', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()
        plt.savefig('feature_correlations.png', dpi=300, bbox_inches='tight')
        plt.show()
        plt.close('all')

    def plot_anomaly_types_distribution(self):
        """绘制异常类型分布图"""
        if not self.anomaly_data:
            print("无异常数据")
            return

        anomaly_types = {}
        for customer in self.anomaly_data:
            anomaly_type = customer.get('_anomaly_type', 'unknown')
            anomaly_types[anomaly_type] = anomaly_types.get(anomaly_type, 0) + 1

        if not anomaly_types:
            print("无异常类型数据")
            return

        plt.figure(figsize=(10, 6))
        types = list(anomaly_types.keys())
        counts = list(anomaly_types.values())

        bars = plt.bar(types, counts, color='coral', alpha=0.7, edgecolor='black')
        plt.title('异常类型分布', fontsize=14, fontweight='bold')
        plt.xlabel('异常类型', fontsize=12)
        plt.ylabel('客户数量', fontsize=12)
        plt.xticks(rotation=45, ha='right')

        # 添加数值标签
        for bar, count in zip(bars, counts):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f'{count}', ha='center', va='bottom', fontweight='bold')

        plt.tight_layout()
        plt.savefig('anomaly_types_distribution.png', dpi=300, bbox_inches='tight')
        plt.show()
        plt.close('all')

    def create_comprehensive_report(self):
        """创建综合可视化报告"""
        print("\n生成综合可视化报告...")

        # 1. 数据集概览
        self.show_dataset_overview()

        # 2. 产业分布
        print("\n生成产业分布图...")
        self.plot_industry_distribution()

        # 3. 用电量分布
        print("生成用电量分布图...")
        self.plot_consumption_distribution()

        # 4. 异常散点图
        print("生成异常散点图...")
        self.plot_anomaly_scatter()

        # 5. 特征相关性
        print("生成特征相关性热力图...")
        self.plot_feature_correlations()

        # 6. 异常类型分布
        print("生成异常类型分布图...")
        self.plot_anomaly_types_distribution()

        print("\n可视化报告生成完成!")
        print("生成的图表文件:")
        print("- industry_distribution.png: 产业分布图")
        print("- consumption_distribution.png: 用电量分布图")
        print("- anomaly_scatter.html: 异常散点图 (交互式)")
        print("- feature_correlations.png: 特征相关性热力图")
        print("- anomaly_types_distribution.png: 异常类型分布图")


def main():
    """主函数"""
    print("大规模数据集可视化工具")
    print("="*60)

    # 检查数据集是否存在
    dataset_dir = 'anomaly_detection_engine/mock_data/large_test'
    if not os.path.exists(dataset_dir):
        print(f"错误: 数据集目录不存在: {dataset_dir}")
        print("请先运行 create_large_test_dataset.py 生成数据集")
        return

    # 创建可视化器
    visualizer = DatasetVisualizer(dataset_dir)

    # 生成综合报告
    visualizer.create_comprehensive_report()


if __name__ == "__main__":
    main()
