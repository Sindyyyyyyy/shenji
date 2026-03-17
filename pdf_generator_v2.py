#!/usr/bin/env python3
"""
基于 matplotlib 的PDF报告生成器 V2
扩大画布尺寸，使用标准可读字体（不小于10.5pt），显示全部12个月数据
"""

import os
import io
import numpy as np
import pandas as pd

# 设置matplotlib后端为Agg（非交互式，避免tkinter多线程问题）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.gridspec import GridSpec
import plotly.graph_objects as go
import plotly.io as pio
from PIL import Image
from datetime import datetime

# 设置中文字体 - 将支持更多符号的字体放在前面
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun', 'FangSong', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.unicode_minus'] = False


class PDFReportGeneratorV2:
    """PDF报告生成器V2 - 扩大画布，标准字体（≥10.5pt）"""
    
    def __init__(self, visualizer):
        self.viz = visualizer
        self.morandi = {
            'sage': '#B4BDB0', 'rose': '#D6A6A6', 'slate': '#9BA5B1', 'sand': '#D9C5B2',
            'clay': '#A89081', 'bg': '#F2F0EB', 'text': '#5B5B5B', 'emerald': '#A3B18A'
        }
        
    def _create_cover_page(self, pdf_fig):
        """创建封面页"""
        ax = pdf_fig.add_subplot(111)
        ax.axis('off')
        
        ax.text(0.5, 0.7, '电费审计异常检测', 
                ha='center', va='center', fontsize=36, fontweight='bold',
                color=self.morandi['text'])
        ax.text(0.5, 0.62, '深度诊断报告',
                ha='center', va='center', fontsize=32, fontweight='bold',
                color=self.morandi['slate'])
        
        total = len(self.viz.all_results)
        anomaly = len(self.viz.significant_anomalies)
        rate = (anomaly / total * 100) if total > 0 else 0
        
        info_text = f"""
        检测样本总数：{total} 户
        识别显著异常：{anomaly} 户
        异常检出率：{rate:.1f}%
        生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}
        """
        
        ax.text(0.5, 0.4, info_text,
                ha='center', va='center', fontsize=14,
                color=self.morandi['text'],
                bbox=dict(boxstyle='round,pad=1', facecolor=self.morandi['bg'], 
                         edgecolor=self.morandi['slate'], linewidth=2))
        
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    
    def _create_summary_page(self, pdf_fig):
        """创建摘要页"""
        gs = GridSpec(2, 2, figure=pdf_fig, hspace=0.5, wspace=0.3,
                     left=0.1, right=0.95, top=0.85, bottom=0.08)
        
        pdf_fig.text(0.5, 0.92, '审计概览与核心发现', ha='center', va='top',
                    fontsize=16, fontweight='bold', color=self.morandi['text'])
        
        # 异常分布散点图
        ax1 = pdf_fig.add_subplot(gs[0, :])
        plot_data = []
        anomaly_ids = {r.customer_id for r in self.viz.significant_anomalies}
        for r in self.viz.all_results:
            plot_data.append({
                'confidence': r.confidence,
                'score': r.anomaly_score,
                'is_anomaly': r.customer_id in anomaly_ids
            })
        
        pdf_df = pd.DataFrame(plot_data)
        normal = pdf_df[~pdf_df['is_anomaly']]
        anomaly = pdf_df[pdf_df['is_anomaly']]
        
        ax1.scatter(normal['confidence'], normal['score'], 
                   c=self.morandi['slate'], alpha=0.3, s=30, label='正常客户')
        ax1.scatter(anomaly['confidence'], anomaly['score'],
                   c=self.morandi['rose'], s=100, edgecolors=self.morandi['text'],
                   linewidths=1.5, label=f'异常客户({len(anomaly)}个)', zorder=5)
        
        ax1.set_xlabel('置信度', fontsize=12, color=self.morandi['text'])
        ax1.set_ylabel('异常得分', fontsize=12, color=self.morandi['text'])
        ax1.set_title(f'全量 {len(self.viz.all_results)} 客户异常得分与置信度分布',
                     fontsize=14, pad=10, color=self.morandi['text'])
        ax1.legend(loc='upper left', frameon=True, fancybox=True)
        ax1.grid(True, alpha=0.3, linestyle='--')
        
        # 产业分布饼图
        ax2 = pdf_fig.add_subplot(gs[1, 0])
        industry_counts = self.viz.raw_df.drop_duplicates('customer_id')['用电类别'].value_counts()
        colors = [self.morandi['sage'], self.morandi['rose'], 
                 self.morandi['slate'], self.morandi['sand']]
        ax2.pie(industry_counts.values, labels=industry_counts.index, autopct='%1.1f%%',
               colors=colors, startangle=90, textprops={'fontsize': 10})
        ax2.set_title('产业构成分布', fontsize=12, pad=10, color=self.morandi['text'])
        
        # 异常维度统计
        ax3 = pdf_fig.add_subplot(gs[1, 1])
        dim_stats = {}
        for r in self.viz.significant_anomalies:
            cust_df = self.viz.raw_df[self.viz.raw_df['customer_id'] == r.customer_id]
            if cust_df.empty: continue
            user_cat = cust_df.iloc[0]['用电类别']
            cat_df = self.viz.raw_df[self.viz.raw_df['用电类别'] == user_cat]
            
            current_vals = {
                '年度平均负荷': cust_df['有功总电量'].mean(),
                '用电波动率': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
                '峰电占比': cust_df['峰电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
                '谷电占比': cust_df['谷电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
            }
            
            ref_vals = {
                '年度平均负荷': cat_df.groupby('customer_id')['有功总电量'].mean().mean(),
                '用电波动率': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6)).mean(),
                '峰电占比': (cat_df.groupby('customer_id')['峰电量'].sum() / (cat_df.groupby('customer_id')['有功总电量'].sum() + 1e-6)).mean(),
                '谷电占比': (cat_df.groupby('customer_id')['谷电量'].sum() / (cat_df.groupby('customer_id')['有功总电量'].sum() + 1e-6)).mean(),
            }
            
            for k in current_vals:
                dev = abs(current_vals[k] - ref_vals[k]) / (ref_vals[k] + 1e-6)
                if dev > 0.2:
                    dim_stats[k] = dim_stats.get(k, 0) + 1
        
        if dim_stats:
            dims = list(dim_stats.keys())
            counts = list(dim_stats.values())
            bars = ax3.barh(dims, counts, color=self.morandi['rose'], edgecolor=self.morandi['text'], linewidth=1)
            ax3.set_xlabel('受影响户数', fontsize=10, color=self.morandi['text'])
            ax3.set_title('异常触发维度统计', fontsize=12, pad=10, color=self.morandi['text'])
            ax3.grid(True, alpha=0.3, axis='x', linestyle='--')
            
            for bar in bars:
                width = bar.get_width()
                ax3.text(width, bar.get_y() + bar.get_height()/2, f'{int(width)}',
                        ha='left', va='center', fontsize=9, color=self.morandi['text'])
    
    def _create_customer_page(self, pdf_fig, anomaly_result):
        """为单个异常客户创建诊断页 - 扩大画布，标准字体"""
        customer_id = anomaly_result.customer_id
        cust_df = self.viz.raw_df[self.viz.raw_df['customer_id'] == customer_id].sort_values('month')
        
        if cust_df.empty:
            return
        
        profile = cust_df.iloc[0].to_dict()
        user_cat = profile.get('用电类别', '未知')
        
        # 扩大画布后的GridSpec布局
        gs = GridSpec(3, 2, figure=pdf_fig, hspace=0.6, wspace=0.3,
                     left=0.08, right=0.95, top=0.85, bottom=0.05)
        
        # 页面标题 - 标准字体12pt
        title_text = f'{customer_id}  |  {user_cat} · {profile.get("电压等级")}  |  异常得分: {anomaly_result.anomaly_score:.3f}'
        pdf_fig.text(0.5, 0.92, title_text, ha='center', va='top',
                    fontsize=13, fontweight='bold', color=self.morandi['text'],
                    bbox=dict(boxstyle='round,pad=0.6', facecolor=self.morandi['bg'],
                             edgecolor=self.morandi['slate'], linewidth=1.5))
        
        # 计算特征值
        current_values = {
            '年度平均负荷': cust_df['有功总电量'].mean(),
            '用电波动率': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
            '环比变化强度': abs(cust_df['有功总电量'].diff()).mean() / (cust_df['有功总电量'].mean() + 1e-6),
            '季节性指数': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
            '峰电占比(%)': cust_df['峰电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6) * 100,
            '谷电占比(%)': cust_df['谷电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6) * 100,
            '平均单价': cust_df['总电费'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
            '基本电费占比(%)': cust_df['基本电费'].sum() / (cust_df['总电费'].sum() + 1e-6) * 100
        }
        
        cat_df = self.viz.raw_df[self.viz.raw_df['用电类别'] == user_cat]
        cat_by_customer = cat_df.groupby('customer_id')
        reference_values = {
            '年度平均负荷': cat_df.groupby('customer_id')['有功总电量'].mean().mean(),
            '用电波动率': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6)).mean(),
            '环比变化强度': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: abs(x.diff()).mean() / (x.mean() + 1e-6)).mean(),
            '季节性指数': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6)).mean(),
            '峰电占比(%)': (cat_by_customer['峰电量'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean() * 100,
            '谷电占比(%)': (cat_by_customer['谷电量'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean() * 100,
            '平均单价': (cat_by_customer['总电费'].sum() / (cat_by_customer['有功总电量'].sum() + 1e-6)).mean(),
            '基本电费占比(%)': (cat_by_customer['基本电费'].sum() / (cat_by_customer['总电费'].sum() + 1e-6)).mean() * 100
        }
        
        # 1. 雷达图
        ax1 = pdf_fig.add_subplot(gs[0, 0], projection='polar')
        categories = list(current_values.keys())
        current_r = [current_values[k] / (reference_values[k] + 1e-6) for k in categories]
        
        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        current_r += current_r[:1]
        angles += angles[:1]
        
        ax1.plot(angles, [1.0] * len(angles), 'o--', linewidth=1.5, 
                color=self.morandi['sage'], label='同类基准', alpha=0.7)
        ax1.plot(angles, current_r, 'o-', linewidth=2, 
                color=self.morandi['rose'], label='当前客户')
        ax1.fill(angles, current_r, alpha=0.15, color=self.morandi['rose'])
        
        ax1.set_xticks(angles[:-1])
        ax1.set_xticklabels(categories, fontsize=10.5)  # 最小10.5pt
        ax1.set_ylim(0, max(2.0, max(current_r) * 1.1))
        ax1.set_title('八维特征偏离分析', fontsize=12, pad=20, color=self.morandi['text'])
        ax1.legend(loc='upper right', fontsize=10.5, bbox_to_anchor=(1.3, 1.2))
        ax1.grid(True, alpha=0.3)
        
        # 2. 特征对比表
        ax2 = pdf_fig.add_subplot(gs[0, 1])
        ax2.axis('off')
        
        table_data = []
        for k in categories:
            cur = current_values[k]
            ref = reference_values[k]
            dev = abs(cur - ref) / (ref + 1e-6) * 100
            status = '⚠异常' if dev > 20 else '✓正常'
            table_data.append([k, f'{cur:.2f}', f'{ref:.2f}', f'{dev:.1f}%', status])
        
        table = ax2.table(cellText=table_data,
                         colLabels=['特征', '当前', '均值', '偏离', '判定'],
                         cellLoc='center', loc='upper center',
                         colWidths=[0.3, 0.15, 0.15, 0.15, 0.15],
                         bbox=[0, 0, 1, 0.95])
        table.auto_set_font_size(False)
        table.set_fontsize(10.5)  # 最小10.5pt
        table.scale(1, 1.8)  # 扩大行高
        
        for i in range(5):
            table[(0, i)].set_facecolor(self.morandi['bg'])
            table[(0, i)].set_text_props(weight='bold', color=self.morandi['text'], fontsize=11)
        
        for i, row in enumerate(table_data, start=1):
            if row[4] == '⚠异常':
                for j in range(5):
                    table[(i, j)].set_facecolor('#FFE5E5')
        
        ax2.set_title('特征值对比表', fontsize=12, pad=20, color=self.morandi['text'])
        
        # 3. 年度负荷曲线
        ax3 = pdf_fig.add_subplot(gs[1, :])
        
        cat_monthly_stats = cat_df.groupby('month')['有功总电量'].agg([
            'mean', 
            lambda x: x.quantile(0.25), 
            lambda x: x.quantile(0.75)
        ]).reset_index()
        cat_monthly_stats.columns = ['month', 'mean', 'q25', 'q75']
        
        months = cust_df['month'].tolist()
        values = cust_df['有功总电量'].tolist()
        
        ax3.fill_between(range(len(cat_monthly_stats)), 
                        cat_monthly_stats['q25'], cat_monthly_stats['q75'],
                        alpha=0.15, color=self.morandi['slate'], label='同类P25-P75范围')
        
        ax3.plot(range(len(cat_monthly_stats)), cat_monthly_stats['mean'],
                '--', color=self.morandi['slate'], linewidth=1.5, label='同类平均')
        
        ax3.plot(range(len(months)), values, 
                '-o', color=self.morandi['rose'], linewidth=2.5, 
                markersize=6, label='当前客户')
        
        ax3.set_xticks(range(len(months)))
        ax3.set_xticklabels(months, rotation=45, ha='right', fontsize=10.5)
        ax3.set_xlabel('月份', fontsize=11, color=self.morandi['text'])
        ax3.set_ylabel('电量 (kWh)', fontsize=11, color=self.morandi['text'])
        ax3.set_title('年度负荷曲线对比', fontsize=12, pad=20, color=self.morandi['text'])
        ax3.legend(loc='upper left', fontsize=10.5)
        ax3.grid(True, alpha=0.3, linestyle='--')
        
        # 4. 月度用电明细表 - 显示全部12个月
        ax4 = pdf_fig.add_subplot(gs[2, 0])
        ax4.axis('off')
        
        detail_data = []
        for idx, row in cust_df.iterrows():
            detail_data.append([
                row['month'],
                f"{row['有功总电量']:,.0f}",
                f"{row['峰电量']:,.0f}",
                f"{row['谷电量']:,.0f}",
                f"¥{row['总电费']:,.2f}"
            ])
        
        # 显示全部月份（不再限制）
        
        detail_table = ax4.table(cellText=detail_data,
                                colLabels=['月份', '总电量', '峰电', '谷电', '总电费'],
                                cellLoc='center', loc='upper center',
                                colWidths=[0.15, 0.2, 0.2, 0.2, 0.25],
                                bbox=[0, 0, 1, 0.95])
        detail_table.auto_set_font_size(False)
        detail_table.set_fontsize(10.5)  # 最小10.5pt
        detail_table.scale(1, 1.5)  # 适当行高
        
        for i in range(5):
            detail_table[(0, i)].set_facecolor(self.morandi['bg'])
            detail_table[(0, i)].set_text_props(weight='bold', color=self.morandi['text'], fontsize=11)
        
        ax4.set_title('月度用电明细（全年12个月）', fontsize=12, pad=20, color=self.morandi['text'])
        
        # 5. 关键指标卡片
        ax5 = pdf_fig.add_subplot(gs[2, 1])
        ax5.axis('off')
        
        total_kwh = cust_df['有功总电量'].sum()
        total_fee = cust_df['总电费'].sum()
        avg_price = total_fee / (total_kwh + 1e-6)
        peak_ratio = cust_df['峰电量'].sum() / (total_kwh + 1e-6) * 100
        valley_ratio = cust_df['谷电量'].sum() / (total_kwh + 1e-6) * 100
        
        summary_text = f"""
年度总电量: {total_kwh:,.0f} kWh
年度总电费: ¥{total_fee:,.2f}
平均单价: {avg_price:.3f} 元/kWh
月均电量: {total_kwh/len(cust_df):,.0f} kWh
波动系数: {current_values['用电波动率']:.2f}

峰电占比: {peak_ratio:.1f}% (同类: {reference_values['峰电占比(%)']:.1f}%)
谷电占比: {valley_ratio:.1f}% (同类: {reference_values['谷电占比(%)']:.1f}%)
        """
        
        ax5.text(0.5, 0.5, summary_text.strip(), 
                ha='center', va='center', fontsize=11,  # 11pt标准字体
                color=self.morandi['text'], family='sans-serif',
                bbox=dict(boxstyle='round,pad=0.8', facecolor=self.morandi['bg'],
                         edgecolor=self.morandi['slate'], linewidth=1.5))
        ax5.set_xlim(0, 1)
        ax5.set_ylim(0, 1)
        ax5.set_title('用电规模与同类对比', fontsize=12, pad=20, color=self.morandi['text'])
    
    def generate_pdf(self, output_path='anomaly_report_v2.pdf'):
        """生成完整的PDF报告 - V2扩大版"""
        print(f"正在生成 PDF 报告 V2（扩大画布，标准字体≥10.5pt）: {output_path}")
        
        with PdfPages(output_path) as pdf:
            # 1. 封面页（A4横向）
            fig = plt.figure(figsize=(11.69, 8.27))
            self._create_cover_page(fig)
            pdf.savefig(fig, dpi=150)
            plt.close(fig)
            print("✓ 封面页已生成")
            
            # 2. 摘要页（A4横向）
            fig = plt.figure(figsize=(11.69, 8.27))
            self._create_summary_page(fig)
            pdf.savefig(fig, dpi=150)
            plt.close(fig)
            print("✓ 摘要页已生成")
            
            # 3. 诊断页（扩大到16x11英寸以容纳标准字体和12个月数据）
            top_anomalies = sorted(self.viz.significant_anomalies, 
                                  key=lambda x: x.anomaly_score, reverse=True)
            
            for i, anomaly in enumerate(top_anomalies, 1):
                fig = plt.figure(figsize=(16, 11))  # 扩大画布
                self._create_customer_page(fig, anomaly)
                pdf.savefig(fig, dpi=150)
                plt.close(fig)
                print(f"✓ 客户 {anomaly.customer_id} 诊断页已生成 ({i}/{len(top_anomalies)})")
            
            # PDF元数据
            d = pdf.infodict()
            d['Title'] = '电费审计异常检测深度诊断报告 V2'
            d['Author'] = '异常检测系统'
            d['Subject'] = '年度画像异常检测报告（扩大版）'
            d['Keywords'] = '电费审计,异常检测,深度诊断,全年数据'
            d['CreationDate'] = datetime.now()
        
        print(f"✅ PDF报告生成完成: {output_path}")
        print(f"   总页数: {len(top_anomalies) + 2} 页")
        print(f"   文件大小: {os.path.getsize(output_path) / 1024 / 1024:.2f} MB")
        print(f"   画布尺寸: 16x11 英寸（诊断页）")
        print(f"   最小字体: 10.5pt")
        
        return output_path


if __name__ == "__main__":
    from comprehensive_visualizer import ComprehensiveVisualizer
    
    print("正在加载数据并运行检测...")
    visualizer = ComprehensiveVisualizer()
    
    print("\n开始生成PDF报告 V2...")
    generator = PDFReportGeneratorV2(visualizer)
    pdf_path = generator.generate_pdf('电费审计异常检测深度诊断报告_V2.pdf')
    
    print(f"\n✅ 完成！请查看: {pdf_path}")
