#!/usr/bin/env python3
"""
综合异常检测可视化工具 - 莫兰迪高级研报版 (V7.0)
1. 视觉重构：全量 Tailwind CSS，采用莫兰迪色系
2. 研报摘要：精致的仪表盘模块，修复统计逻辑
3. 布局优化：重构诊断卡片为横向顶栏结构，消除空白
4. PDF 完美打印：极致压缩垂直空间，确保“一户一页”不截断，负荷曲线图强制同页
5. 渲染增强：增加渲染等待时间至 15s，确保 Plotly 图表全量加载
"""

import sys
import os
import json
import argparse
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
import logging

# 规范化导入
from anomaly_detection_engine.src.anomaly_detection import AnomalyDetector
from anomaly_detection_engine.src.data_structures import AlgorithmConfig

class ComprehensiveVisualizer:
    """综合可视化器 - 生成深度诊断审计报告"""

    def __init__(self, dataset_dir: str = 'anomaly_detection_engine/mock_data/single_month_data', 
                 cache_file: str = None, use_cache: bool = True, 
                 selected_industries: list = None):
        self.dataset_dir = dataset_dir
        self.output_file = 'anomaly_comprehensive_report.html'
        # 为每个数据集生成唯一的缓存文件名，避免缓存污染
        if cache_file is None:
            import hashlib
            dataset_hash = hashlib.md5(dataset_dir.encode()).hexdigest()[:8]
            self.cache_file = f'anomaly_detection_cache_{dataset_hash}.pkl'
        else:
            self.cache_file = cache_file
        self.use_cache = use_cache
        self.selected_industries = selected_industries  # 选中的行业列表
        self.logger = logging.getLogger('ComprehensiveVisualizer')
        
        # ⭐ 加载行业映射（细分行业核心）
        self.industry_mapping = self._load_industry_mapping()
        
        # 1. 加载原始数据
        self.raw_df = self._load_raw_data()
        
        # 2. 应用行业筛选（使用industry_mapping.json）
        if self.selected_industries:
            print(f"应用行业筛选，仅检测：{', '.join(self.selected_industries)}")
            
            # 从industry_mapping.json加载行业映射
            mapping_path = os.path.join(self.dataset_dir, 'industry_mapping.json')
            if os.path.exists(mapping_path):
                import json
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    industry_mapping = json.load(f)
                
                # 找出匹配行业的客户ID列表
                selected_customer_ids = [
                    customer_id for customer_id, info in industry_mapping.items()
                    if info.get('industry_name') in self.selected_industries
                ]
                
                print(f"找到 {len(selected_customer_ids)} 个客户属于选定行业")
                
                # 根据客户ID筛选数据
                if selected_customer_ids:
                    self.raw_df = self.raw_df[self.raw_df['customer_id'].isin(selected_customer_ids)]
                    print(f"筛选后剩余 {len(self.raw_df)} 条记录")
                else:
                    print("⚠️ 警告：未找到匹配的客户，将使用全部数据")
            else:
                print(f"⚠️ 警告：未找到industry_mapping.json，退化为用电类别筛选")
                self.raw_df = self.raw_df[self.raw_df['用电类别'].isin(self.selected_industries)]
                print(f"筛选后剩余 {len(self.raw_df)} 条记录")
            
            # 行业筛选时禁用缓存，确保重新检测
            if self.use_cache:
                print("⚠️ 检测到行业筛选，自动禁用缓存以确保准确性")
                self.use_cache = False
        
        # 3. 运行或加载异常检测结果
        self.all_results, self.significant_anomalies, self.feature_names = self._get_detection_results()

    def _load_industry_mapping(self):
        """加载行业映射表（细分行业核心数据）"""
        mapping_path = os.path.join(self.dataset_dir, 'industry_mapping.json')
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ 警告：无法加载industry_mapping.json: {e}")
                return {}
        return {}
    
    def _get_customer_industry(self, customer_id: str) -> str:
        """获取客户的细分行业名（优先从mapping，否则从CSV读用电类别）"""
        if customer_id in self.industry_mapping:
            # 优先使用industry_name，如果不存在则使用user_category
            industry_name = self.industry_mapping[customer_id].get('industry_name')
            if industry_name:
                return industry_name
            # 如果industry_name不存在，使用user_category作为替代
            user_category = self.industry_mapping[customer_id].get('user_category')
            if user_category:
                return user_category
        
        # 退化：从CSV读取用电类别
        cust_df = self.raw_df[self.raw_df['customer_id'] == customer_id]
        if not cust_df.empty:
            return cust_df.iloc[0].get('用电类别', '未知')
        return '未知'
    
    def _get_industry_customers(self, industry_name: str) -> list:
        """获取某个细分行业的所有客户ID列表"""
        customer_ids = []
        
        # 从industry_mapping筛选
        for cust_id, info in self.industry_mapping.items():
            if info.get('industry_name') == industry_name:
                customer_ids.append(cust_id)
        
        # 如果mapping为空，退化到用电类别筛选
        if not customer_ids:
            cust_df = self.raw_df[self.raw_df['用电类别'] == industry_name]
            customer_ids = cust_df['customer_id'].unique().tolist()
        
        return customer_ids

    def _load_raw_df(self) -> pd.DataFrame:
        """加载原始月度数据 - 优化版本（流式处理）"""
        print(f"正在加载数据集: {self.dataset_dir}")
        if not os.path.exists(self.dataset_dir):
            print(f"错误: 数据集目录不存在: {self.dataset_dir}")
            return pd.DataFrame()
        
        def data_generator():
            customer_count = 0
            record_count = 0
            for customer_id in os.listdir(self.dataset_dir):
                customer_path = os.path.join(self.dataset_dir, customer_id)
                if not os.path.isdir(customer_path):
                    continue
                customer_count += 1
                for month in os.listdir(customer_path):
                    profile_path = os.path.join(customer_path, month, '用户档案.csv')
                    if os.path.exists(profile_path):
                        try:
                            # 使用chunksize参数进行流式读取
                            for chunk in pd.read_csv(profile_path, encoding='utf-8', chunksize=1):
                                if not chunk.empty:
                                    row = chunk.iloc[0].to_dict()
                                    row['customer_id'] = customer_id
                                    row['month'] = month
                                    record_count += 1
                                    yield row
                        except Exception as e:
                            print(f"加载 {profile_path} 失败: {e}")
            print(f"共处理 {customer_count} 个客户，{record_count} 条记录")
        
        # 分批处理数据，减少内存使用
        chunks = []
        batch_size = 1000  # 每批处理1000条记录
        batch = []
        
        for row in data_generator():
            batch.append(row)
            if len(batch) >= batch_size:
                chunks.append(pd.DataFrame(batch))
                batch = []
        
        if batch:
            chunks.append(pd.DataFrame(batch))
        
        if not chunks:
            print("警告: 没有加载到任何数据")
            return pd.DataFrame()
        
        df = pd.concat(chunks, ignore_index=True)
        print(f"成功加载 {len(df)} 条记录")
        return df

    def _load_raw_data(self):
        print(f"正在加载原始数据...")
        df = self._load_raw_df()
        print(f"成功加载 {len(df)} 条月度记录")
        return df

    def _get_detection_results(self):
        """获取或运行异常检测结果 (带缓存机制) - 优化版本"""
        import pickle
        import tempfile
        
        if self.use_cache and os.path.exists(self.cache_file):
            print(f"正在从缓存加载检测结果: {self.cache_file}")
            try:
                # 使用缓冲区读取大文件
                with open(self.cache_file, 'rb', buffering=8192) as f:
                    cache_data = pickle.load(f)
                return cache_data['all_results'], cache_data['significant'], cache_data['feature_names']
            except Exception as e:
                print(f"加载缓存失败: {str(e)}，将重新运行检测。")

        all_results, significant, feature_names = self._run_anomaly_detection()
        
        if self.use_cache and all_results:
            print(f"正在保存检测结果到缓存: {self.cache_file}")
            try:
                # 使用临时文件进行原子写入，避免写入失败导致文件损坏
                with tempfile.NamedTemporaryFile(mode='wb', delete=False) as temp_file:
                    # 使用缓冲区写入大文件
                    with open(temp_file.name, 'wb', buffering=8192) as f:
                        pickle.dump({
                            'all_results': all_results,
                            'significant': significant,
                            'feature_names': feature_names
                        }, f)
                # 原子替换文件
                os.replace(temp_file.name, self.cache_file)
            except Exception as e:
                print(f"保存缓存失败: {str(e)}")
                # 清理临时文件
                try:
                    if 'temp_file' in locals() and os.path.exists(temp_file.name):
                        os.unlink(temp_file.name)
                except:
                    pass
                
        return all_results, significant, feature_names
    
    def _group_by_industry(self):
        """按行业分组数据 - 确保统计逻辑与筛选一致，不丢失任何客户"""
        industry_groups = {}
        
        # 1. 确定要处理的行业列表（使用所有客户的行业）
        if self.selected_industries:
            target_industries = self.selected_industries
        else:
            # 收集所有客户的行业（从raw_df遍历，确保不丢客户）
            target_industries = set()
            customer_ids = self.raw_df['customer_id'].unique().tolist()
            for customer_id in customer_ids:
                ind = self._get_customer_industry(customer_id)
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
        
        # 3. 填充客户数据（遍历所有客户）
        customer_ids = self.raw_df['customer_id'].unique().tolist()
        for customer_id in customer_ids:
            user_cat = self._get_customer_industry(customer_id)
            
            if user_cat in industry_groups:
                industry_groups[user_cat]['total_customers'] += 1
        
        # 4. 填充异常数据
        for r in self.significant_anomalies:
            user_cat = self._get_customer_industry(r.customer_id)
            
            if user_cat in industry_groups:
                industry_groups[user_cat]['anomalies'].append(r)
                industry_groups[user_cat]['anomaly_count'] += 1
                if r.risk_level == 'high':
                    industry_groups[user_cat]['high_risk_count'] += 1
        
        # 5. 填充客户列表（使用异常检测结果）
        for r in self.all_results:
            user_cat = self._get_customer_industry(r.customer_id)
            if user_cat in industry_groups:
                industry_groups[user_cat]['customers'].append(r)
        
        # 6. 移除没有客户的行业（如果是全量检测时）
        if not self.selected_industries:
            industry_groups = {k: v for k, v in industry_groups.items() if v['total_customers'] > 0}
            
        return industry_groups
    
    def _run_anomaly_detection(self):
        """运行重构后的异常检测引擎"""
        print("正在运行年度画像异常检测引擎...")
        # 传递dataset_dir给AnomalyDetector，确保使用正确的数据集目录
        detector = AnomalyDetector(dataset_dir=self.dataset_dir)

        customer_ids = self.raw_df['customer_id'].unique().tolist()
        months = sorted(self.raw_df['month'].unique().tolist())

        # 执行检测（增加timeout以处理全部客户）
        config = AlgorithmConfig(contamination=0.1)
        try:
            # 获取显著异常和全量结果
            significant, proc_result, all_results = detector.process_customers(customer_ids, months, config, return_all=True)
            
            feature_names = ['ts_mean', 'ts_volatility', 'ts_avg_mom_change', 'ts_seasonal_index', 
                             'biz_peak_ratio', 'biz_valley_ratio', 'biz_unit_price', 'biz_basic_fee_ratio']
            
            return all_results, significant, feature_names
        except Exception as e:
            print(f"调用异常检测引擎时发生崩溃: {str(e)}")
            import traceback
            traceback.print_exc()
            return [], [], []

    def _get_chart_html(self, fig, height=380, include_plotlyjs='cdn'):
        fig.update_layout(
            height=height, 
            autosize=True,
            margin=dict(l=10, r=10, t=30, b=10),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family="Noto Sans SC, Microsoft YaHei", size=12, color="#5B5B5B")
        )
        return fig.to_html(full_html=False, include_plotlyjs=include_plotlyjs, config={'responsive': True})

    def _generate_smart_explanation(self, current_values, reference_values, user_cat):
        """动态生成业务诊断文字 - 基于直观数值差异生成结论"""
        
        deviations = {}
        for feat_name in current_values.keys():
            cur = current_values[feat_name]
            ref = reference_values[feat_name]
            dev = abs(cur - ref) / (ref + 1e-6)
            deviations[feat_name] = dev
            
        significant_devs = {k: v for k, v in deviations.items() if v > 0.2}
        sorted_devs = sorted(significant_devs.items(), key=lambda x: x[1], reverse=True)
        
        if not sorted_devs:
            return "<b>诊断结论：</b>该用户各项核心指标与同类群体基本吻合，未发现显著的画像偏离。"
        
        explanation = f"<b>诊断结论：</b>该用户属于“{user_cat}”群体。通过多维度画像对比，发现该用户存在以下显著异常：<br>"
        
        for i, (feat_name, val) in enumerate(sorted_devs[:3]):
            explanation += f"{i+1}. <b>{feat_name}异常：</b>"
            
            if feat_name == '季节性指数':
                if user_cat == '一般工商业':
                    explanation += f"该类客户（如学校）应有明显的寒暑假负荷深坑，但该用户曲线极其平滑，季节性指数偏离度达 {val:.1%}，疑似档案类别虚假。"
                else:
                    explanation += f"该类客户应随季节规律波动，但该用户呈现非周期性生产特征，季节性指数偏离度达 {val:.1%}。"
            elif feat_name == '平均单价':
                explanation += f"其结算单价应保持在行业平均水平，但该用户偏离同类均值 {val:.1%}，需核查电价套用或手工调账风险。"
            elif feat_name == '用电波动率':
                explanation += f"用电负荷应呈规律性变化，但该用户呈现极不规则的剧烈波动（偏离度 {val:.1%}），可能存在偷漏电或表计故障。"
            elif feat_name == '年度平均负荷':
                explanation += f"其用电规模显著异于同类群体（偏离度 {val:.1%}），需核查是否存在转供电或生产规模瞒报。"
            elif feat_name == '峰电占比(%)':
                explanation += f"峰电使用比例显著偏离同类基准（偏离度 {val:.1%}），需核查是否存在分时电价执行偏差。"
            else:
                explanation += f"该项指标显著偏离同类基准（偏离度 {val:.1%}），建议结合现场实际进行核查。"
            explanation += "<br>"
            
        return explanation

    def _generate_industry_table_html(self, industry_groups):
        """
        第一章：生成行业分布统计表
        """
        table_html = """
        <table class='w-full text-xs border-collapse'>
            <thead>
                <tr class='bg-slate-100'>
                    <th class='p-2 text-left border-b border-slate-200'>行业名称</th>
                    <th class='p-2 text-center border-b border-slate-200'>客户总数</th>
                    <th class='p-2 text-center border-b border-slate-200'>异常客户数</th>
                    <th class='p-2 text-center border-b border-slate-200'>异常率</th>
                </tr>
            </thead>
            <tbody>
        """
        
        for ind_name, data in industry_groups.items():
            total = data['total_customers']
            anomaly = data['anomaly_count']
            rate = (anomaly / total * 100) if total > 0 else 0
            
            table_html += f"""
            <tr class='border-b border-slate-100 hover:bg-slate-50'>
                <td class='p-2 font-medium text-slate-700'>{ind_name}</td>
                <td class='p-2 text-center text-slate-600'>{total}</td>
                <td class='p-2 text-center text-rose-600 font-bold'>{anomaly}</td>
                <td class='p-2 text-center text-emerald-600 font-semibold'>{rate:.1f}%</td>
            </tr>
            """
        
        table_html += "</tbody></table>"
        return table_html
    
    def _generate_industry_confidence_chart(self, industry_data, industry_name, morandi):
        """
        第二章：生成某个行业的置信度分布散点图
        """
        plot_data = []
        anomaly_ids = {r.customer_id for r in industry_data['anomalies']}
        
        for r in industry_data['customers']:
            is_anomaly = r.customer_id in anomaly_ids
            plot_data.append({
                'customer_id': r.customer_id,
                'score': r.anomaly_score,
                'confidence': r.confidence,
                'type': '异常' if is_anomaly else '正常'
            })
        
        df = pd.DataFrame(plot_data)
        fig = go.Figure()
        
        # 检查DataFrame是否为空
        if not df.empty and 'type' in df.columns:
            # 正常客户（灰色小点）- 转换为列表
            normal_df = df[df['type'] == '正常']
            if not normal_df.empty:
                fig.add_trace(go.Scatter(
                    x=normal_df['confidence'].tolist(),
                    y=normal_df['score'].tolist(),
                    mode='markers',
                    name='正常客户',
                    marker=dict(size=5, color='rgba(155, 165, 177, 0.3)'),
                    text=normal_df['customer_id'].tolist(),
                    hovertemplate='<b>%{text}</b><br>置信度: %{x:.3f}<br>得分: %{y:.3f}<extra></extra>'
                ))
            
            # 异常客户（莫兰迪粉大点）- 转换为列表
            anomaly_df = df[df['type'] == '异常']
            if not anomaly_df.empty:
                fig.add_trace(go.Scatter(
                    x=anomaly_df['confidence'].tolist(),
                    y=anomaly_df['score'].tolist(),
                    mode='markers',
                    name=f'异常客户 ({len(anomaly_df)}个)',
                    marker=dict(size=12, color=morandi['rose'], line=dict(width=1.5, color=morandi['text'])),
                    text=anomaly_df['customer_id'].tolist(),
                    hovertemplate='<b>%{text}</b><br>置信度: %{x:.3f}<br>得分: %{y:.3f}<extra></extra>'
                ))
        
        fig.update_layout(
            title=f"{industry_name} - 异常得分与置信度分布",
            xaxis_title="置信度",
            yaxis_title="异常得分",
            height=400,
            margin=dict(l=10, r=10, t=40, b=10)
        )
        
        return fig.to_html(full_html=False, include_plotlyjs=False, div_id=f'conf_{industry_name}')
    
    def _generate_industry_load_curve(self, industry_data, industry_name, morandi):
        """
        第二章：生成某个行业的典型负荷曲线（含P25-P75波动范围）
        """
        # 获取该行业所有客户的月度数据
        industry_customer_ids = [r.customer_id for r in industry_data['customers']]
        industry_df = self.raw_df[self.raw_df['customer_id'].isin(industry_customer_ids)]
        
        # 计算月度统计（均值、P25、P75）
        monthly_stats = industry_df.groupby('month')['有功总电量'].agg([
            'mean',
            lambda x: x.quantile(0.25),
            lambda x: x.quantile(0.75)
        ]).reset_index()
        monthly_stats.columns = ['month', 'mean', 'q25', 'q75']
        
        fig = go.Figure()
        
        # 添加波动范围（灰色阴影）- 转换为列表
        fig.add_trace(go.Scatter(
            x=monthly_stats['month'].tolist() + monthly_stats['month'].tolist()[::-1],
            y=monthly_stats['q75'].tolist() + monthly_stats['q25'].tolist()[::-1],
            fill='toself',
            fillcolor='rgba(200, 200, 200, 0.15)',
            line=dict(width=0),
            name='波动范围(P25-P75)',
            hoverinfo='skip'
        ))
        
        # 添加平均曲线 - 转换为列表
        fig.add_trace(go.Scatter(
            x=monthly_stats['month'].tolist(),
            y=monthly_stats['mean'].tolist(),
            name='行业平均',
            line=dict(dash='dash', color='#94A3B8', width=2)
        ))
        
        fig.update_layout(
            title=f"{industry_name} - 典型年度负荷曲线",
            xaxis_title="月份",
            yaxis_title="电量 (kWh)",
            height=350,
            margin=dict(l=10, r=10, t=40, b=10)
        )
        
        return fig.to_html(full_html=False, include_plotlyjs=False, div_id=f'curve_{industry_name}')
    
    def _generate_industry_trigger_stats(self, industry_data, industry_name, morandi_sequence):
        """
        第二章：生成某个行业的异常触发维度统计
        """
        # 统计该行业异常客户的触发维度
        dim_stats = {}
        
        for r in industry_data['anomalies']:
            cust_df = self.raw_df[self.raw_df['customer_id'] == r.customer_id]
            if cust_df.empty:
                continue
            
            # 计算当前值
            current_vals = {
                '年度平均负荷': cust_df['有功总电量'].mean(),
                '用电波动率': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
                '季节性指数': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
                '峰电占比': cust_df['峰电量'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
                '平均单价': cust_df['总电费'].sum() / (cust_df['有功总电量'].sum() + 1e-6),
            }
            
            # 获取该行业的所有客户作为参考
            industry_customer_ids = self._get_industry_customers(industry_name)
            cat_df = self.raw_df[self.raw_df['customer_id'].isin(industry_customer_ids)]
            
            ref_vals = {
                '年度平均负荷': cat_df.groupby('customer_id')['有功总电量'].mean().mean(),
                '用电波动率': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6), include_groups=False).mean(),
                '季节性指数': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6), include_groups=False).mean(),
                '峰电占比': (cat_df.groupby('customer_id')['峰电量'].sum() / (cat_df.groupby('customer_id')['有功总电量'].sum() + 1e-6)).mean(),
                '平均单价': (cat_df.groupby('customer_id')['总电费'].sum() / (cat_df.groupby('customer_id')['有功总电量'].sum() + 1e-6)).mean(),
            }
            
            # 识别偏离>20%的维度
            for k in current_vals:
                dev = abs(current_vals[k] - ref_vals[k]) / (ref_vals[k] + 1e-6)
                if dev > 0.2:
                    dim_stats[k] = dim_stats.get(k, 0) + 1
        
        if not dim_stats:
            return "<p class='text-slate-400 text-sm'>该行业未检测到显著异常</p>"
        
        # 生成柱状图 - 改用 go.Bar 确保数据格式正确
        df = pd.DataFrame({'维度': list(dim_stats.keys()), '触发次数': list(dim_stats.values())})
        df = df.sort_values('触发次数', ascending=False)
        
        # 使用 go.Bar 并转换为列表
        fig = go.Figure(data=[
            go.Bar(
                x=df['维度'].tolist(),
                y=df['触发次数'].tolist(),
                marker=dict(
                    color=df['触发次数'].tolist(),
                    colorscale=[[0, morandi_sequence[0]], [1, morandi_sequence[-1]]],
                    showscale=False
                ),
                text=df['触发次数'].tolist(),
                textposition='outside'
            )
        ])
        
        fig.update_layout(
            title=f"{industry_name} - 异常触发维度统计",
            xaxis_title="维度",
            yaxis_title="触发次数",
            height=350, 
            showlegend=False, 
            margin=dict(l=10, r=10, t=40, b=10)
        )
        
        return fig.to_html(full_html=False, include_plotlyjs=False, div_id=f'trigger_{industry_name}')
    
    def _get_industry_characteristics(self, industry_name):
        """
        获取行业特点描述
        """
        characteristics_map = {
            '学校': '用电具有明显的学期和假期规律，寒暑假期间负荷显著降低。工作日白天用电集中，夜间几乎无负荷。典型异常包括假期负荷异常高、工作日夜间异常用电等。',
            '医院': '24小时连续运营，负荷曲线相对平稳但有明显的昼夜差异。医疗设备用电量大且集中。典型异常包括夜间负荷异常低、峰谷比失衡等。',
            '商场': '营业时间集中用电，节假日和周末负荷较高。空调、照明、电梯是主要用电设备。典型异常包括非营业时间异常用电、季节性负荷失常等。',
            '写字楼': '工作日白天用电集中，夜间和周末负荷极低。空调和办公设备是主要负荷。典型异常包括周末异常高负荷、工作日夜间持续用电等。',
            '酒店': '24小时运营，负荷相对稳定但有明显的季节性（旅游旺季vs淡季）。典型异常包括淡季负荷异常高、旺季反而低等。',
            '钢铁制造': '连续生产，负荷曲线极为平稳，全年无明显季节性波动。用电量巨大且稳定。典型异常包括突然停产、负荷剧烈波动等。',
            '机械制造': '工作日生产，负荷有明显的昼夜差异和周末低谷。受订单影响，月度波动较大。典型异常包括长期停产、异常高负荷等。',
            '化工生产': '连续生产工艺，负荷曲线平稳，季节性影响小。安全要求高，用电稳定性强。典型异常包括突然停产、异常波动等。',
            '纺织业': '工作日生产为主，负荷有昼夜差异。受市场需求影响，季节性波动明显（服装旺季vs淡季）。典型异常包括淡旺季倒挂、异常停产等。',
            '农业灌溉': '极强的季节性，灌溉季节（春夏）负荷极高，非灌溉季节几乎无负荷。典型异常包括非灌溉季高负荷、灌溉季负荷异常低等。',
            '养殖业': '全年稳定运营，负荷相对平稳但有季节性（冬季供暖、夏季降温）。典型异常包括季节性负荷失常、异常停电等。',
            '居民用电': '受气温影响大，夏冬季节空调用电导致双高峰。工作日和周末差异明显。典型异常包括长期空置、异常高负荷等。',
            '非工业': '用电模式多样，负荷曲线不规则。典型异常包括突发高负荷、长期低负荷等。',
            '大工业用电': '连续生产，负荷曲线平稳且用电量巨大。受生产计划影响，月度波动较小。典型异常包括突然停产、负荷剧烈波动等。',
            '商业': '营业时间集中用电，节假日和周末负荷较高。典型异常包括非营业时间异常用电、季节性负荷失常等。',
            '农业生产': '季节性强，春夏季节负荷较高，秋冬季节负荷较低。受气候和种植周期影响显著。典型异常包括非种植季节高负荷、种植季节负荷异常低等。',
        }
        
        return characteristics_map.get(industry_name, '该行业具有特定的用电规律和特征。')
    
    def _generate_chapter2_by_industry(self, industry_groups, morandi, morandi_sequence):
        """
        第二章：生成分行业统计分析（11个行业循环）
        """
        chapter2_html = ""
        
        for idx, (industry_name, industry_data) in enumerate(industry_groups.items(), 1):
            if industry_data['total_customers'] == 0:
                continue
            
            # 生成该行业的3张图
            html_conf = self._generate_industry_confidence_chart(industry_data, industry_name, morandi)
            html_curve = self._generate_industry_load_curve(industry_data, industry_name, morandi)
            html_trigger = self._generate_industry_trigger_stats(industry_data, industry_name, morandi_sequence)
            
            # 组装HTML
            chapter2_html += f"""
            <div class="page-break"></div>
            <h3 class="section-title text-base font-bold text-slate-800 mb-4">2.{idx} {industry_name}行业分析</h3>
            
            <div class="grid grid-cols-1 gap-6 mb-6">
                <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-4">
                    <div class="text-[9px] font-bold text-slate-400 uppercase mb-2">置信度分布</div>
                    {html_conf}
                </div>
                <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-4">
                    <div class="text-[9px] font-bold text-slate-400 uppercase mb-2">典型负荷曲线</div>
                    {html_curve}
                </div>
                <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-4">
                    <div class="text-[9px] font-bold text-slate-400 uppercase mb-2">异常触发统计</div>
                    {html_trigger}
                </div>
            </div>
            """
        
        return chapter2_html
    
    def _generate_chapter3_cross_industry(self, industry_groups, morandi_sequence):
        """
        第三章：生成跨行业对比分析
        """
        # 1. 异常率对比柱状图 - 改用go.Bar确保数据格式正确
        compare_data = []
        for ind_name, data in industry_groups.items():
            rate = (data['anomaly_count'] / data['total_customers'] * 100) if data['total_customers'] > 0 else 0
            compare_data.append({'行业': ind_name, '异常率': rate})
        
        df_compare = pd.DataFrame(compare_data).sort_values('异常率', ascending=False)
        
        # 使用 go.Bar 并转换为列表
        fig_rate = go.Figure(data=[
            go.Bar(
                x=df_compare['行业'].tolist(),
                y=df_compare['异常率'].tolist(),
                marker=dict(
                    color=df_compare['异常率'].tolist(),
                    colorscale=[[0, morandi_sequence[0]], [1, morandi_sequence[1]]],
                    showscale=False
                ),
                text=[f'{rate:.1f}%' for rate in df_compare['异常率'].tolist()],
                textposition='outside'
            )
        ])
        fig_rate.update_layout(
            title="各行业异常检出率对比",
            xaxis_title="行业",
            yaxis_title="异常率 (%)",
            height=400, 
            showlegend=False, 
            margin=dict(l=10, r=10, t=40, b=10)
        )
        html_rate = fig_rate.to_html(full_html=False, include_plotlyjs=False, div_id='rate_compare')
        
        # 2. 11条负荷曲线叠加
        fig_curves = go.Figure()
        
        for i, (ind_name, data) in enumerate(industry_groups.items()):
            industry_customer_ids = [r.customer_id for r in data['customers']]
            industry_df = self.raw_df[self.raw_df['customer_id'].isin(industry_customer_ids)]
            monthly_avg = industry_df.groupby('month')['有功总电量'].mean()
            
            # 转换为列表确保 JSON 序列化
            fig_curves.add_trace(go.Scatter(
                x=monthly_avg.index.tolist(),
                y=monthly_avg.values.tolist(),
                name=ind_name,
                line=dict(width=2, color=morandi_sequence[i % len(morandi_sequence)])
            ))
        
        fig_curves.update_layout(
            title="各行业负荷曲线对比",
            xaxis_title="月份",
            yaxis_title="平均电量 (kWh)",
            height=450,
            margin=dict(l=10, r=10, t=40, b=10)
        )
        html_curves = fig_curves.to_html(full_html=False, include_plotlyjs=False, div_id='curves_compare')
        
        # 组装HTML
        chapter3_html = f"""
        <div class="page-break"></div>
        <h2 class="section-title text-base font-bold text-slate-800 mb-4">第三章：跨行业对比分析</h2>
        
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-4">
                <div class="text-[9px] font-bold text-slate-400 uppercase mb-2">异常率对比</div>
                {html_rate}
            </div>
            <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-4">
                <div class="text-[9px] font-bold text-slate-400 uppercase mb-2">负荷曲线叠加</div>
                {html_curves}
            </div>
        </div>
        """
        
        return chapter3_html
    
    def _generate_industry_title_page(self, industry_name, industry_data):
        """
        第四章：生成行业标题页
        """
        characteristics = self._get_industry_characteristics(industry_name)
        
        total = industry_data['total_customers']
        anomaly = industry_data['anomaly_count']
        high_risk = industry_data['high_risk_count']
        rate = (anomaly / total * 100) if total > 0 else 0
        
        title_page = f"""
        <div class="page-break bg-slate-50 p-8 rounded-2xl border-2 border-slate-200 mb-6">
            <h3 class="text-2xl font-bold text-slate-800 mb-4">{industry_name}行业</h3>
            
            <div class="bg-white p-4 rounded-xl mb-4">
                <div class="text-sm font-bold text-slate-600 mb-2">行业特点</div>
                <p class="text-xs text-slate-500 leading-relaxed">{characteristics}</p>
            </div>
            
            <div class="grid grid-cols-4 gap-4">
                <div class="bg-white p-3 rounded-xl text-center">
                    <div class="text-[10px] text-slate-400 mb-1">客户总数</div>
                    <div class="text-2xl font-bold text-slate-800">{total}</div>
                </div>
                <div class="bg-white p-3 rounded-xl text-center">
                    <div class="text-[10px] text-rose-400 mb-1">异常客户</div>
                    <div class="text-2xl font-bold text-rose-600">{anomaly}</div>
                </div>
                <div class="bg-white p-3 rounded-xl text-center">
                    <div class="text-[10px] text-amber-400 mb-1">高风险</div>
                    <div class="text-2xl font-bold text-amber-600">{high_risk}</div>
                </div>
                <div class="bg-white p-3 rounded-xl text-center">
                    <div class="text-[10px] text-emerald-400 mb-1">异常率</div>
                    <div class="text-2xl font-bold text-emerald-600">{rate:.1f}%</div>
                </div>
            </div>
        </div>
        """
        
        return title_page

    def create_report(self, for_pdf=False):
        """创建结构化HTML报告 - V7.0分行业架构版"""
        print("正在生成分行业架构报告 (V7.0)...")
        
        from jinja2 import Template
        template_path = os.path.join('anomaly_detection_engine', 'templates', 'anomaly_report_template.html')
        with open(template_path, 'r', encoding='utf-8') as f:
            template = Template(f.read())

        morandi = {
            'sage': '#B4BDB0', 'rose': '#D6A6A6', 'slate': '#9BA5B1', 'sand': '#D9C5B2',
            'clay': '#A89081', 'bg': '#F2F0EB', 'text': '#5B5B5B', 'emerald': '#A3B18A'
        }
        morandi_sequence = [morandi['slate'], morandi['rose'], morandi['sage'], morandi['sand'], morandi['clay'], morandi['emerald']]

        # 1. 按行业分组（核心：确保只包含选中的行业）
        industry_groups = self._group_by_industry()
        print(f"发现 {len(industry_groups)} 个行业分组")
        
        # 2. 重新计算顶部统计卡片（基于筛选后的分组）
        total_customers = sum(g['total_customers'] for g in industry_groups.values())
        anomaly_count = sum(g['anomaly_count'] for g in industry_groups.values())
        high_risk_count = sum(g['high_risk_count'] for g in industry_groups.values())
        
        anomaly_rate = (anomaly_count / total_customers * 100) if total_customers > 0 else 0
        high_risk_rate = (high_risk_count / anomaly_count * 100) if anomaly_count > 0 else 0
        
        # === 第一章：执行摘要 ===
        industry_table_html = self._generate_industry_table_html(industry_groups)
        
        # === 第二章：分行业统计分析 ===
        chapter2_html = self._generate_chapter2_by_industry(industry_groups, morandi, morandi_sequence)
        
        # === 第三章：跨行业对比 ===
        chapter3_html = self._generate_chapter3_cross_industry(industry_groups, morandi_sequence)
        
        # === 第四章：分行业诊断 ===
        chapter4_html = ""
        
        # Plotly.js 已在 HTML 模板的 <head> 中加载，无需重复注入
        
        for industry_name, industry_data in industry_groups.items():
            if industry_data['anomaly_count'] == 0:
                continue
            
            # 行业标题页
            title_page = self._generate_industry_title_page(industry_name, industry_data)
            chapter4_html += title_page
            
            # 该行业所有异常客户的诊断卡片
            for r in sorted(industry_data['anomalies'], key=lambda x: x.anomaly_score, reverse=True):
                cust_df = self.raw_df[self.raw_df['customer_id'] == r.customer_id].sort_values('month')
                if cust_df.empty:
                    continue
                
                profile = cust_df.iloc[0].to_dict()
                
                # 计算特征值
                # 处理数据缺失或异常情况
                total_consumption = cust_df['有功总电量'].sum()
                total_fee = cust_df['总电费'].sum()
                peak_consumption = cust_df['峰电量'].sum()
                valley_consumption = cust_df['谷电量'].sum()
                basic_fee = cust_df['基本电费'].sum()
                
                # 计算环比变化强度（对于只有1个月数据的情况，设置为0）
                mom_change = 0.0
                if len(cust_df) > 1:
                    mom_change = abs(cust_df['有功总电量'].diff()).mean() / (cust_df['有功总电量'].mean() + 1e-6)
                
                # 计算季节性指数（对于少于12个月数据的情况，设置为0）
                seasonal_index = 0.0
                if len(cust_df) == 12:
                    seasonal_index = cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6)
                
                current_values = {
                    '年度平均负荷': cust_df['有功总电量'].mean(),
                    '用电波动率': cust_df['有功总电量'].std() / (cust_df['有功总电量'].mean() + 1e-6),
                    '环比变化强度': mom_change,
                    '季节性指数': seasonal_index,
                    '峰电占比(%)': peak_consumption / (total_consumption + 1e-6) * 100 if total_consumption > 0 else 0.0,
                    '谷电占比(%)': valley_consumption / (total_consumption + 1e-6) * 100 if total_consumption > 0 else 0.0,
                    '平均单价': total_fee / (total_consumption + 1e-6) if total_consumption > 0 else 0.0,
                    '基本电费占比(%)': basic_fee / (total_fee + 1e-6) * 100 if total_fee > 0 else 0.0
                }
                
                # 处理可能的nan或inf值
                for key, value in current_values.items():
                    if pd.isna(value) or np.isinf(value):
                        current_values[key] = 0.0
                
                # 计算同行业参考值
                industry_customer_ids = self._get_industry_customers(industry_name)
                cat_df = self.raw_df[self.raw_df['customer_id'].isin(industry_customer_ids)]
                cat_by_customer = cat_df.groupby('customer_id')
                
                # 计算环比变化强度参考值（处理只有1个月数据的情况）
                def calculate_mom_change(x):
                    if len(x) > 1:
                        return abs(x.diff()).mean() / (x.mean() + 1e-6)
                    return 0.0
                
                # 计算季节性指数参考值（处理少于12个月数据的情况）
                def calculate_seasonal_index(x):
                    if len(x) == 12:
                        return x.std() / (x.mean() + 1e-6)
                    return 0.0
                
                # 计算峰电占比参考值（处理总电量为0的情况）
                def calculate_peak_ratio(customer_group):
                    total = customer_group['有功总电量'].sum()
                    peak = customer_group['峰电量'].sum()
                    return peak / (total + 1e-6) if total > 0 else 0.0
                
                # 计算谷电占比参考值（处理总电量为0的情况）
                def calculate_valley_ratio(customer_group):
                    total = customer_group['有功总电量'].sum()
                    valley = customer_group['谷电量'].sum()
                    return valley / (total + 1e-6) if total > 0 else 0.0
                
                # 计算平均单价参考值（处理总电量为0的情况）
                def calculate_unit_price(customer_group):
                    total = customer_group['有功总电量'].sum()
                    fee = customer_group['总电费'].sum()
                    return fee / (total + 1e-6) if total > 0 else 0.0
                
                # 计算基本电费占比参考值（处理总电费为0的情况）
                def calculate_basic_fee_ratio(customer_group):
                    total_fee = customer_group['总电费'].sum()
                    basic = customer_group['基本电费'].sum()
                    return basic / (total_fee + 1e-6) if total_fee > 0 else 0.0
                
                reference_values = {
                    '年度平均负荷': cat_df.groupby('customer_id')['有功总电量'].mean().mean(),
                    '用电波动率': cat_df.groupby('customer_id')['有功总电量'].apply(lambda x: x.std() / (x.mean() + 1e-6), include_groups=False).mean(),
                    '环比变化强度': cat_df.groupby('customer_id')['有功总电量'].apply(calculate_mom_change, include_groups=False).mean(),
                    '季节性指数': cat_df.groupby('customer_id')['有功总电量'].apply(calculate_seasonal_index, include_groups=False).mean(),
                    '峰电占比(%)': cat_by_customer.apply(calculate_peak_ratio, include_groups=False).mean() * 100,
                '谷电占比(%)': cat_by_customer.apply(calculate_valley_ratio, include_groups=False).mean() * 100,
                '平均单价': cat_by_customer.apply(calculate_unit_price, include_groups=False).mean(),
                '基本电费占比(%)': cat_by_customer.apply(calculate_basic_fee_ratio, include_groups=False).mean() * 100
                }
                
                # 处理可能的nan或inf值
                for key, value in reference_values.items():
                    if pd.isna(value) or np.isinf(value):
                        reference_values[key] = 0.0
                
                smart_exp = self._generate_smart_explanation(current_values, reference_values, industry_name)
                categories = list(current_values.keys())
                # 计算相对比例，确保参考值为0时不会出现除以零的情况
                current_r_ratio = []
                for k in categories:
                    if reference_values[k] > 0:
                        current_r_ratio.append(current_values[k] / reference_values[k])
                    else:
                        # 当参考值为0时，如果当前值也为0，则比例为1.0；否则为2.0（表示显著偏离）
                        current_r_ratio.append(1.0 if current_values[k] == 0 else 2.0)
                
                fig_radar = go.Figure()
                fig_radar.add_trace(go.Scatterpolar(r=[1.0]*len(categories)+[1.0], theta=categories+[categories[0]], fill='toself', name='同类基准', line=dict(color='#ADBC9F', dash='dash'), fillcolor='rgba(173, 188, 159, 0.1)'))
                fig_radar.add_trace(go.Scatterpolar(r=current_r_ratio+[current_r_ratio[0]], theta=categories+[categories[0]], fill='toself', name='当前客户', line=dict(color=morandi['rose'], width=3), fillcolor='rgba(214, 166, 166, 0.2)'))
                fig_radar.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, max(2.0, max(current_r_ratio)*1.1)], gridcolor="#EEE"), angularaxis=dict(gridcolor="#EEE")), height=260, margin=dict(l=40, r=40, t=20, b=20))
                html_radar = fig_radar.to_html(full_html=False, include_plotlyjs=False, div_id=f'radar_{industry_name}_{r.customer_id}')
                
                feature_table_html = "<table class='w-full text-[10px] text-left border-collapse'><thead><tr class='bg-slate-50 text-slate-500 uppercase tracking-wider'><th class='p-1 border-b font-bold'>特征</th><th class='p-1 border-b font-bold'>当前</th><th class='p-1 border-b font-bold'>均值</th><th class='p-1 border-b font-bold'>偏离</th><th class='p-1 border-b font-bold'>判定</th></tr></thead><tbody>"
                for k in categories:
                    dev = abs(current_values[k] - reference_values[k]) / (reference_values[k] + 1e-6) * 100
                    status = '⚠️异常' if dev > 20 else '✅正常'
                    color_class = 'text-rose-500 font-bold' if dev > 20 else 'text-emerald-600'
                    feature_table_html += f"<tr class='border-b border-slate-50 hover:bg-slate-50/50'><td class='p-1 font-medium text-slate-700'>{k}</td><td class='p-1 text-slate-600'>{current_values[k]:.2f}</td><td class='p-1 text-slate-400'>{reference_values[k]:.2f}</td><td class='p-1 text-slate-600'>{dev:.1f}%</td><td class='p-1 {color_class}'>{status}</td></tr>"
                feature_table_html += "</tbody></table>"
                
                cat_monthly_stats = cat_df.groupby('month')['有功总电量'].agg(['mean', lambda x: x.quantile(0.25), lambda x: x.quantile(0.75)]).reset_index()
                cat_monthly_stats.columns = ['month', 'mean', 'q25', 'q75']
                fig_curve = go.Figure()
                # 转换为列表确保 JSON 序列化
                fig_curve.add_trace(go.Scatter(x=cat_monthly_stats['month'].tolist() + cat_monthly_stats['month'].tolist()[::-1], y=cat_monthly_stats['q75'].tolist() + cat_monthly_stats['q25'].tolist()[::-1], fill='toself', fillcolor='rgba(200, 200, 200, 0.15)', line=dict(width=0), name='波动范围', hoverinfo='skip'))
                fig_curve.add_trace(go.Scatter(x=cat_monthly_stats['month'].tolist(), y=cat_monthly_stats['mean'].tolist(), name='同类平均', line=dict(dash='dash', color='#94A3B8', width=1.5)))
                fig_curve.add_trace(go.Scatter(x=cust_df['month'].tolist(), y=cust_df['有功总电量'].tolist(), name='当前客户', line=dict(color=morandi['rose'], width=3)))
                fig_curve.update_layout(height=220, margin=dict(l=10, r=10, t=10, b=10), showlegend=False, xaxis=dict(gridcolor="#F1F5F9"), yaxis=dict(gridcolor="#F1F5F9"))
                html_curve = fig_curve.to_html(full_html=False, include_plotlyjs=False, div_id=f'curve_{industry_name}_{r.customer_id}')
                
                chapter4_html += f"""
                <div class="diagnosis-card bg-white rounded-2xl shadow-sm border border-slate-100 mb-4 overflow-hidden break-inside-avoid">
                    <div class="bg-slate-50/50 px-6 py-2 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2">
                        <div class="flex items-center gap-3">
                            <div class="text-base font-bold text-slate-800 tracking-tight">{r.customer_id}</div>
                            <div class="text-[9px] text-slate-400 uppercase tracking-[0.1em] font-bold">{industry_name} • {profile.get('电压等级')}</div>
                        </div>
                        <div class="flex items-center gap-4">
                            <div class="flex items-center gap-2">
                                <span class="text-[9px] text-slate-400 font-bold uppercase tracking-wider">异常得分</span>
                                <span class="px-2 py-0.5 bg-rose-50 text-rose-600 rounded-full text-[10px] font-bold border border-rose-100">{r.anomaly_score:.3f}</span>
                            </div>
                            <div class="h-3 w-px bg-slate-200"></div>
                            <div class="text-[10px] text-slate-600"><b>年度总电量:</b> <span class="font-mono ml-1">{cust_df['有功总电量'].sum():,.0f} kWh</span></div>
                            <div class="text-[10px] text-slate-600"><b>年度总电费:</b> <span class="font-mono ml-1">¥{cust_df['总电费'].sum():,.2f}</span></div>
                        </div>
                    </div>
                    
                    <div class="px-6 py-3">
                        <div class="bg-slate-50/30 border-l-4 border-slate-200 p-2 mb-3 text-[11px] text-slate-600 leading-relaxed italic rounded-r-lg">
                            {smart_exp}
                        </div>
                        
                        <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-3">
                            <div class="chart-container">
                                <div class="text-[9px] font-bold text-slate-400 uppercase mb-1 tracking-[0.1em]">📊 特征值对比表</div>
                                {feature_table_html}
                            </div>
                            <div class="chart-container">
                                <div class="text-[9px] font-bold text-slate-400 uppercase mb-1 tracking-[0.1em] text-center">🎯 维度偏离雷达图</div>
                                {html_radar}
                            </div>
                        </div>
                        
                        <div class="border-t border-slate-50 pt-3 chart-container">
                            <div class="text-[9px] font-bold text-slate-400 uppercase mb-1 tracking-[0.1em]">📈 年度负荷曲线对比 (含 P25-P75 范围)</div>
                            {html_curve}
                        </div>
                    </div>
                </div>
                """

        # 生成筛选提示信息
        if self.selected_industries:
            industry_filter_hint = f"已筛选 {len(self.selected_industries)} 个行业：{', '.join(self.selected_industries)}"
        else:
            industry_filter_hint = f"全量检测 ({len(industry_groups)} 个行业)"
        
        full_html = template.render(
            total_customers=total_customers,
            anomaly_count=anomaly_count,
            high_risk_count=high_risk_count,
            anomaly_rate=f"{anomaly_rate:.1f}",
            high_risk_rate=f"{high_risk_rate:.1f}",
            industry_filter_hint=industry_filter_hint,
            industry_table_html=industry_table_html,
            chapter2_html=chapter2_html,
            chapter3_html=chapter3_html,
            chapter4_html=chapter4_html,
            generation_time=datetime.now().strftime('%Y-%m-%d %H:%M')
        )
        
        with open(self.output_file, 'w', encoding='utf-8-sig') as f:
            f.write(full_html)
        print(f"分行业架构报告已生成: {self.output_file}")

    @staticmethod
    def get_available_industries(dataset_dir: str, by_category: bool = False) -> dict:
        """
        获取数据集中所有可用的行业类型
        """
        # 先尝试从industry_mapping.json读取
        mapping_path = os.path.join(dataset_dir, 'industry_mapping.json')
        if os.path.exists(mapping_path):
            try:
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    mapping = json.load(f)
                
                industry_names = set()
                user_categories = set()
                category_to_industries = {}
                
                for customer_id, info in mapping.items():
                    ind_name = info.get('industry_name')
                    user_cat = info.get('user_category')
                    
                    if ind_name:
                        industry_names.add(ind_name)
                    if user_cat:
                        user_categories.add(user_cat)
                        if user_cat not in category_to_industries:
                            category_to_industries[user_cat] = set()
                        if ind_name:
                            category_to_industries[user_cat].add(ind_name)
                
                if by_category:
                    return {cat: sorted(list(inds)) for cat, inds in category_to_industries.items()}
                else:
                    return {
                        'industry_names': sorted(list(industry_names)),
                        'user_categories': sorted(list(user_categories)),
                        'industry_count': len(industry_names),
                        'category_count': len(user_categories)
                    }
            except Exception as e:
                print(f"读取industry_mapping.json失败: {e}，尝试从CSV读取")
        
        # 从CSV文件读取行业信息
        industry_names = set()
        user_categories = set()
        
        if os.path.exists(dataset_dir):
            for customer_id in os.listdir(dataset_dir):
                customer_path = os.path.join(dataset_dir, customer_id)
                if not os.path.isdir(customer_path):
                    continue
                for month in os.listdir(customer_path):
                    profile_path = os.path.join(customer_path, month, '用户档案.csv')
                    if os.path.exists(profile_path):
                        try:
                            import pandas as pd
                            temp_df = pd.read_csv(profile_path, encoding='utf-8')
                            if not temp_df.empty:
                                # 尝试从不同列名读取行业信息
                                for col in ['用电类别', '行业类别', '行业', '类别']:
                                    if col in temp_df.columns:
                                        industry = temp_df.iloc[0].get(col)
                                        if industry and isinstance(industry, str):
                                            industry_names.add(industry)
                                            user_categories.add(industry)
                                            break
                        except Exception as e:
                            print(f"加载 {profile_path} 失败: {e}")
        
        if by_category:
            return {cat: [cat] for cat in sorted(list(user_categories))}
        else:
            return {
                'industry_names': sorted(list(industry_names)),
                'user_categories': sorted(list(user_categories)),
                'industry_count': len(industry_names),
                'category_count': len(user_categories)
            }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='综合异常检测可视化工具')
    parser.add_argument('--no-cache', action='store_true', help='强制重新运行异常检测，不使用缓存')
    parser.add_argument('--dataset', type=str, 
                       default='anomaly_detection_engine/mock_data/single_month_data', 
                       help='数据集目录')
    parser.add_argument('--industries', type=str, nargs='+', 
                       help='指定要检测的行业类型（多个行业用空格分隔），不指定则检测全部')
    parser.add_argument('--list-industries', action='store_true', 
                       help='列出数据集中所有可用的行业类型')
    
    args = parser.parse_args()
    
    # 如果只是查询行业列表
    if args.list_industries:
        industries = ComprehensiveVisualizer.get_available_industries(args.dataset)
        print(f"\n数据集 {args.dataset} 中包含以下行业类型：")
        
        # 检查返回的数据结构
        if isinstance(industries, dict):
            # 如果是字典格式，显示具体行业名
            industry_names = industries.get('industry_names', [])
            user_categories = industries.get('user_categories', [])
            
            if industry_names:
                print("细分行业：")
                for i, ind in enumerate(industry_names, 1):
                    print(f"  {i}. {ind}")
                print(f"\n共 {len(industry_names)} 个细分行业")
            else:
                print("用电类别：")
                for i, ind in enumerate(user_categories, 1):
                    print(f"  {i}. {ind}")
                print(f"\n共 {len(user_categories)} 个用电类别")
        else:
            # 如果是列表格式
            for i, ind in enumerate(industries, 1):
                print(f"  {i}. {ind}")
            print(f"\n共 {len(industries)} 个行业类型")
        
        print(f"\n使用示例：")
        if isinstance(industries, dict):
            industry_names = industries.get('industry_names', [])
            if industry_names:
                print(f"  python comprehensive_visualizer.py --industries \"{industry_names[0]}\" \"{industry_names[1] if len(industry_names) > 1 else industry_names[0]}\"")
            else:
                user_categories = industries.get('user_categories', [])
                if user_categories:
                    print(f"  python comprehensive_visualizer.py --industries \"{user_categories[0]}\" \"{user_categories[1] if len(user_categories) > 1 else user_categories[0]}\"")
        else:
            print(f"  python comprehensive_visualizer.py --industries \"{industries[0]}\" \"{industries[1] if len(industries) > 1 else industries[0]}\"")
        sys.exit(0)
    
    # 如果指定了 --no-cache，则 use_cache 为 False
    use_cache = not args.no_cache
    
    # 如果指定了行业筛选
    selected_industries = args.industries if args.industries else None
    if selected_industries:
        print(f"\n仅检测以下行业：{', '.join(selected_industries)}")
    
    visualizer = ComprehensiveVisualizer(
        dataset_dir=args.dataset, 
        use_cache=use_cache,
        selected_industries=selected_industries
    )
    visualizer.create_report()


