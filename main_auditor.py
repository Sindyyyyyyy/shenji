# main_auditor.py

import os
from llm_client import LLMClient
from data_manager import DataManager
from auditor_agent import AuditorAgent, REAUDIT_FLAG, MAX_AUDIT_ROUNDS
import time
import json 
from datetime import datetime
import configparser # 新增导入

class MainAuditor:
    """
    电费审计系统的主控程序，负责流程编排和自我纠错循环。
    """
    def __init__(self, config_path="config.ini", status_callback=None, agent_status_callback=None):
        self.config_path = config_path
        self.status_callback = status_callback if status_callback else lambda msg, agent=None, status_type="INFO": print(f"[{status_type}] {msg}")
        self.agent_status_callback = agent_status_callback if agent_status_callback else lambda name, status: print(f"{name}: {status}")
        
        # --- 新增：读取审计设置 ---
        self.config = configparser.ConfigParser()
        # 确保读取 config_path，而不是硬编码的路径
        if not self.config.read(config_path, encoding='utf-8'):
            raise FileNotFoundError(f"未找到配置文件: {config_path}")
            
        # 从配置文件中读取设置，提供 fallback 默认值
        self.enable_review = self.config.getboolean('AUDIT_SETTINGS', 'ENABLE_REVIEW_AGENT', fallback=True)
        self.enable_consistency = self.config.getboolean('AUDIT_SETTINGS', 'ENABLE_CONSISTENCY_CHECK', fallback=True)
        self.max_rounds = self.config.getint('AUDIT_SETTINGS', 'MAX_AUDIT_ROUNDS', fallback=3)
        
        # 读取运行模式 (LLM 或 RULE)
        self.audit_mode = self.config.get('SYSTEM_SETTINGS', 'AUDIT_MODE', fallback='RULE').upper()
        # ---------------------------
        
        try:
            self.status_callback("正在初始化数据管理器...")
            self.data_manager = DataManager(config_path)

            # 根据审计模式决定是否初始化 LLMClient
            if self.audit_mode == "LLM":
                self.status_callback("正在初始化 LLM 客户端...")
                self.llm_client = LLMClient(config_path)
            else:
                self.status_callback("当前为规则模式，跳过 LLM 客户端初始化。")
                self.llm_client = None  # 设置为 None

            # 传入配置给 AuditorAgent，以便它知道是否执行复审
            self.auditor_agent = AuditorAgent(
                self.llm_client, 
                self.data_manager, 
                self.status_callback, 
                self.agent_status_callback,
                enable_review=self.enable_review, # 传递给 AuditorAgent
                audit_mode=self.audit_mode
            )
            self.all_audit_results = {} 
        except Exception as e:
            self.status_callback(f"初始化失败: {e}", status_type="ERROR")
            raise

    def _get_audit_targets(self):
        """获取所有待审计的目标 (customer_id, month_str)"""
        targets = self.data_manager.get_all_audit_targets()
        if not targets:
            self.status_callback("未找到任何待审计的客户数据。", status_type="WARNING")
        return targets

    def get_available_targets(self):
        """获取所有可用的客户和月份组合，以及客户列表"""
        targets = self.data_manager.get_all_audit_targets()
        
        customer_months = {}
        for customer_id, month_str in targets:
            if customer_id not in customer_months:
                customer_months[customer_id] = []
            customer_months[customer_id].append(month_str)
            
        return customer_months

    # --- 核心流程拆分 ---

    def run_single_audit(self, customer_id, month_str):
        """
        执行单个客户和月份的审计。
        """
        self.status_callback(f"开始单次审计: 客户 {customer_id}, 月份 {month_str}")
        
        # 1. 执行审计 (强制使用 R1)
        # 注意：单次审计不涉及跨月校验，因此 reaudit_context 为 None
        report_json_str = self.auditor_agent.perform_audit(customer_id, month_str, reaudit_context=None) 
        
        if report_json_str and isinstance(report_json_str, str) and report_json_str.strip():
            # 2. 保存报告 (使用 R1 覆盖)
            output_path = self.data_manager.get_output_path(customer_id, month_str, "audit_report_R1.json")
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report_json_str)
            self.status_callback(f"报告已保存至: {os.path.basename(output_path)}", status_type="SUCCESS")
            return True
        
        self.status_callback(f"单次审计失败: LLM 返回空或解析错误。", status_type="ERROR")
        return False

    def run_customer_profile(self, customer_id, audit_all_months=False):
        """
        生成单个客户的画像报告。
        :param audit_all_months: 是否先对未审计的月份进行补充审计。
        """
        self.status_callback(f"开始生成客户 {customer_id} 画像 (补充审计: {audit_all_months})...")
        
        all_targets = self.get_available_targets()
        customer_months = all_targets.get(customer_id, [])
        if not customer_months:
            self.status_callback(f"未找到客户 {customer_id} 的任何月度数据。", status_type="ERROR")
            return False

        # 1. 准备月度报告数据
        monthly_reports = {}
        for month_str in customer_months:
            # 尝试加载最新的 R*.json 文件 (简化为加载 R1.json)
            report_dir = self.data_manager.get_output_path(customer_id, month_str, "")
            report_path = os.path.join(report_dir, "audit_report_R1.json")
            
            # 检查文件是否存在或是否需要补充审计
            if not os.path.exists(report_path) and audit_all_months:
                self.status_callback(f"  -> 补充审计月份: {month_str}")
                self.run_single_audit(customer_id, month_str) # 运行单次审计
            
            # 重新尝试加载（确保即使是新生成的也能加载）
            if os.path.exists(report_path):
                try:
                    with open(report_path, 'r', encoding='utf-8') as f:
                        monthly_reports[month_str] = f.read()
                except Exception as e:
                    self.status_callback(f"警告: 无法加载 {month_str} 的月度报告: {e}", status_type="WARNING")

        if not monthly_reports:
            self.status_callback(f"客户 {customer_id} 没有任何可用于生成画像的月度报告数据。", status_type="ERROR")
            return False

        # 2. 生成画像
        profile_json_str, _ = self.auditor_agent.generate_customer_profile_report(customer_id, monthly_reports)
        
        if profile_json_str and isinstance(profile_json_str, str) and profile_json_str.strip():
            output_path = self.data_manager.get_output_path(customer_id, "summary", "customer_profile.json")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(profile_json_str)
            self.status_callback(f"客户画像已保存至: {os.path.basename(output_path)}", status_type="SUCCESS")
            return True
        
        self.status_callback(f"客户 {customer_id} 画像生成失败。", status_type="ERROR")
        return False

    def run_system_summary(self):
        """
        生成系统总总结报告。
        """
        self.status_callback("开始生成系统总总结报告...")
        
        # 1. 收集所有已生成的画像报告
        all_customer_profiles = {}
        customer_list = self.get_available_targets().keys()
        
        for customer_id in customer_list:
            profile_path = self.data_manager.get_output_path(customer_id, "summary", "customer_profile.json")
            if os.path.exists(profile_path):
                try:
                    with open(profile_path, 'r', encoding='utf-8') as f:
                        all_customer_profiles[customer_id] = f.read()
                except Exception as e:
                    self.status_callback(f"警告: 无法加载客户 {customer_id} 的画像报告: {e}", status_type="WARNING")

        if not all_customer_profiles:
            self.status_callback("没有可用于总结的客户画像报告。", status_type="ERROR")
            return False

        # 2. 调用智能体生成总结
        final_summary_report_json_str = self.auditor_agent.generate_summary_report(all_customer_profiles)
        
        if final_summary_report_json_str:
            output_path = os.path.join(self.data_manager.output_dir, "system_summary_report.json")
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(final_summary_report_json_str)
            self.status_callback(f"总总结报告已保存至: {os.path.basename(output_path)}", status_type="SUCCESS")
            return True
        
        self.status_callback("系统总总结报告生成失败。", status_type="ERROR")
        return False


    # --- 完整的自我纠错流程 ---

    def run_batch_audit(self, targets, reaudit_context=None, round_num=1):
        """
        执行批量电费审计。
        :param reaudit_context: 包含 {customer_id: {reason: str, reports: dict}} 的字典。
        """
        total_targets = len(targets)
        self.status_callback(f"\n--- 审计轮次 {round_num} 开始 ---")
        self.status_callback(f"开始批量审计，共 {total_targets} 个目标。")

        for i, (customer_id, month_str) in enumerate(targets):
            self.status_callback(f"[{i+1}/{total_targets}] 正在审计客户: {customer_id}, 月份: {month_str}...")
            
            # 传递重审上下文：如果客户在重审字典中，则传递其完整的上下文
            context_to_pass = reaudit_context.get(customer_id) if reaudit_context else None
            
            report_json_str = self.auditor_agent.perform_audit(customer_id, month_str, context_to_pass)
            
            if report_json_str and isinstance(report_json_str, str) and report_json_str.strip():
                output_path = self.data_manager.get_output_path(customer_id, month_str, f"audit_report_R{round_num}.json")
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(report_json_str)
                self.status_callback(f"报告已保存至: {os.path.basename(output_path)}")

                if customer_id not in self.all_audit_results:
                    self.all_audit_results[customer_id] = {}
                self.all_audit_results[customer_id][month_str] = report_json_str 
            else:
                self.status_callback(f"审计失败或返回错误信息: {report_json_str}", status_type="ERROR")
            
            if i < total_targets - 1 and self.audit_mode != "RULE":
                WAIT_TIME = 8 
                self.status_callback(f"--- 任务完成，强制等待 {WAIT_TIME} 秒以避免 API 速率限制 ---")
                time.sleep(WAIT_TIME)
                
        self.status_callback(f"审计轮次 {round_num} 批处理完成。")

    def _run_summary_and_check_consistency_subset(self, customer_reports_subset):
        """生成客户画像，并检查跨月一致性，返回需要重新审计的客户列表子集及其上下文。"""
        customers_to_reaudit = {}
        
        for customer_id, all_monthly_reports in customer_reports_subset.items():
            
            monthly_reports_only = {k: v for k, v in all_monthly_reports.items() if k != 'summary'}
            if not monthly_reports_only: continue
                
            self.status_callback(f"正在生成客户 {customer_id} 的画像...")
            
            # 1. 生成画像 (不改变逻辑)
            profile_json_str, reaudit_flag = self.auditor_agent.generate_customer_profile_report(customer_id, monthly_reports_only)
            
            if profile_json_str and isinstance(profile_json_str, str) and profile_json_str.strip():
                output_path = self.data_manager.get_output_path(customer_id, "summary", "customer_profile.json")
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(profile_json_str)
                self.all_audit_results[customer_id]['summary'] = profile_json_str # 更新主结果集
            else:
                self.status_callback(f"警告: 客户 {customer_id} 的画像报告生成失败或为空。", status_type="WARNING")
            
            # 2. 检查一致性并收集重审上下文
            if self.enable_consistency and reaudit_flag == REAUDIT_FLAG:
                # 关键修复：调用 check_consistency 获取完整的上下文
                consistency_check_result = self.auditor_agent.check_consistency(customer_id, monthly_reports_only)
                
                if consistency_check_result.get("inconsistent"):
                    # 将包含 reason 和 reports 的完整字典作为上下文存储
                    customers_to_reaudit[customer_id] = consistency_check_result 
                    self.status_callback(f"!!! 客户 {customer_id} 标记为需要重新审计。原因: {consistency_check_result['reason']}", status_type="WARNING")
            
            if self.audit_mode != "RULE":
                time.sleep(3)
        
        return customers_to_reaudit

    def run_batch_audit_loop(self):
        """
        运行完整的审计和自我纠错循环流程。
        """
        initial_targets = self._get_audit_targets()
        if not initial_targets:
            self.status_callback("未找到任何待审计目标，流程终止。", status_type="WARNING")
            return False

        # 存储所有客户的最新报告 (customer_id: {month_str: json_str, 'summary': json_str})
        self.all_audit_results = {t[0]: {} for t in initial_targets} 
        
        # 存储需要重审的客户ID及其上下文 {customer_id: {reason: str, reports: dict, inconsistent: bool}}
        customers_to_reaudit_context = {} 
        
        # --- 核心修改：使用 self.max_rounds 控制循环次数 ---
        # 如果是规则模式，强制只运行一轮且关闭一致性检测
        if self.audit_mode == "RULE":
            self.status_callback("当前处于规则引擎模式 (RULE)，将跳过复审和一致性检测。")
            self.enable_consistency = False
            max_loop = 1
        else:
            # 如果关闭一致性检测，则只运行一轮
            max_loop = self.max_rounds if self.enable_consistency else 1
        
        # 审计轮次开始
        for round_num in range(1, max_loop + 1):
            self.status_callback(f"\n==================== 审计循环：第 {round_num} 轮 ====================")
            
            # 确定本轮审计目标
            if round_num == 1:
                targets_for_round = initial_targets
                reaudit_context = {} 
            else:
                targets_for_round_ids = list(customers_to_reaudit_context.keys())
                
                # 修复点：使用 targets_for_round_ids 进行判断
                targets_for_round = [(cid, month) for cid, month in initial_targets if cid in targets_for_round_ids]
                
                if not targets_for_round:
                    self.status_callback("所有客户均已通过一致性校验，循环结束。")
                    break
                
                reaudit_context = customers_to_reaudit_context
                self.status_callback(f"本轮重新审计客户: {targets_for_round_ids}")
                
            # 1. 执行审计 (传递完整的上下文)
            self.run_batch_audit(targets_for_round, reaudit_context, round_num)
            
            # 2. 生成客户画像（RULE模式也需要）并检查一致性
            if self.all_audit_results:
                customers_to_check = {cid: self.all_audit_results[cid] for cid, _ in targets_for_round} if round_num > 1 else self.all_audit_results
                
                if self.enable_consistency:
                    # LLM模式：生成画像并进行一致性检查
                    customers_to_reaudit_context = self._run_summary_and_check_consistency_subset(customers_to_check)
                else:
                    # RULE模式：只生成画像，不做一致性检查
                    for customer_id, all_monthly_reports in customers_to_check.items():
                        monthly_reports_only = {k: v for k, v in all_monthly_reports.items() if k != 'summary'}
                        if not monthly_reports_only: continue
                        
                        self.status_callback(f"正在生成客户 {customer_id} 的画像...")
                        profile_json_str, _ = self.auditor_agent.generate_customer_profile_report(customer_id, monthly_reports_only)
                        
                        if profile_json_str and isinstance(profile_json_str, str) and profile_json_str.strip():
                            output_path = self.data_manager.get_output_path(customer_id, "summary", "customer_profile.json")
                            os.makedirs(os.path.dirname(output_path), exist_ok=True)
                            with open(output_path, 'w', encoding='utf-8') as f:
                                f.write(profile_json_str)
                            self.all_audit_results[customer_id]['summary'] = profile_json_str
                    
                    customers_to_reaudit_context = {}
                    break  # RULE模式只运行一轮
            
            # 3. 循环结束条件
            if not customers_to_reaudit_context:
                self.status_callback("\n==================== 审计循环结束：一致性校验通过 ====================")
                break
            
            if round_num == self.max_rounds:
                self.status_callback(f"\n==================== 警告：达到最大审计轮次 ({self.max_rounds})，循环强制结束 ====================", status_type="WARNING")
        
        # 4. 生成总总结报告
        if not self.run_system_summary():
            return False

        # 5. 生成导航报告
        if self.generate_navigation_report(self.all_audit_results):
            self.status_callback("--- 审计系统运行完毕 ---", status_type="SUCCESS")
            return True # 成功返回 True
        else:
            self.status_callback("警告: 导航报告生成失败。", status_type="ERROR")
            return False # 导航报告失败，返回 False

    def generate_navigation_report(self, all_audit_results):
        """
        生成一个包含所有报告链接的导航HTML文件。
        """
        output_dir = self.data_manager.output_dir
        navigation_path = os.path.join(output_dir, "navigation_report.html")
        
        # 使用字符串拼接生成HTML内容，避免f-string的大括号问题
        html_content = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>电费审计报告导航中心</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdn.jsdelivr.net/npm/font-awesome@4.7.0/css/font-awesome.min.css" rel="stylesheet">
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    colors: {
                        primary: '#0056b3',
                        secondary: '#00a0e9',
                        success: '#007a5a',
                        warning: '#ff7d00',
                        danger: '#dc3545',
                        dark: '#1a365d',
                        light: '#f8fafc'
                    }
                }
            }
        }
    </script>
    <style>
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
        }
        .customer-section {
            transition: all 0.3s ease;
        }
        .customer-section:hover {
            transform: translateY(-2px);
        }
        .export-btn {
            transition: all 0.2s ease;
        }
        .export-btn:hover {
            transform: scale(1.05);
        }
        .report-list a {
            transition: color 0.2s ease;
        }
        .report-list a:hover {
            color: #007bff;
        }
    </style>
    <script>
        async function exportReport(type, format, customerId, monthStr) {
            const btn = event.target;
            const originalText = btn.textContent;
            btn.textContent = '导出中...';
            btn.disabled = true;

            try {
                const response = await fetch('/api/export', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        type: type,
                        format: format,
                        customer_id: customerId,
                        month_str: monthStr
                    })
                });

                if (response.ok) {
                    const blob = await response.blob();
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    const filename = response.headers.get('Content-Disposition')?.split('filename=')[1] || 
                                   (type + '.' + format);
                    a.href = url;
                    a.download = filename.replace(/"/g, '');
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                } else {
                    const result = await response.json();
                    alert('导出失败: ' + result.message);
                }
            } catch (error) {
                alert('导出请求失败: ' + error);
            } finally {
                btn.textContent = originalText;
                btn.disabled = false;
            }
        }
    </script>
