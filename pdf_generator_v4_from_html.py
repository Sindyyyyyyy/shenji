#!/usr/bin/env python3
"""
PDF报告生成器 V4 - 基于HTML报告逻辑重构版
==================================================
设计理念：
1. 100%复用 comprehensive_visualizer.py 中已验证正确的逻辑和数据
2. 不参考旧版PDF生成器的任何代码
3. 使用matplotlib渲染静态图表
4. 精心控制每页布局，确保专业排版

文件结构：
- 封面页
- 目录页
- 第一章：执行摘要（行业统计表）
- 第二章：分行业分析（每行业1页，3图）
- 第三章：跨行业对比（2图）
- 第四章：行业诊断详情（行业标题页 + 客户诊断卡片）
"""

import os
import numpy as np
import pandas as pd

# 设置matplotlib后端为Agg（非交互式，避免tkinter多线程问题）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.gridspec import GridSpec
from datetime import datetime
from comprehensive_visualizer import ComprehensiveVisualizer

# 中文字体配置 - 将支持更多符号的字体放在前面
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'FangSong', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.unicode_minus'] = False

class PDFGeneratorV4:
    """全新PDF生成器 - 基于HTML报告逻辑"""
    
    def __init__(self, visualizer: ComprehensiveVisualizer):
        """
        初始化PDF生成器
        
        Args:
            visualizer: ComprehensiveVisualizer实例（已运行检测）
        """
        self.viz = visualizer
        
        # 莫兰迪配色（与HTML一致）
        self.colors = {
            'sage': '#B4BDB0', 'rose': '#D6A6A6', 'slate': '#9BA5B1', 
            'sand': '#D9C5B2', 'clay': '#A89081', 'bg': '#F2F0EB', 
            'text': '#5B5B5B', 'emerald': '#A3B18A'
        }
        self.color_sequence = [
            self.colors['slate'], self.colors['rose'], self.colors['sage'],
            self.colors['sand'], self.colors['clay'], self.colors['emerald']
        ]
        
        # 使用HTML报告的正确数据
        self.industry_groups = self.viz._group_by_industry()
        
        # 计算统计数据（与HTML一致）
        self.total_customers = sum(g['total_customers'] for g in self.industry_groups.values())
        self.anomaly_count = sum(g['anomaly_count'] for g in self.industry_groups.values())
        self.high_risk_count = sum(g['high_risk_count'] for g in self.industry_groups.values())
        
        self.anomaly_rate = (self.anomaly_count / self.total_customers * 100) if self.total_customers > 0 else 0
        self.high_risk_rate = (self.high_risk_count / self.anomaly_count * 100) if self.anomaly_count > 0 else 0
        
        print(f"✅ PDF生成器初始化完成")
        print(f"   检测样本: {self.total_customers} 户")
        print(f"   异常客户: {self.anomaly_count} 户")
        print(f"   行业数量: {len(self.industry_groups)} 个")
    
    def _create_cover_page(self, fig):
        """封面页"""
        ax = fig.add_subplot(111)
        ax.axis('off')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        
        # 标题
        ax.text(0.5, 0.7, '电费审计异常检测', 
                ha='center', va='center', fontsize=36, fontweight='bold', color=self.colors['text'])
        ax.text(0.5, 0.63, '分行业深度诊断报告', 
                ha='center', va='center', fontsize=30, fontweight='bold', color=self.colors['slate'])
        ax.text(0.5, 0.58, '（V7.0 基于HTML逻辑）', 
                ha='center', va='center', fontsize=14, color=self.colors['clay'])
        
        # 统计信息框
        if self.viz.selected_industries:
            filter_hint = f"检测范围：{len(self.viz.selected_industries)} 个行业"
        else:
            filter_hint = f"检测范围：全量检测 ({len(self.industry_groups)} 个行业)"
        
        info_text = f"""
{filter_hint}

检测样本总数：{self.total_customers} 户
识别显著异常：{self.anomaly_count} 户
高风险客户：{self.high_risk_count} 户
异常检出率：{self.anomaly_rate:.1f}%

生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M')}
报告格式：A4纵向，分行业5章架构
        """
        
        ax.text(0.5, 0.35, info_text.strip(), 
                ha='center', va='center', fontsize=12, color=self.colors['text'],
                bbox=dict(boxstyle='round,pad=1.5', facecolor=self.colors['bg'], 
                         edgecolor=self.colors['slate'], linewidth=2))
    
    def _create_chapter1_summary(self, fig):
        """第一章：执行摘要"""
        # 标题
        fig.text(0.5, 0.96, '第一章  执行摘要', 
                ha='center', va='top', fontsize=18, fontweight='bold', color=self.colors['text'])
        
        gs = GridSpec(3, 4, figure=fig, height_ratios=[0.15, 0.05, 0.75], 
                     hspace=0.3, wspace=0.3, left=0.08, right=0.92, top=0.90, bottom=0.08)
        
        # 顶部统计卡片
        stats = [
            ('检测样本总数', self.total_customers, '户', self.colors['slate']),
            ('识别显著异常', self.anomaly_count, '户', self.colors['rose']),
            ('高风险异常', self.high_risk_count, '户', '#F59E0B'),
            ('异常检出率', f'{self.anomaly_rate:.1f}', '%', self.colors['emerald'])
        ]
        
        for i, (label, value, unit, color) in enumerate(stats):
            ax = fig.add_subplot(gs[0, i])
            ax.axis('off')
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            
            # 绘制卡片背景
            rect = mpatches.FancyBboxPatch((0.05, 0.1), 0.9, 0.8, 
                                          boxstyle="round,pad=0.05", 
                                          facecolor='white', edgecolor=self.colors['slate'], 
                                          linewidth=1.5)
            ax.add_patch(rect)
            
            # 标签
            ax.text(0.5, 0.75, label, ha='center', va='center', 
                   fontsize=8, color=color, fontweight='bold')
            # 数值
            ax.text(0.5, 0.4, str(value), ha='center', va='center', 
                   fontsize=20, color=color, fontweight='bold')
            # 单位
            ax.text(0.85, 0.25, unit, ha='center', va='center', 
                   fontsize=9, color=color)
        
        # 行业统计表
        ax_table = fig.add_subplot(gs[2, :])
        ax_table.axis('off')
        ax_table.text(0.5, 0.98, '行业分布统计表', ha='center', va='top', 
                     fontsize=14, fontweight='bold', transform=ax_table.transAxes)
        
        # 生成表格数据（与HTML一致）
        table_data = []
        for ind_name, data in self.industry_groups.items():
            total = data['total_customers']
            anomaly = data['anomaly_count']
            rate = (anomaly / total * 100) if total > 0 else 0
            table_data.append([ind_name, total, anomaly, f'{rate:.1f}%'])
        
        # 创建表格
        table = ax_table.table(
            cellText=table_data,
            colLabels=['行业名称', '客户总数', '异常客户数', '异常率'],
            cellLoc='center',
            loc='center',
            colWidths=[0.4, 0.2, 0.2, 0.2]
        )
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 2.5)
        
        # 美化表头
        for i in range(4):
            cell = table[(0, i)]
            cell.set_facecolor(self.colors['bg'])
            cell.set_text_props(weight='bold', color=self.colors['text'])
            cell.set_edgecolor(self.colors['slate'])
        
        # 美化数据行
        for i in range(1, len(table_data) + 1):
            for j in range(4):
                cell = table[(i, j)]
                cell.set_edgecolor('#E2E8F0')
                if j == 2:  # 异常客户数列用红色
                    cell.set_text_props(color=self.colors['rose'], weight='bold')
                elif j == 3:  # 异常率列用绿色
                    cell.set_text_props(color=self.colors['emerald'], weight='bold')
    
    def _create_chapter2_industry_page(self, fig, industry_name, industry_data):
        """第二章：分行业分析（每行业一页）"""
        fig.text(0.5, 0.97, f'第二章  {industry_name}行业分析', 
                ha='center', va='top', fontsize=16, fontweight='bold', color=self.colors['text'])
        
        gs = GridSpec(3, 1, figure=fig, height_ratios=[0.28, 0.28, 0.35], 
                     hspace=0.4, left=0.1, right=0.9, top=0.92, bottom=0.08)
        
        # 1. 置信度分布散点图
        ax1 = fig.add_subplot(gs[0])
        ax1.set_title('异常得分与置信度分布', fontsize=12, pad=10, fontweight='bold')
        
        # 获取所有客户数据
        all_scores = [r.anomaly_score for r in industry_data['customers']]
        all_confs = [r.confidence for r in industry_data['customers']]
        
        # 获取异常客户数据
        anomaly_ids = {r.customer_id for r in industry_data['anomalies']}
        anom_scores = [r.anomaly_score for r in industry_data['anomalies']]
        anom_confs = [r.confidence for r in industry_data['anomalies']]
        
        # 绘制正常客户（灰色小点）
        ax1.scatter(all_confs, all_scores, c=self.colors['slate'], 
                   alpha=0.3, s=30, label='正常客户', edgecolors='none')
        
        # 绘制异常客户（粉色大点）
        ax1.scatter(anom_confs, anom_scores, c=self.colors['rose'], 
                   s=100, label=f'异常客户 ({len(anom_scores)}个)', 
                   edgecolors='white', linewidths=1.5, zorder=5)
        
        ax1.set_xlabel('置信度', fontsize=10)
        ax1.set_ylabel('异常得分', fontsize=10)
        ax1.legend(fontsize=9, loc='upper right')
        ax1.grid(True, alpha=0.2, linestyle='--')
        
        # 2. 典型负荷曲线
        ax2 = fig.add_subplot(gs[1])
        ax2.set_title('典型年度负荷曲线', fontsize=12, pad=10, fontweight='bold')
        
        # 获取该行业所有客户的月度数据
        industry_customer_ids = [r.customer_id for r in industry_data['customers']]
        industry_df = self.viz.raw_df[self.viz.raw_df['customer_id'].isin(industry_customer_ids)]
        
        if not industry_df.empty:
            # 计算月度统计
            monthly_stats = industry_df.groupby('month')['有功总电量'].agg([
                'mean',
                lambda x: x.quantile(0.25),
                lambda x: x.quantile(0.75)
            ]).reset_index()
            monthly_stats.columns = ['month', 'mean', 'q25', 'q75']
            
            # 绘制波动范围（阴影）
            ax2.fill_between(monthly_stats['month'], monthly_stats['q25'], monthly_stats['q75'],
                           color=self.colors['slate'], alpha=0.15, label='P25-P75范围')
            
            # 绘制平均曲线
            ax2.plot(monthly_stats['month'], monthly_stats['mean'], 
                    color=self.colors['slate'], linewidth=2.5, 
                    marker='o', markersize=5, label='行业平均')
            
            ax2.set_xlabel('月份', fontsize=10)
            ax2.set_ylabel('电量 (kWh)', fontsize=10)
            ax2.legend(fontsize=9, loc='upper right')
            ax2.grid(True, alpha=0.2, linestyle='--')
            plt.setp(ax2.get_xticklabels(), rotation=45, ha='right')
        
        # 3. 行业特点描述
        ax3 = fig.add_subplot(gs[2])
        ax3.axis('off')
        ax3.set_xlim(0, 1)
        ax3.set_ylim(0, 1)
        
        # 获取行业特点（复用HTML逻辑）
        characteristics = self.viz._get_industry_characteristics(industry_name)
        
        # 绘制特点文本框
        import textwrap
        wrapped_text = '\n'.join(textwrap.wrap(characteristics, width=70))
        
        ax3.text(0.5, 0.5, f'【行业特点】\n\n{wrapped_text}', 
                ha='center', va='center', fontsize=10, color=self.colors['text'],
                bbox=dict(boxstyle='round,pad=1.0', facecolor='#FFF8E1', 
                         edgecolor=self.colors['sand'], linewidth=1.5),
                linespacing=1.5)
    
    def _create_chapter3_comparison(self, fig):
        """第三章：跨行业对比分析"""
        fig.text(0.5, 0.97, '第三章  跨行业对比分析', 
                ha='center', va='top', fontsize=16, fontweight='bold', color=self.colors['text'])
        
        gs = GridSpec(2, 1, figure=fig, height_ratios=[0.45, 0.45], 
                     hspace=0.35, left=0.1, right=0.9, top=0.92, bottom=0.08)
        
        # 1. 异常率对比柱状图
        ax1 = fig.add_subplot(gs[0])
        ax1.set_title('各行业异常检出率对比', fontsize=12, pad=10, fontweight='bold')
        
        ind_names = list(self.industry_groups.keys())
        ind_rates = [(g['anomaly_count']/g['total_customers']*100) if g['total_customers']>0 else 0 
                    for g in self.industry_groups.values()]
        
        # 排序
        sorted_data = sorted(zip(ind_names, ind_rates), key=lambda x: x[1], reverse=True)
        ind_names = [x[0] for x in sorted_data]
        ind_rates = [x[1] for x in sorted_data]
        
        colors = [self.color_sequence[i % len(self.color_sequence)] for i in range(len(ind_names))]
        
        bars = ax1.bar(ind_names, ind_rates, color=colors, edgecolor='white', linewidth=1.5)
        
        # 在柱子上显示数值
        for bar, rate in zip(bars, ind_rates):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{rate:.1f}%', ha='center', va='bottom', fontsize=9, fontweight='bold')
        
        ax1.set_ylabel('异常率 (%)', fontsize=10)
        ax1.grid(True, axis='y', alpha=0.2, linestyle='--')
        plt.setp(ax1.get_xticklabels(), rotation=45, ha='right')
        
        # 2. 负荷曲线叠加
        ax2 = fig.add_subplot(gs[1])
        ax2.set_title('各行业负荷曲线对比', fontsize=12, pad=10, fontweight='bold')
        
        for i, (ind_name, data) in enumerate(self.industry_groups.items()):
            ids = [r.customer_id for r in data['customers']]
            df = self.viz.raw_df[self.viz.raw_df['customer_id'].isin(ids)]
            
            if not df.empty:
                monthly_avg = df.groupby('month')['有功总电量'].mean()
                ax2.plot(monthly_avg.index, monthly_avg.values, 
                        label=ind_name, 
                        color=self.color_sequence[i % len(self.color_sequence)],
                        linewidth=2, marker='o', markersize=4)
        
        ax2.set_xlabel('月份', fontsize=10)
        ax2.set_ylabel('平均电量 (kWh)', fontsize=10)
        ax2.legend(fontsize=8, ncol=2, loc='upper right')
        ax2.grid(True, alpha=0.2, linestyle='--')
        plt.setp(ax2.get_xticklabels(), rotation=45, ha='right')
    
    def _create_chapter4_industry_title(self, fig, industry_name, industry_data):
        """第四章：行业诊断详情标题页"""
        ax = fig.add_subplot(111)
        ax.axis('off')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        
        # 行业标题
        ax.text(0.5, 0.7, f'{industry_name}行业', 
                ha='center', va='center', fontsize=28, fontweight='bold', color=self.colors['text'])
        
        # 行业特点
        characteristics = self.viz._get_industry_characteristics(industry_name)
        import textwrap
        wrapped_text = '\n'.join(textwrap.wrap(characteristics, width=60))
        
        ax.text(0.5, 0.5, f'【行业特点】\n\n{wrapped_text}', 
                ha='center', va='center', fontsize=11, color=self.colors['text'],
                bbox=dict(boxstyle='round,pad=1.2', facecolor='white', 
                         edgecolor=self.colors['slate'], linewidth=2),
                linespacing=1.6)
        
        # 统计卡片
        total = industry_data['total_customers']
        anomaly = industry_data['anomaly_count']
        high_risk = industry_data['high_risk_count']
        rate = (anomaly / total * 100) if total > 0 else 0
        
        stats_text = f"""
客户总数：{total} 户    异常客户：{anomaly} 户    高风险：{high_risk} 户    异常率：{rate:.1f}%
        """
        
        ax.text(0.5, 0.25, stats_text.strip(), 
                ha='center', va='center', fontsize=12, color=self.colors['text'],
                bbox=dict(boxstyle='round,pad=0.8', facecolor=self.colors['bg'], 
                         edgecolor=self.colors['slate'], linewidth=1.5))
    
    def _calculate_customer_features(self, cust_df):
        """计算客户的8维特征值"""
        return {
            '年度平均负荷': cust_df['有功总电量'].mean(),
            '用电波动率': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
            '环比变化强度': abs(cust_df['有功总电量'].diff()).mean() / (cust_df['有功总电量'].mean() + 1e-6),
            '季节性指数': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
            '峰电占比(%)': cust_df['峰电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6) * 100,
            '谷电占比(%)': cust_df['谷电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6) * 100,
            '平均单价': cust_df['总电费'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
            '基本电费占比(%)': cust_df['基本电费'].sum() / (cust_df['总电费'].sum() + 1e-6) * 100
        }
    
    def _calculate_industry_reference(self, industry_name):
        """计算行业参考值（同类平均）"""
        industry_customer_ids = self.viz._get_industry_customers(industry_name)
        cat_df = self.viz.raw_df[self.viz.raw_df['customer_id'].isin(industry_customer_ids)]
        cat_by_customer = cat_df.groupby('customer_id')
        
        return {
            '年度平均负荷': cat_df.groupby('customer_id')['有功总电量'].mean().mean(),
            '用电波动率': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6)).mean(),
            '环比变化强度': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: abs(x.diff()).mean() / (x.mean() + 1e-6)).mean(),
            '季节性指数': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6)).mean(),
            '峰电占比(%)': (cat_by_customer['峰电量'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean() * 100,
            '谷电占比(%)': (cat_by_customer['谷电量'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean() * 100,
            '平均单价': (cat_by_customer['总电费'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean(),
            '基本电费占比(%)': (cat_by_customer['基本电费'].sum() / (cat_by_customer['总电费'].sum() + 1e-6)).mean() * 100
        }
    
    def _draw_radar_chart(self, ax, current_values, reference_values, categories):
        """绘制8维特征对比雷达图"""
        # 计算角度
        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        angles += angles[:1]  # 闭合
        
        # 计算偏离比例
        current_ratios = [current_values[k] / (reference_values[k] + 1e-6) 
                         for k in categories]
        current_ratios += current_ratios[:1]  # 闭合
        
        # 绘制参考基准（虚线圆）
        ax.plot(angles, [1.0] * len(angles), 
               'o-', linewidth=2, color='#94A3B8', 
               linestyle='--', label='同类基准', markersize=4)
        ax.fill(angles, [1.0] * len(angles), 
               alpha=0.1, color='#94A3B8')
        
        # 绘制当前客户（实线）
        ax.plot(angles, current_ratios, 
               'o-', linewidth=3, color='#D6A6A6', 
               label='当前客户', markersize=6)
        ax.fill(angles, current_ratios, 
               alpha=0.25, color='#D6A6A6')
        
        # 设置刻度标签
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, fontsize=7)
        ax.set_ylim(0, max(2.0, max(current_ratios) * 1.1))
        
        # 美化
        ax.legend(loc='upper right', fontsize=8, framealpha=0.9)
        ax.grid(True, linestyle='--', alpha=0.3)
        ax.set_facecolor('#FAFAFA')
    
    def _draw_feature_table(self, ax, current_values, reference_values, categories):
        """绘制特征对比表"""
        ax.axis('off')
        
        # 构建表格数据
        table_data = []
        for feat_name in categories:
            cur_val = current_values[feat_name]
            ref_val = reference_values[feat_name]
            deviation = abs(cur_val - ref_val) / (ref_val + 1e-6) * 100
            status = '⚠️异常' if deviation > 20 else '✅正常'
            
            table_data.append([
                feat_name,
                f'{cur_val:.2f}',
                f'{ref_val:.2f}',
                f'{deviation:.1f}%',
                status
            ])
        
        # 创建表格
        table = ax.table(
            cellText=table_data,
            colLabels=['特征', '当前值', '均值', '偏离度', '判定'],
            cellLoc='center',
            loc='center',
            colWidths=[0.30, 0.15, 0.15, 0.15, 0.25]
        )
        
        # 美化表格
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        table.scale(1, 2.0)
        
        # 表头美化
        for i in range(5):
            cell = table[(0, i)]
            cell.set_facecolor('#F2F0EB')
            cell.set_text_props(weight='bold', color='#5B5B5B')
            cell.set_edgecolor('#9BA5B1')
        
        # 数据行美化
        for i in range(1, len(table_data) + 1):
            for j in range(5):
                cell = table[(i, j)]
                cell.set_edgecolor('#E2E8F0')
                if j == 3:  # 偏离度列
                    deviation_val = float(table_data[i-1][3].rstrip('%'))
                    if deviation_val > 20:
                        cell.set_text_props(color='#DC2626', weight='bold')
                elif j == 4:  # 判定列
                    if '异常' in table_data[i-1][4]:
                        cell.set_text_props(color='#DC2626', weight='bold')
                    else:
                        cell.set_text_props(color='#16A34A', weight='bold')
    
    def _draw_load_curve(self, ax, customer_df, industry_df):
        """绘制年度负荷曲线对比（含P25-P75范围）"""
        # 计算同行业统计
        monthly_stats = industry_df.groupby('month')['有功总电量'].agg([
            'mean',
            lambda x: x.quantile(0.25),
            lambda x: x.quantile(0.75)
        ]).reset_index()
        monthly_stats.columns = ['month', 'mean', 'q25', 'q75']
        
        # 绘制波动范围（阴影）
        ax.fill_between(monthly_stats['month'], 
                        monthly_stats['q25'], 
                        monthly_stats['q75'],
                        color='#94A3B8', alpha=0.15, label='P25-P75范围')
        
        # 绘制同类平均（虚线）
        ax.plot(monthly_stats['month'], monthly_stats['mean'], 
               '--', color='#94A3B8', linewidth=2, label='同类平均', marker='s', markersize=4)
        
        # 绘制当前客户（实线）
        ax.plot(customer_df['month'], customer_df['有功总电量'], 
               '-', color='#D6A6A6', linewidth=3, label='当前客户', 
               marker='o', markersize=6, markerfacecolor='white', markeredgewidth=2)
        
        # 美化
        ax.set_xlabel('月份', fontsize=9)
        ax.set_ylabel('电量 (kWh)', fontsize=9)
        ax.legend(loc='upper right', fontsize=8, framealpha=0.9)
        ax.grid(True, alpha=0.2, linestyle='--')
        ax.set_facecolor('#FAFAFA')
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=8)
    
    def _create_chapter4_customer_diagnosis(self, fig, anomaly_result, industry_name):
        """第四章：客户诊断详情页（完整布局）"""
        customer_id = anomaly_result.customer_id
        cust_df = self.viz.raw_df[self.viz.raw_df['customer_id'] == customer_id].sort_values('month')
        
        if cust_df.empty:
            return
        
        # 计算特征值
        categories = ['年度平均负荷', '用电波动率', '环比变化强度', '季节性指数', 
                     '峰电占比(%)', '谷电占比(%)', '平均单价', '基本电费占比(%)']
        current_values = self._calculate_customer_features(cust_df)
        reference_values = self._calculate_industry_reference(industry_name)
        
        # 生成智能诊断文字（关键！复用HTML逻辑）
        diagnosis_text = self.viz._generate_smart_explanation(current_values, reference_values, industry_name)
        
        # 页面布局
        gs = GridSpec(4, 2, figure=fig, 
                     height_ratios=[0.08, 0.28, 0.22, 0.35],
                     hspace=0.35, wspace=0.35,
                     left=0.08, right=0.92, top=0.94, bottom=0.06)
        
        # 1. 客户标题栏（横跨2列）
        ax_title = fig.add_subplot(gs[0, :])
        ax_title.axis('off')
        ax_title.set_xlim(0, 1)
        ax_title.set_ylim(0, 1)
        
        title_text = f'{customer_id} | {industry_name} | 异常得分: {anomaly_result.anomaly_score:.3f}'
        ax_title.text(0.5, 0.5, title_text,
                     ha='center', va='center', fontsize=11, fontweight='bold',
                     bbox=dict(boxstyle='round,pad=0.5', facecolor='#F2F0EB', 
                              edgecolor='#9BA5B1', linewidth=1.5))
        
        # 2. 特征对比表（左列）
        ax_table = fig.add_subplot(gs[1, 0])
        self._draw_feature_table(ax_table, current_values, reference_values, categories)
        
        # 3. 雷达图（右列）
        ax_radar = fig.add_subplot(gs[1, 1], projection='polar')
        self._draw_radar_chart(ax_radar, current_values, reference_values, categories)
        
        # 4. 智能诊断文字（横跨2列，关键！）
        ax_text = fig.add_subplot(gs[2, :])
        ax_text.axis('off')
        ax_text.set_xlim(0, 1)
        ax_text.set_ylim(0, 1)
        
        # 文字换行处理
        import textwrap
        wrapped_lines = []
        for line in diagnosis_text.split('<br>'):
            # 移除HTML标签
            line = line.replace('<b>', '').replace('</b>', '').replace('：', ':')
            if line.strip():
                wrapped_lines.extend(textwrap.wrap(line.strip(), width=90))
        
        wrapped_text = '\n'.join(wrapped_lines)
        
        ax_text.text(0.02, 0.98, wrapped_text,
                    ha='left', va='top', fontsize=8, 
                    bbox=dict(boxstyle='round,pad=0.8', facecolor='#FFF8E1', 
                             edgecolor='#D9C5B2', linewidth=1.5),
                    linespacing=1.6, wrap=True, color='#5B5B5B')
        
        # 5. 负荷曲线对比（横跨2列）
        ax_curve = fig.add_subplot(gs[3, :])
        industry_customer_ids = self.viz._get_industry_customers(industry_name)
        industry_df = self.viz.raw_df[self.viz.raw_df['customer_id'].isin(industry_customer_ids)]
        self._draw_load_curve(ax_curve, cust_df, industry_df)
    
    def _create_toc_pages(self, pdf, toc_data):
        """生成动态目录页（支持多页）"""
        items_per_page = 45  # 每页最多45项
        total_items = len(toc_data)
        total_pages = (total_items + items_per_page - 1) // items_per_page
        
        for page_idx in range(total_pages):
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            ax = fig.add_subplot(111)
            ax.axis('off')
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            
            # 标题
            if page_idx == 0:
                ax.text(0.5, 0.95, '目 录', 
                       ha='center', va='top', fontsize=24, fontweight='bold')
            else:
                ax.text(0.5, 0.95, f'目 录（续{page_idx}）', 
                       ha='center', va='top', fontsize=24, fontweight='bold')
            
            # 动态生成目录项
            y_pos = 0.88
            line_height = 0.019
            
            start_idx = page_idx * items_per_page
            end_idx = min(start_idx + items_per_page, total_items)
            
            for title, page_num in toc_data[start_idx:end_idx]:
                # 根据缩进判断层级
                if title.startswith('    '):  # 三级标题（客户ID）
                    indent = 0.20
                    font_size = 7
                    title = title.strip()
                elif title.startswith('  '):  # 二级标题
                    indent = 0.15
                    font_size = 8
                    title = title.strip()
                else:  # 一级标题
                    indent = 0.10
                    font_size = 9
                
                # 绘制标题和页码
                ax.text(indent, y_pos, title, 
                       ha='left', va='top', fontsize=font_size)
                ax.text(0.90, y_pos, f'{page_num}', 
                       ha='right', va='top', fontsize=font_size)
                
                # 绘制虚线连接（根据字体大小调整起点位置）
                # 使用更准确的文字宽度估算：中文字符宽度约为 font_size/150 (数据坐标系)
                text_width = len(title) * (font_size / 150.0)
                dot_start = indent + text_width + 0.01  # 文字结束位置 + 小间隙
                dot_end = 0.88  # 页码前留一点空隙
                
                # 只有当有足够空间时才画虚线
                if dot_start < dot_end:
                    ax.plot([dot_start, dot_end], [y_pos, y_pos], 
                           'k:', linewidth=0.5, alpha=0.3)
                
                y_pos -= line_height
            
            # 页脚页码
            if total_pages > 1:
                ax.text(0.5, 0.02, f'目录第{page_idx+1}页/共{total_pages}页', 
                       ha='center', va='bottom', fontsize=8, color='gray')
            
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
    
    def generate_pdf(self, output_path=None):
        """生成完整PDF报告"""
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = f'电费审计分行业报告_V4_完整版_{timestamp}.pdf'
        
        # 第一步：生成临时PDF（目录在最后）
        temp_output = output_path.replace('.pdf', '_temp.pdf')
        
        print(f"\n🎨 开始生成完整PDF报告...")
        print(f"   预计页数: 约{2 + len(self.industry_groups) + 1 + self.anomaly_count + 15}页")
        print(f"   输出路径: {output_path}")
        
        toc_data = []  # 收集目录数据
        current_page = 1
        
        with PdfPages(temp_output) as pdf:
            # 1. 封面页
            print(f"   [1/5] 生成封面页...")
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            self._create_cover_page(fig)
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            current_page += 1
            
            # 预估目录项数：章节标题 + 行业标题 + 客户ID
            # 第一章：1项
            # 第二章：1项 + N个行业 = 1 + len(industry_groups)
            # 第三章：1项
            # 第四章：1项 + 行业标题(anomaly_count>0的行业数) + 客户ID(self.anomaly_count)
            estimated_toc_items = 4 + len(self.industry_groups) + \
                                 len([d for d in self.industry_groups.values() if d['anomaly_count']>0]) + \
                                 self.anomaly_count
            toc_pages_estimate = (estimated_toc_items + 44) // 45 + 1  # 向上取整+1页余量
            
            print(f"   预估目录项数: {estimated_toc_items}, 预留目录页: {toc_pages_estimate}")
            
            # 生成目录占位页（稍后会被真实目录替换）
            for i in range(toc_pages_estimate):
                fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
                ax = fig.add_subplot(111)
                ax.axis('off')
                ax.text(0.5, 0.5, f'目录占位页 {i+1}/{toc_pages_estimate}', 
                       ha='center', va='center', fontsize=12, color='gray')
                pdf.savefig(fig, bbox_inches='tight')
                plt.close(fig)
                current_page += 1
            
            # 2. 第一章：执行摘要
            print(f"   [2/5] 生成第一章（执行摘要）...")
            toc_data.append(('第一章 执行摘要', current_page))
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            self._create_chapter1_summary(fig)
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            current_page += 1
            
            # 3. 第二章：分行业分析
            print(f"   [3/5] 生成第二章（分行业分析）...")
            toc_data.append(('第二章 分行业统计分析', current_page))
            for idx, (ind_name, data) in enumerate(self.industry_groups.items(), 1):
                if data['total_customers'] > 0:
                    toc_data.append((f'  2.{idx} {ind_name}行业分析', current_page))
                    print(f"        - {ind_name}行业（第{current_page}页）")
                    fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
                    self._create_chapter2_industry_page(fig, ind_name, data)
                    pdf.savefig(fig, bbox_inches='tight')
                    plt.close(fig)
                    current_page += 1
            
            # 4. 第三章：跨行业对比
            print(f"   [4/5] 生成第三章（跨行业对比）...")
            toc_data.append(('第三章 跨行业对比分析', current_page))
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            self._create_chapter3_comparison(fig)
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            current_page += 1
            
            # 5. 第四章：分行业诊断详情（核心！包含每个异常客户的完整诊断页）
            print(f"   [5/5] 生成第四章（分行业诊断详情）...")
            toc_data.append(('第四章 分行业诊断清单', current_page))
            
            for ind_name, data in self.industry_groups.items():
                if data['anomaly_count'] > 0:
                    toc_data.append((f'  {ind_name}行业诊断', current_page))
                    
                    # 行业标题页
                    print(f"        - {ind_name}行业标题页（第{current_page}页）")
                    fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
                    self._create_chapter4_industry_title(fig, ind_name, data)
                    pdf.savefig(fig, bbox_inches='tight')
                    plt.close(fig)
                    current_page += 1
                    
                    # 该行业的每个异常客户诊断页
                    anomaly_list = sorted(data['anomalies'], 
                                        key=lambda x: x.anomaly_score, reverse=True)
                    
                    for anomaly in anomaly_list:
                        # 添加到目录（客户ID）
                        toc_data.append((f'    {anomaly.customer_id}', current_page))
                        
                        print(f"          * {anomaly.customer_id}（第{current_page}页）")
                        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
                        self._create_chapter4_customer_diagnosis(fig, anomaly, ind_name)
                        pdf.savefig(fig, bbox_inches='tight')
                        plt.close(fig)
                        current_page += 1
            
            # 6. 生成目录页（临时放在最后）
            print(f"   [6/6] 生成目录页...")
            self._create_toc_pages(pdf, toc_data)
        
        # 第二步：重新排序PDF（将目录移到封面后）
        print(f"\n📑 重新排序PDF页面...")
        try:
            from PyPDF2 import PdfReader, PdfWriter
            
            reader = PdfReader(temp_output)
            writer = PdfWriter()
            
            total_pages = len(reader.pages)
            print(f"   临时PDF总页数: {total_pages}")
            print(f"   内容结束页码: {current_page - 1}")
            
            # 计算实际目录页数（从current_page开始到结尾）
            toc_pages_actual = total_pages - current_page + 1
            print(f"   实际目录页数: {toc_pages_actual}")
            
            # 页面重排：封面 + 目录 + 内容
            # 1. 添加封面（第0页）
            writer.add_page(reader.pages[0])
            
            # 2. 添加所有目录页（从最后几页移到前面）
            toc_start_idx = current_page - 1  # 目录在临时PDF中的起始索引
            for i in range(toc_pages_actual):
                page_idx = toc_start_idx + i
                print(f"   添加目录页 {i+1}/{toc_pages_actual}（原第{page_idx+1}页）")
                writer.add_page(reader.pages[page_idx])
            
            # 3. 添加内容页（跳过封面和目录占位，从实际内容开始）
            content_start_idx = 1 + toc_pages_estimate  # 跳过封面+预留的目录占位页
            content_end_idx = current_page - 1  # 到目录开始前
            for i in range(content_start_idx, content_end_idx):
                writer.add_page(reader.pages[i])
            
            # 写入最终PDF
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            # 删除临时文件
            os.remove(temp_output)
            
            print(f"✅ PDF页面重排完成")
            print(f"   最终结构：封面(1) + 目录({toc_pages_actual}) + 内容({content_end_idx - content_start_idx})")
            
        except ImportError:
            print(f"⚠️ 未安装PyPDF2，目录页位于文档末尾")
            print(f"   提示：运行 'pip install PyPDF2' 以启用目录页自动排序功能")
            os.rename(temp_output, output_path)
        
        print(f"\n✅ PDF生成完成！")
        print(f"   总页数: {current_page - toc_pages_estimate + toc_pages_actual}")
        print(f"   文件大小: {os.path.getsize(output_path)/1024/1024:.2f} MB")
        print(f"   保存路径: {output_path}")
        print(f"\n📊 内容统计:")
        print(f"   - 封面页: 1页")
        print(f"   - 目录页: {toc_pages_actual}页（封面后）")
        print(f"   - 第一章（执行摘要）: 1页")
        print(f"   - 第二章（分行业分析）: {len([d for d in self.industry_groups.values() if d['total_customers']>0])}页")
        print(f"   - 第三章（跨行业对比）: 1页")
        print(f"   - 第四章（诊断详情）: {current_page - toc_pages_estimate - (3 + len([d for d in self.industry_groups.values() if d['total_customers']>0]))}页")
        print(f"     * 行业标题页: {len([d for d in self.industry_groups.values() if d['anomaly_count']>0])}页")
        print(f"     * 客户诊断页: {self.anomaly_count}页")
        
        return output_path


def main():
    """主函数"""
    print("=" * 60)
    print("PDF报告生成器 V4 - 基于HTML逻辑")
    print("=" * 60)
    
    # 1. 初始化HTML可视化器（使用缓存）
    print("\n📊 加载HTML报告数据...")
    viz = ComprehensiveVisualizer(use_cache=True)
    
    # 2. 初始化PDF生成器
    print("\n🔧 初始化PDF生成器...")
    generator = PDFGeneratorV4(viz)
    
    # 3. 生成PDF
    output_path = generator.generate_pdf()
    
    print(f"\n🎉 所有任务完成！")
    print(f"   HTML报告: anomaly_comprehensive_report.html")
    print(f"   PDF报告: {output_path}")


if __name__ == '__main__':
    main()
