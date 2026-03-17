# export_reports.py

import os
import json
import argparse
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from data_manager import DataManager
from flask import Flask, render_template
import sys

# 初始化 Flask 用于渲染模板
app = Flask(__name__, template_folder='templates')

# 添加上下文处理器，注册datetime模块为全局变量
@app.context_processor
def inject_datetime():
    import datetime
    return {'datetime': datetime}

class ReportExporter:
    def __init__(self, config_path="config.ini"):
        self.data_manager = DataManager(config_path)
        self.output_dir = self.data_manager.output_dir
        self.export_dir = os.path.join(self.output_dir, "exported")
        if not os.path.exists(self.export_dir):
            os.makedirs(self.export_dir)

    def _load_json(self, filepath):
        if not os.path.exists(filepath):
            return None
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content.startswith('```json'):
                    content = content[7:]
                if content.startswith('```'):
                    content = content[3:]
                if content.endswith('```'):
                    content = content[:-3]
                return json.loads(content)
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            return None

    def export_to_html(self, report_data, template_name, output_filename, **kwargs):
        with app.app_context():
            rendered = render_template(template_name, report=report_data, **kwargs)
            output_path = os.path.join(self.export_dir, output_filename)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(rendered)
            print(f"Exported HTML: {output_path}")
            return output_path

    def _set_font(self, run, font_name='仿宋_GB2312', font_size=Pt(12)):
        from docx.oxml.ns import qn
        run.font.name = font_name
        run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
        run.font.size = font_size

    def export_to_docx(self, report_data, report_type, output_filename):
        doc = Document()
        
        if report_type == 'audit':
            self._build_audit_docx(doc, report_data)
        elif report_type == 'profile':
            self._build_profile_docx(doc, report_data)
        elif report_type == 'summary':
            self._build_summary_docx(doc, report_data)
            
        output_path = os.path.join(self.export_dir, output_filename)
        doc.save(output_path)
        print(f"Exported DOCX: {output_path}")
        return output_path

    def _build_audit_docx(self, doc, data):
        customer_id = data.get('customer_id', data.get('customer_info', {}).get('customer_name', '未知客户'))
        month_str = data.get('month_str', data.get('customer_info', {}).get('audit_month', 'N/A'))
        
        title = doc.add_heading(f"电费审计报告 - {customer_id}", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            self._set_font(run, font_size=Pt(18))
        
        p = doc.add_paragraph(f"审计月份: {month_str}")
        for run in p.runs: self._set_font(run)
        p = doc.add_paragraph(f"生成日期: {datetime.now().strftime('%Y-%m-%d')}")
        for run in p.runs: self._set_font(run)
        
        doc.add_heading('一、 审计结论', level=1)
        for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
        
        conclusion = data.get('overall_conclusion', {})
        p = doc.add_paragraph(f"总体结论: {conclusion.get('status', 'N/A')}")
        for run in p.runs: self._set_font(run)
        p = doc.add_paragraph(f"主要问题: {conclusion.get('main_issue', '无')}")
        for run in p.runs: self._set_font(run)
        p = doc.add_paragraph(f"建议: {conclusion.get('suggestion', '无')}")
        for run in p.runs: self._set_font(run)
        
        doc.add_heading('二、 审计发现明细', level=1)
        for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
        
        findings = data.get('audit_findings', [])
        if findings:
            table = doc.add_table(rows=1, cols=4)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            headers = ['审计项目', '发现', '结论', '数值对比']
            for i, h in enumerate(headers):
                hdr_cells[i].text = h
                for p in hdr_cells[i].paragraphs:
                    for run in p.runs: self._set_font(run, font_size=Pt(11))
            
            for f in findings:
                row_cells = table.add_row().cells
                row_cells[0].text = str(f.get('item', ''))
                row_cells[1].text = str(f.get('finding', ''))
                row_cells[2].text = str(f.get('conclusion', ''))
                val_text = ""
                if f.get('bill_value'): val_text += f"账单: {f['bill_value']}\n"
                if f.get('calculated_value'): val_text += f"计算: {f['calculated_value']}"
                row_cells[3].text = val_text
                for cell in row_cells:
                    for p in cell.paragraphs:
                        for run in p.runs: self._set_font(run, font_size=Pt(10))
        else:
            p = doc.add_paragraph("未发现显著风险点。")
            for run in p.runs: self._set_font(run)

    def _build_profile_docx(self, doc, data):
        customer_id = data.get('customer_id', '未知客户')
        title = doc.add_heading(f"客户画像报告 - {customer_id}", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            self._set_font(run, font_size=Pt(18))
        
        doc.add_heading('一、 客户基本信息', level=1)
        for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
        
        details = data.get('customer_details', [])
        for detail in details:
            p = doc.add_paragraph(f"{detail.get('field', detail.get('label', ''))}: {detail.get('value', '')}")
            for run in p.runs: self._set_font(run)
            
        doc.add_heading('二、 历史审计汇总', level=1)
        for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
        
        history = data.get('historical_summary', [])
        if history:
            table = doc.add_table(rows=1, cols=3)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            headers = ['月份', '合规状态', '主要问题']
            for i, h in enumerate(headers):
                hdr_cells[i].text = h
                for p in hdr_cells[i].paragraphs:
                    for run in p.runs: self._set_font(run, font_size=Pt(11))
            
            for h in history:
                row_cells = table.add_row().cells
                row_cells[0].text = str(h.get('month', ''))
                row_cells[1].text = str(h.get('status', ''))
                row_cells[2].text = str(h.get('main_issue', h.get('issues', '')))
                for cell in row_cells:
                    for p in cell.paragraphs:
                        for run in p.runs: self._set_font(run, font_size=Pt(10))

        # 注入所有月度报告数据
        monthly_reports = data.get('all_monthly_reports', [])
        if monthly_reports:
            doc.add_page_break()
            doc.add_heading('三、 详细月度审计报告', level=1)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
            
            for report in monthly_reports:
                self._build_audit_docx(doc, report)
                p = doc.add_paragraph("-" * 20)
                for run in p.runs: self._set_font(run)

    def _build_summary_docx(self, doc, data):
        title = doc.add_heading("系统审计总结报告", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            self._set_font(run, font_size=Pt(18))
        
        p = doc.add_paragraph(f"报告周期: {data.get('report_period', 'N/A')}")
        for run in p.runs:
            self._set_font(run)
        
        # 添加核心发现汇总表
        doc.add_heading('核心发现与问题汇总', level=1)
        for run in doc.paragraphs[-1].runs:
            self._set_font(run, font_size=Pt(14))
        
        # 构建汇总表数据
        summary_rows = []
        customers_data = data.get('all_customers_data', [])
        for customer_profile in customers_data:
            customer_id = customer_profile.get('customer_id', '未知客户')
            for monthly_report in customer_profile.get('all_monthly_reports', []):
                month_str = monthly_report.get('month_str', monthly_report.get('customer_info', {}).get('audit_month', 'N/A'))
                findings = monthly_report.get('audit_findings', [])
                
                for f in findings:
                    conclusion = f.get('conclusion', '')
                    if '正常' not in conclusion and '合规' not in conclusion and '无误' not in conclusion:
                        summary_rows.append({
                            'customer': customer_id,
                            'month': month_str,
                            'item': f.get('item', ''),
                            'finding': f.get('finding', ''),
                            'conclusion': conclusion
                        })
        
        if summary_rows:
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            headers = ['客户', '月份', '审计项目', '发现', '结论']
            for i, header in enumerate(headers):
                hdr_cells[i].text = header
                for paragraph in hdr_cells[i].paragraphs:
                    for run in paragraph.runs:
                        self._set_font(run, font_size=Pt(11))
                        run.bold = True
            
            for row_data in summary_rows:
                row_cells = table.add_row().cells
                row_cells[0].text = row_data['customer']
                row_cells[1].text = row_data['month']
                row_cells[2].text = row_data['item']
                row_cells[3].text = row_data['finding']
                row_cells[4].text = row_data['conclusion']
                
                for cell in row_cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            self._set_font(run, font_size=Pt(10))
        else:
            p = doc.add_paragraph("本次审计未发现显著问题。")
            for run in p.runs:
                self._set_font(run)
        
        doc.add_heading('一、 整体评估', level=1)
        for run in doc.paragraphs[-1].runs:
            self._set_font(run, font_size=Pt(14))
        
        overall = data.get('overall_assessment', {})
        p = doc.add_paragraph(f"已审计客户总数: {overall.get('total_customers_audited', '0')}")
        for run in p.runs:
            self._set_font(run)
        p = doc.add_paragraph(f"存在合规问题客户数: {overall.get('customers_with_compliance_issues', '0')}")
        for run in p.runs:
            self._set_font(run)
        p = doc.add_paragraph(f"总体结论: {data.get('conclusion', '')}")
        for run in p.runs:
            self._set_font(run)

        # 注入交叉客户分析
        cross_analysis = data.get('cross_customer_analysis', {})
        if cross_analysis:
            doc.add_heading('二、 交叉客户分析', level=1)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
            
            doc.add_heading('2.1 系统性风险', level=2)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(13))
            for risk in cross_analysis.get('systemic_risks_identified', []):
                p = doc.add_paragraph(risk, style='List Bullet')
                for run in p.runs: self._set_font(run)
            
            doc.add_heading('2.2 普遍违规行为', level=2)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(13))
            violations = cross_analysis.get('common_violations', [])
            if violations:
                table = doc.add_table(rows=1, cols=3)
                table.style = 'Table Grid'
                hdr_cells = table.rows[0].cells
                headers = ['违规类型', '普遍性', '受影响客户']
                for i, h in enumerate(headers):
                    hdr_cells[i].text = h
                    for p in hdr_cells[i].paragraphs:
                        for run in p.runs: self._set_font(run, font_size=Pt(11))
                
                for v in violations:
                    row_cells = table.add_row().cells
                    row_cells[0].text = str(v.get('violation_type', ''))
                    row_cells[1].text = str(v.get('prevalence', ''))
                    row_cells[2].text = ", ".join(v.get('affected_customers', []))
                    for cell in row_cells:
                        for p in cell.paragraphs:
                            for run in p.runs: self._set_font(run, font_size=Pt(10))

        # 注入改进建议
        recs = data.get('recommendations', {})
        if recs:
            doc.add_heading('三、 政策与系统改进建议', level=1)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(14))
            
            doc.add_heading('3.1 立即行动建议', level=2)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(13))
            for action in recs.get('immediate_actions', []):
                p = doc.add_paragraph(action, style='List Bullet')
                for run in p.runs: self._set_font(run)
                
            doc.add_heading('3.2 流程改进建议', level=2)
            for run in doc.paragraphs[-1].runs: self._set_font(run, font_size=Pt(13))
            for action in recs.get('process_improvements', []):
                p = doc.add_paragraph(action, style='List Bullet')
                for run in p.runs: self._set_font(run)

        # 注入所有客户数据
        customers_data = data.get('all_customers_data', [])
        if customers_data:
            doc.add_page_break()
            doc.add_heading('四、 详细客户审计结果', level=1)
            for profile in customers_data:
                self._build_profile_docx(doc, profile)
                doc.add_page_break()

    def run_export(self, export_type, format, customer_id=None, month_str=None):
        if export_type == 'single_month':
            report_path = os.path.join(self.output_dir, customer_id, month_str)
            files = [f for f in os.listdir(report_path) if f.startswith('audit_report_R') and f.endswith('.json')]
            if not files: return None
            latest_file = sorted(files)[-1]
            data = self._load_json(os.path.join(report_path, latest_file))
            if not data: return None
            
            if format == 'html':
                return self.export_to_html(data, 'audit_report_template.html', f"audit_{customer_id}_{month_str}.html", customer_id=customer_id, month_str=month_str)
            else:
                return self.export_to_docx(data, 'audit', f"audit_{customer_id}_{month_str}.docx")

        elif export_type == 'single_user':
            # 导出画像
            profile_path = os.path.join(self.output_dir, customer_id, 'summary', 'customer_profile.json')
            data = self._load_json(profile_path)
            if data:
                # 注入所有月度报告数据
                data['all_monthly_reports'] = self._get_all_monthly_reports(customer_id)
                if format == 'html':
                    return self.export_to_html(data, 'customer_profile_template.html', f"profile_{customer_id}.html", customer_id=customer_id)
                else:
                    return self.export_to_docx(data, 'profile', f"profile_{customer_id}.docx")
            
        elif export_type == 'all_users':
            summary_path = os.path.join(self.output_dir, 'system_summary_report.json')
            data = self._load_json(summary_path)
            if data:
                # 注入所有客户的所有报告
                data['all_customers_data'] = self._get_all_customers_data()
                if format == 'html':
                    return self.export_to_html(data, 'system_summary_template.html', "system_summary.html")
                else:
                    return self.export_to_docx(data, 'summary', "system_summary.docx")
        return None

    def _get_all_monthly_reports(self, customer_id):
        reports = []
        customer_path = os.path.join(self.output_dir, customer_id)
        if not os.path.exists(customer_path): return reports
        
        months = [d for d in os.listdir(customer_path) if os.path.isdir(os.path.join(customer_path, d)) and d != 'summary']
        for month in sorted(months):
            month_path = os.path.join(customer_path, month)
            files = [f for f in os.listdir(month_path) if f.startswith('audit_report_R') and f.endswith('.json')]
            if files:
                latest_file = sorted(files)[-1]
                report_data = self._load_json(os.path.join(month_path, latest_file))
                if report_data:
                    # 确保报告数据包含必要的字段
                    if 'month_str' not in report_data:
                        report_data['month_str'] = month
                    if 'overall_conclusion' not in report_data:
                        report_data['overall_conclusion'] = {}
                    if 'audit_findings' not in report_data:
                        report_data['audit_findings'] = []
                    reports.append(report_data)
        return reports

    def _get_all_customers_data(self):
        all_data = []
        customers = [d for d in os.listdir(self.output_dir) if os.path.isdir(os.path.join(self.output_dir, d)) and d != 'exported']
        for cid in sorted(customers):
            profile_path = os.path.join(self.output_dir, cid, 'summary', 'customer_profile.json')
            profile_data = self._load_json(profile_path)
            if profile_data:
                # 修复：使用 all_monthly_reports 以匹配 _build_profile_docx 中的字段名
                profile_data['all_monthly_reports'] = self._get_all_monthly_reports(cid)
                # 确保报告数据包含必要的字段
                if 'customer_id' not in profile_data:
                    profile_data['customer_id'] = cid
                if 'customer_details' not in profile_data:
                    profile_data['customer_details'] = []
                if 'historical_summary' not in profile_data:
                    profile_data['historical_summary'] = []
                if 'risk_analysis' not in profile_data:
                    profile_data['risk_analysis'] = []
                if 'optimization_suggestions' not in profile_data:
                    profile_data['optimization_suggestions'] = []
                all_data.append(profile_data)
        return all_data

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export audit reports to HTML or DOCX")
    parser.add_argument("--type", choices=['single_month', 'single_user', 'all_users'], required=True)
    parser.add_argument("--format", choices=['html', 'docx'], required=True)
    parser.add_argument("--customer", help="Customer ID")
    parser.add_argument("--month", help="Month string (YYYYMM)")
    
    args = parser.parse_args()
    exporter = ReportExporter()
    exporter.run_export(args.type, args.format, args.customer, args.month)