</head>
<body class="bg-gray-50 min-h-screen">
    <!-- 顶部蓝色渐变条 -->
    <div class="bg-gradient-to-r from-primary to-secondary h-2"></div>
    
    <div class="max-w-7xl mx-auto px-4 py-8">
        <!-- 页面标题 -->
        <div class="mb-8">
            <div class="flex items-center space-x-3 mb-2">
                <div class="w-10 h-10 bg-primary/10 rounded-full flex items-center justify-center">
                    <i class="fa fa-map-signs text-primary text-xl"></i>
                </div>
                <h1 class="text-3xl font-bold text-gray-800">电费审计报告导航中心</h1>
            </div>
            <p class="text-gray-600 ml-13">报告生成时间: ''' + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '''</p>
        </div>

        <!-- 系统级总结 -->
        <div class="bg-white rounded-lg shadow-md border border-gray-100 p-6 mb-8">
            <div class="flex items-center space-x-3 mb-4">
                <div class="w-6 h-6 bg-secondary/10 rounded-full flex items-center justify-center">
                    <i class="fa fa-dashboard text-secondary"></i>
                </div>
                <h2 class="text-xl font-semibold text-gray-800">系统级总结</h2>
            </div>
            <ul class="report-list space-y-4">
                <li class="flex flex-wrap items-center gap-3">
                    <a href="/reports/summary" target="_blank" class="flex items-center space-x-2 text-primary hover:text-primary/80 font-medium">
                        <i class="fa fa-bar-chart"></i>
                        <span>总体系统总结报告 (System-Wide Summary)</span>
                    </a>
                    <div class="flex space-x-2 ml-auto">
                        <button class="export-btn px-3 py-1 bg-success/10 text-success rounded-md text-sm font-medium hover:bg-success/20" onclick="exportReport('summary', 'html', null, null)">
                            <i class="fa fa-file-html-o mr-1"></i>导出 HTML
                        </button>
                        <button class="export-btn px-3 py-1 bg-primary/10 text-primary rounded-md text-sm font-medium hover:bg-primary/20" onclick="exportReport('summary', 'word', null, null)">
                            <i class="fa fa-file-word-o mr-1"></i>导出 Word
                        </button>
                    </div>
                    <div class="w-full mt-2 ml-7 text-sm text-gray-500">
                        <i class="fa fa-info-circle mr-1"></i> 提示：导出文件将包含所有客户的完整审计报告（含所有月度明细）
                    </div>
                </li>
            </ul>
        </div>
'''
        
        # 遍历所有客户
        # 必须使用 get_available_targets() 来获取完整的客户列表，即使有些客户没有报告
        for customer_id in sorted(self.get_available_targets().keys()):
            monthly_reports = self.get_available_targets()[customer_id]
            customer_id_str = str(customer_id)
            
            # 添加客户信息
            html_content += '''
        <!-- 客户: ''' + customer_id_str + ''' -->
        <div class="customer-section bg-white rounded-lg shadow-md border border-gray-100 p-6 mb-6">
            <div class="flex items-center space-x-3 mb-4">
                <div class="w-6 h-6 bg-primary/10 rounded-full flex items-center justify-center">
                    <i class="fa fa-user text-primary"></i>
                </div>
                <h2 class="text-xl font-semibold text-gray-800">客户: ''' + customer_id_str + '''</h2>
            </div>
            <ul class="report-list space-y-3">
'''
            
            # 检查画像报告是否存在
            profile_path = self.data_manager.get_output_path(customer_id, "summary", "customer_profile.json")
            if os.path.exists(profile_path):
                # 使用字符串拼接，确保引号被正确处理
                html_content += "                <li class=\"flex flex-wrap items-center gap-3\">\n"
                html_content += "                    <a href=\"/reports/profile/" + customer_id_str + "\" target=\"_blank\" class=\"flex items-center space-x-2 text-primary hover:text-primary/80 font-medium flex-1\">\n"
                html_content += "                        <i class=\"fa fa-star text-warning mt-1\"></i>\n"
                html_content += "                        <span>客户画像报告 (Customer Profile)</span>\n"
                html_content += "                    </a>\n"
                html_content += "                    <div class=\"flex space-x-2\">\n"
                html_content += "                        <button class=\"export-btn px-3 py-1 bg-success/10 text-success rounded-md text-sm font-medium hover:bg-success/20\" onclick=\"exportReport('profile', 'html', '" + customer_id_str + "', null)\">\n"
                html_content += "                            <i class=\"fa fa-file-html-o mr-1\"></i>导出 HTML\n"
                html_content += "                        </button>\n"
                html_content += "                        <button class=\"export-btn px-3 py-1 bg-primary/10 text-primary rounded-md text-sm font-medium hover:bg-primary/20\" onclick=\"exportReport('profile', 'word', '" + customer_id_str + "', null)\">\n"
                html_content += "                            <i class=\"fa fa-file-word-o mr-1\"></i>导出 Word\n"
                html_content += "                        </button>\n"
                html_content += "                    </div>\n"
                html_content += "                </li>\n"
            
            # 添加月度报告链接
            for month_str in sorted(monthly_reports):
                # 检查月度报告是否存在 (假设 R1 存在即存在)
                audit_path = self.data_manager.get_output_path(customer_id, month_str, "audit_report_R1.json")
                if os.path.exists(audit_path):
                    month_str_str = str(month_str)
                    # 使用字符串拼接，确保引号被正确处理
                    html_content += ""
                    html_content += "                <li class=\"flex flex-wrap items-center gap-3\">\n"
                    html_content += "                    <a href=\"/reports/audit/" + customer_id_str + "/" + month_str_str + "\" target=\"_blank\" class=\"flex items-center space-x-2 text-gray-700 hover:text-primary flex-1\">\n"
                    html_content += "                        <i class=\"fa fa-calendar-check-o text-gray-400 mt-1\"></i>\n"
                    html_content += "                        <span>月度审计报告: " + month_str_str + "</span>\n"
                    html_content += "                    </a>\n"
                    html_content += "                    <div class=\"flex space-x-2\">\n"
                    html_content += "                        <button class=\"export-btn px-3 py-1 bg-success/10 text-success rounded-md text-sm font-medium hover:bg-success/20\" onclick=\"exportReport('audit', 'html', '" + customer_id_str + "', '" + month_str_str + "')\">\n"
                    html_content += "                            <i class=\"fa fa-file-html-o mr-1\"></i>导出 HTML\n"
                    html_content += "                        </button>\n"
                    html_content += "                        <button class=\"export-btn px-3 py-1 bg-primary/10 text-primary rounded-md text-sm font-medium hover:bg-primary/20\" onclick=\"exportReport('audit', 'word', '" + customer_id_str + "', '" + month_str_str + "')\">\n"
                    html_content += "                            <i class=\"fa fa-file-word-o mr-1\"></i>导出 Word\n"
                    html_content += "                        </button>\n"
                    html_content += "                    </div>\n"
                    html_content += "                </li>\n"
            
            html_content += "            </ul>\n        </div>"

        html_content += """

        <!-- 页脚 -->
        <div class="bg-gray-50 border-t border-gray-200 p-6">
            <div class="flex flex-col md:flex-row justify-between items-center">
                <div class="text-gray-500 text-sm mb-4 md:mb-0">
                    <i class="fa fa-info-circle mr-1"></i> 此导航中心包含所有生成的审计报告链接
                </div>
                <div class="flex items-center space-x-4">
                    <div class="text-gray-500 text-sm">
                        <i class="fa fa-print mr-1"></i> 可直接打印此导航页面
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

        try:
            with open(navigation_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            return True # 成功
        except Exception as e:
            self.status_callback("写入导航报告失败: " + str(e), status_type="ERROR")
            return False # 失败

if __name__ == "__main__":
    # 示例：直接运行批量审计
    auditor = MainAuditor()
    auditor.run_batch_audit_loop()
