# auditor_agent.py

from llm_client import LLMClient
from data_manager import DataManager
import pandas as pd
import os
import json
import time
from datetime import datetime
import re
from io import StringIO

# 定义一个全局常量，用于标记需要重新审计的标记和最大轮次
REAUDIT_FLAG = "REAUDIT_REQUIRED"
MAX_AUDIT_ROUNDS = 3  # 限制最大审计轮次, 防止无限循环


class AuditorAgent:
    """
    负责构造Prompt并与LLM交互，执行审计和总结任务。
    现在切换到强制 JSON 输出模式。
    """

    # --- 目标 JSON Schema 定义 ---

    # 1. 单月审计报告 JSON Schema
    SINGLE_MONTH_SCHEMA = {
        "customer_info": {
            "customer_name": "string", "audit_month": "string", "category": "string",
            "voltage_level": "string", "total_energy_kwh": "number", "total_fee_yuan": "number"
        },
        "policy_basis": [
            {"file_name": "string", "description": "string"}
        ],
        "audit_findings": [
            {
                "item": "string", "policy_basis": "string", "finding": "string",
                "conclusion": "string", "bill_value": "string", "calculated_value": "string"
            }
        ],
        "overall_conclusion": {
            "status": "string", "main_issue": "string", "suggestion": "string"
        }
    }

    # 2. 客户画像报告 JSON Schema (根据 HTML 模板详细定义)
    PROFILE_SCHEMA = {
        "customer_id": "string",
        "customer_details": [
            {
                "field": "string",  # 例如: "客户名称", "用电类别"
                "value": "string"  # 例如: "某某科技公司", "大工业用电"
            }
        ],
        "historical_summary": [
            {
                "month": "string",  # 例如: "2023-10"
                "status": "string",  # 例如: "合规", "存在风险"
                "main_issue": "string"  # 例如: "力调电费考核不达标", "基本电费计收方式非最优"
            }
        ],
        "risk_analysis": [
            "string"  # 数组中的每个元素是一条风险描述文本
        ],
        "optimization_suggestions": [
            "string"  # 数组中的每个元素是一条优化建议文本
        ],
        "consistency_warning": "string"  # 例如: "2023年10月与11月客户档案中的电压等级不一致。" 或 "未发现明显矛盾。"
    }

    # 3. 系统总结报告 JSON Schema (根据 系统总结报告.html 详细定义)
    SUMMARY_SCHEMA = {
        # 报告顶层信息
        "report_period": "string",  # 分析周期, e.g., "2023-01-01 至 2023-12-31"
        "generation_date": "string",  # 报告生成日期, e.g., "2024-01-15"
        "conclusion": "string",  # 总体结论的文字概括, 作为 executive_summary 的备用
        # 一、总体发现
        "overall_assessment": {
            "total_customers_audited": "number",  # 分析客户总数
            "customers_with_compliance_issues": "number"  # 不合规客户数
        },
        # 交叉客户分析 (包含系统性风险和普遍违规行为)
        "cross_customer_analysis": {
            # 系统性风险概述
            "systemic_risks_identified": [
                "string"  # 风险描述列表, e.g., ["部分客户存在电价类别误用风险", "季节性电价政策执行不一致"]
            ],
            # 违规行为统计
            "common_violations": [
                {
                    "violation_type": "string",  # 违规类型, e.g., "基本电费计收方式错误"
                    "prevalence": "string",  # 普遍性, e.g., "高" or "35%"
                    "affected_customers": [  # 受影响客户列表
                        "string"  # 客户ID或名称, e.g., ["客户A", "客户B"]
                    ]
                }
            ]
        },
        # 三、政策与系统改进建议
        "recommendations": {
            # 3.1 立即行动建议
            "immediate_actions": [
                "string"  # 建议内容列表
            ],
            # 3.2 流程改进建议
            "process_improvements": [
                "string"  # 建议内容列表
            ],
            # 3.3 系统增强建议
            "system_enhancements": [
                "string"  # 建议内容列表
            ]
        }
    }

    # --- 构造函数 ---

    def __init__(self, llm_client: LLMClient, data_manager: DataManager, status_callback=None,
                 agent_status_callback=None, enable_review=True, audit_mode="LLM"):
        self.llm_client = llm_client
        self.data_manager = data_manager
        self.current_date = datetime.now().strftime("%Y年%m月%d日")
        self.status_callback = status_callback if status_callback else lambda msg, agent=None, status_type="INFO": print(
            f"[{status_type}] {msg}")
        self.agent_status_callback = agent_status_callback if agent_status_callback else lambda name, status: print(
            f"{name}: {status}")
        self.prompts = self.data_manager.get_prompt_templates()  # 加载提示词模板
        self.enable_review = enable_review  # 新增：复审开关
        self.audit_mode = audit_mode
        # 加载规则配置
        self.rules_config = {}
        rules_path = os.path.join(self.data_manager.kb_dir, "rules_config.json")
        if os.path.exists(rules_path):
            try:
                with open(rules_path, 'r', encoding='utf-8') as f:
                    self.rules_config = json.load(f)
            except Exception as e:
                self.status_callback(f"加载规则配置失败: {e}", status_type="ERROR")

    # --- JSON/Markdown 处理辅助函数 ---

    # 任务 2.2: 重构报告解析器，处理 LLM 直接输出的 JSON
    def _parse_json_report(self, response):
        """
        健壮地解析 LLM 返回的 JSON 字符串（用于所有智能体）。
        """
        if not response:
            return None

        # 清理 LLM 可能输出的 JSON 围栏 (```json ... ```)
        response = response.strip()

        if response.startswith('```'):
            # 移除开头的 ``` 和可能的语言标识符 (如 json)

            # 查找第一个有效 JSON 字符 ({ 或 [) 的位置
            start_index_brace = response.find('{')
            start_index_bracket = response.find('[')

            start_index = -1

            # 确定真正的起始位置 (取两者中较小的非-1值)
            if start_index_brace != -1 and start_index_bracket != -1:
                start_index = min(start_index_brace, start_index_bracket)
            elif start_index_brace != -1:
                start_index = start_index_brace
            elif start_index_bracket != -1:
                start_index = start_index_bracket

            if start_index != -1:
                # 从找到的 { 或 [ 位置开始切片
                response = response[start_index:]
            else:
                # 找不到 { 或 [ 的极端情况：至少移除开头的 ```
                response = response[3:].strip()

        if response.endswith('```'):
            # 移除结尾的 ```
            response = response[:response.rfind('```')]

        # 再次清理，以防切片后留下多余的空白或换行符
        response = response.strip()

        try:
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            self.status_callback(f"JSON 解析失败: {e}. 原始响应: {response[:100]}...", status_type="ERROR")
            return None

    def _extract_core_text_from_json(self, report_json):
        """
        从结构化的 JSON 报告中提取核心的审计发现和结论部分，用于跨月一致性校验。
        """
        if not report_json or not isinstance(report_json, dict):
            return "[报告内容为空或格式错误]"

        core_text = ""

        # 提取总体结论
        overall = report_json.get("overall_conclusion", {})
        core_text += f"总体状态: {overall.get('status', '未知')}\n"
        core_text += f"主要问题: {overall.get('main_issue', '无')}\n"

        # 提取所有发现
        findings = report_json.get("audit_findings", [])
        for finding in findings:
            core_text += f" - {finding.get('item', '未知项')}: {finding.get('conclusion', '未知结论')} - {finding.get('finding', '')}\n"

        return core_text

    # --- 知识库筛选智能体逻辑 (KBFilterAgent) ---

    def _determine_policies_by_llm(self, profile_markdown, all_kb_policies_with_metadata, audit_month_str):
        """
        调用LLM智能体，根据客户档案和元数据，实现基于规则和LLM辅助的政策文件筛选。
        """

        # 1. 预处理：分离文件为三组
        mandatory_policies = {}  # usage_tier: mandatory
        optional_candidates = {}  # usage_tier: optional
        selector_inputs = {}  # is_selector_input: True

        for filename, data in all_kb_policies_with_metadata.items():
            metadata = data["metadata"]

            # A. 强制选择 (Mandatory)
            if metadata["usage_tier"] == "mandatory":
                mandatory_policies[filename] = data

            # B. 可选候选 (Optional)
            elif metadata["usage_tier"] == "optional":
                optional_candidates[filename] = data

            # C. 政策选择器输入 (Selector Input)
            if metadata["is_selector_input"]:
                selector_inputs[filename] = data

        # 2. 构造政策选择器输入 Prompt

        # 2.1 构造政策选择器输入内容 (例如：客户脱敏.csv)
        selector_input_content = ""
        for name, data in selector_inputs.items():
            selector_input_content += f"### {name} (用于政策选择器输入)\n{data['content']}\n\n"

        # 2.2 构造 LLM 候选列表
        candidate_list = "\n".join([
            f"- {name} (适用类型: {', '.join(data['metadata']['applicable_types'])}, 描述: {data['metadata']['description']})"
            for name, data in optional_candidates.items()
        ])

        # 3. 构造 LLM Prompt

        # 从 DataManager 加载模板
        system_prompt = self.prompts["KB_FILTER_SYSTEM"].format(audit_month_str=audit_month_str)

        user_prompt = self.prompts["KB_FILTER_USER"].format(
            audit_month_str=audit_month_str,
            profile_markdown=profile_markdown,
            selector_input_content=selector_input_content,
            candidate_list=candidate_list
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = self.llm_client.generate_completion(messages)

        selected_optional_filenames = []
        if response:
            parsed_response = self._parse_json_report(response)
            if isinstance(parsed_response, list):
                selected_optional_filenames = parsed_response
            else:
                self.status_callback("KBFilterAgent 返回格式错误，未能解析 JSON 数组。", status_type="ERROR")

        # 4. 整合最终选定的政策内容
        final_policies = mandatory_policies
        for filename in selected_optional_filenames:
            if filename in optional_candidates:
                # 整合 LLM 选中的可选文件
                final_policies[filename] = optional_candidates[filename]
            else:
                self.status_callback(f"警告: KBFilterAgent 选择了不存在或被禁用的文件: {filename}",
                                     status_type="WARNING")

        return final_policies

    # --- 复审智能体的 Prompt 构造 (ReviewAgent) ---

    def _construct_review_prompt(self, original_report_json, original_prompt_messages):
        """
        构造复审智能体的 Prompt。
        """

        system_prompt = self.prompts["REVIEW_SYSTEM"]

        # 提取原始 Prompt 的用户内容
        original_user_content = original_prompt_messages[1]['content']
        marker = "--- 目标 JSON Schema ---"
        marker_index = original_user_content.find(marker)
        if marker_index != -1:
            # 如果找到了，就从字符串开头截取到分隔符开始的位置
            cleaned_prompt = original_user_content[:marker_index].strip()
        else:
            # 如果没找到，可以选择保持原样或进行其他处理
            cleaned_prompt = original_user_content

        user_prompt = (
            f"原始审计报告（JSON格式）：\n\n{json.dumps(original_report_json, ensure_ascii=False, indent=2)}\n\n"
            f"原始审计Prompt（数据和政策）：\n\n{cleaned_prompt}\n\n"
            "请执行复审，并输出 JSON 结果。"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        return messages

    # --- 跨月一致性校验智能体 (ConsistencyAgent) ---

    def _check_cross_month_consistency(self, customer_id, audit_reports):
        """
        调用 LLM 智能体检查所有月度报告的跨月一致性。
        """
        self.agent_status_callback("ConsistencyAgent", f"正在校验 {customer_id} 的跨月一致性...")

        # 1. 检查是否只有一份报告
        if len(audit_reports) <= 1:
            current_report_str = list(audit_reports.values())[0]
            # 使用新的解析器
            current_report_json = self._parse_json_report(current_report_str)

            if current_report_json:
                status = current_report_json.get("overall_conclusion", {}).get("status", "合规")
                if "合规" not in status:
                    # 如果单月报告发现问题，则标记为内部矛盾，需要重新审计
                    reason = f"单月审计发现内部逻辑矛盾：报告结论为 '{status}'，主要问题：{current_report_json['overall_conclusion']['main_issue']}。由于缺乏历史数据，无法进行跨月校验，但单月不合规本身构成可疑风险。"
                    return {"inconsistent": True, "reason": reason, "reports": audit_reports}

            self.agent_status_callback("ConsistencyAgent", "单月校验通过")
            return {"inconsistent": False, "reason": "仅一份报告，单月校验通过。", "reports": audit_reports}

            # 2. 正常的多月校验逻辑（LLM 调用）

        system_prompt = self.prompts["CONSISTENCY_SYSTEM"]

        report_summary = ""
        for month, report_json_str in audit_reports.items():
            # 必须先解析 JSON 字符串
            report_json = self._parse_json_report(report_json_str)
            if report_json:
                core_findings = self._extract_core_text_from_json(report_json)
                report_summary += f"--- {month} 审计报告核心发现 ---\n{core_findings}\n\n"
            else:
                report_summary += f"--- {month} 审计报告解析失败，跳过核心发现提取 ---\n\n"

        user_prompt = (
            f"请校验客户 {customer_id} 以下所有月份的审计报告是否存在跨月矛盾或可疑的不一致性：\n\n"
            f"{report_summary}"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = self.llm_client.generate_completion(messages)
        self.agent_status_callback("ConsistencyAgent", "校验完成")

        result = self._parse_json_report(response) if response else {"inconsistent": False,
                                                                     "reason": "校验失败，默认为一致。"}

        result["reports"] = audit_reports
        return result

    # 新增公共接口，供 MainAuditor 调用
    def check_consistency(self, customer_id, audit_reports):
        """提供给 MainAuditor 调用的公共接口"""
        return self._check_cross_month_consistency(customer_id, audit_reports)

    # --- Prompt 构造函数 (AuditorAgent) ---

    def _construct_audit_prompt(self, customer_id, month_str, profile_markdown, monthly_data, policies,
                                reaudit_context=None):
        """
        构造单次电费审计的Prompt。输出格式强制为 JSON。
        """

        # 1. 系统角色定义 (从配置中加载)
        system_prompt = self.prompts["AUDIT_SYSTEM"].format(current_date=self.current_date)

        # 2. 知识库和输入数据整合
        kb_content = "\n\n--- 知识库政策文件 ---\n\n"

        for name, data in policies.items():
            metadata = data["metadata"]
            content = data["content"]

            description = f"【适用性：{', '.join(metadata['applicable_types'])}, 级别: {metadata['usage_tier']}，描述：{metadata['description']}】"

            kb_content += f"### 文件名: {name} {description}\n\n{content}\n\n"

        input_content = "\n\n--- 本月待审计数据 ---\n\n"

        # --- 注入重审上下文 ---
        if reaudit_context and reaudit_context.get("inconsistent"):
            input_content += "### 警告：跨月一致性校验发现问题，请警惕潜在错误！\n"
            input_content += f"**矛盾原因:** {reaudit_context['reason']}\n\n"

            input_content += "--- 跨月审计报告参考 (请根据此信息纠正本月审计结论) ---\n"
            reports_to_reference = reaudit_context.get('reports', {})

            for month, report_json_str in reports_to_reference.items():
                if month != month_str:  # 只显示其他月份的报告
                    input_content += f"#### {month} 月审计报告 (JSON):\n{report_json_str}\n\n"
            input_content += "--------------------------------------------------------\n\n"

        # 阶段一修改：profile_markdown 现在直接从 monthly_data 中获取，并作为输入数据的第一个部分
        input_content += f"### 客户档案 (用户编号: {customer_id})\n\n{profile_markdown}\n\n"

        # 遍历剩余的月度输入数据（电费明细、详细用电数据等）
        for name, content in monthly_data.items():
            if name != 'user_profile_markdown':
                input_content += f"### 文件名: {name}\n\n{content}\n\n"

        # 3. 任务指令 - 强制 JSON 结构
        schema_json = json.dumps(self.SINGLE_MONTH_SCHEMA, indent=2)
        task_prompt = self.prompts["AUDIT_USER_TASK"].format(
            customer_id=customer_id,
            month_str=month_str,
            schema_json=schema_json  # 注入 JSON Schema
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": kb_content + input_content + task_prompt}
        ]
        return messages

    def _perform_rule_based_audit(self, customer_id, month_str, batch_path=None):
        """
        基于规则引擎执行审计（离线模式）。
        """
        self.agent_status_callback("RuleEngine", f"正在执行 {customer_id} {month_str} 规则审计...")
        return self._perform_dynamic_rule_audit(customer_id, month_str, batch_path)

    def _perform_dynamic_rule_audit(self, customer_id, month_str, batch_path=None):
        """
        基于动态规则引擎执行审计。
        """
        self.agent_status_callback("DynamicRuleEngine", f"正在执行 {customer_id} {month_str} 动态规则审计...")

        # 1. 获取原始数据
        raw_data = self.data_manager.get_monthly_raw_data(customer_id, month_str, batch_path=batch_path)

        if not raw_data or raw_data['bill_data'] is None:
            return json.dumps({"error": "未找到原始输入数据"})

        df = raw_data['bill_data']
        profile = raw_data['user_profile'] or {}

        # 2. 字段映射与模糊匹配 (应对不同批次格式差异)
        def get_col(df, possible_names):
            for name in possible_names:
                if name in df.columns:
                    return name
            return None

        col_energy = get_col(df, ['电量', '总电量', '计费电量'])
        col_price_dg = get_col(df, ['代购（交易）电费电价', '电价', '代购电价', '电能电费电价'])
        col_fee_dg = get_col(df, ['代购（交易）电费', '总电费', '代购电费', '电能电费', '电度电费'])
        col_price_sp = get_col(df, ['输配电费电价', '输配电价'])
        col_price_xs = get_col(df, ['上网环节线损电费电价', '上网环节线损电费'])
        col_price_xt = get_col(df, ['系统运行费电价', '系统运行费'])
        col_price_daigou = get_col(df, ['代购（交易）电费电价', '代购（交易）电费'])
        col_fee_sp = get_col(df, ['输配电费'])
        col_category_bill = get_col(df, ['费用类别', '用电类别', '用电性质'])
        col_time_period = get_col(df, ['时段类型', '时段'])
        col_metering_point = get_col(df, ['计量点序号'])

        # 3. 基础信息提取
        if col_energy:
            id_cols = [c for c in ['计量点序号', '时段类型', '丰枯类型', '时段'] if c in df.columns]
            if id_cols:
                unique_energy_df = df.drop_duplicates(subset=id_cols + [col_energy])
                total_energy = float(unique_energy_df[col_energy].astype(float).sum())
            else:
                total_energy = float(df[col_energy].astype(float).sum())
        else:
            total_energy = 0
            
        total_fee = float(profile.get('总电费', 0))
        raw_category = str(profile.get('用电类别', profile.get('费用类别', profile.get('目录电价', profile.get('用电类别_名称', '')))))
        raw_system = str(profile.get('输配电价类别', profile.get('计费方式', '')))
        
        if any(kw in raw_category or kw in raw_system for kw in ["工商业", "工业", "非居", "大工业"]):
            category = "工商业用电"
        elif "居民" in raw_category:
            category = "居民生活用电"
        else:
            category = "工商业用电"
            
        if any(kw in raw_category or kw in raw_system or kw in str(profile.get('输配电价', '')) for kw in ["两部制", "大工业"]):
            billing_system = "两部制"
        else:
            billing_system = "单一制"
            
        voltage = str(profile.get('电压等级', profile.get('电压等级_名称', '未知'))).strip()
        if "380V" in voltage or "220V" in voltage or "不满1千伏" in voltage:
            if billing_system == "两部制":
                billing_system = "单一制"

        try:
            capacity = float(profile.get('合同容量', profile.get('运行容量', 0)))
        except:
            capacity = 0
            
        base_fee_val = float(profile.get('基本电费', 0))
        lookup_month = re.sub(r'变更.*', '', month_str)
        month_rules = self.rules_config.get("monthly_rules", {}).get(lookup_month, {})

        # 4. 动态规则加载与执行
        findings = []
        dynamic_rules_path = os.path.join(self.data_manager.kb_dir, "dynamic_rules.json")
        
        def load_kb_json(filename):
            path = os.path.join(self.data_manager.kb_dir, filename)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data[0] if isinstance(data, list) else data
            return {}

        if os.path.exists(dynamic_rules_path):
            try:
                with open(dynamic_rules_path, 'r', encoding='utf-8') as f:
                    rules_data = json.load(f)
                    rules = rules_data.get("dynamic_rules", [])
                    
                    # 准备执行上下文
                    context = {
                        "capacity": capacity,
                        "voltage": voltage,
                        "base_fee_val": base_fee_val,
                        "total_energy": total_energy,
                        "total_fee_yuan": total_fee,
                        "category": category,
                        "billing_system": billing_system,
                        "pd": pd,
                        "df": df,
                        "profile": profile,
                        "rules_config": self.rules_config,
                        "month_rules": month_rules,
                        "lookup_month": lookup_month,
                        "findings": findings,
                        "get_col": get_col,
                        "load_kb_json": load_kb_json,
                        "col_energy": col_energy,
                        "col_price_dg": col_price_dg,
                        "col_fee_dg": col_fee_dg,
                        "col_price_sp": col_price_sp,
                        "col_price_xs": col_price_xs,
                        "col_price_xt": col_price_xt,
                        "col_price_daigou": col_price_daigou,
                        "col_fee_sp": col_fee_sp,
                        "col_category_bill": col_category_bill,
                        "col_time_period": col_time_period,
                        "col_metering_point": col_metering_point,
                        "raw_category": raw_category,
                        "raw_system": raw_system,
                        "customer_id": customer_id
                    }
                    
                    for rule in sorted(rules, key=lambda x: x.get("priority", 10)):
                        try:
                            # 执行多行代码块。将 context 同时作为 globals 和 locals 传入，
                            # 解决生成器表达式/列表推导式中的作用域访问问题。
                            exec(rule["code"], context, context)
                        except Exception as e:
                            print(f"执行动态规则 {rule.get('id')} 出错: {e}")
            except Exception as e:
                print(f"加载动态规则失败: {e}")

        # 5. 构造报告
        report = {
            "customer_info": {
                "customer_name": customer_id,
                "audit_month": month_str,
                "category": category,
                "voltage_level": voltage,
                "total_energy_kwh": total_energy,
                "total_fee_yuan": total_fee
            },
            "policy_basis": [
                {"file_name": "动态规则引擎", "description": "基于外部 JSON 配置的动态审计规则"}
            ],
            "audit_findings": findings if findings else [{
                "item": "基础规则校验",
                "policy_basis": "电费计算规则",
                "finding": "经动态规则引擎校验，未发现明显政策执行偏差。",
                "conclusion": "合规",
                "bill_value": "正常",
                "calculated_value": "正常"
            }],
            "overall_conclusion": {
                "status": "合规" if not any(f['conclusion'] == "存在风险" for f in findings) else "存在风险",
                "main_issue": "无" if not findings else "发现潜在计费异常",
                "suggestion": "请核对原始计费系统逻辑及参数设置"
            }
        }

        self.agent_status_callback("DynamicRuleEngine", "审计完成")
        return json.dumps(report, ensure_ascii=False, indent=2)

    def perform_audit(self, customer_id, month_str, reaudit_context=None):
        """
        执行单次电费审计并返回 JSON 报告字符串（包含复审机制）。
        """
        if self.audit_mode == "RULE":
            return self._perform_rule_based_audit(customer_id, month_str)

        # 1. 获取数据
        monthly_data = self.data_manager.get_monthly_input_data(customer_id, month_str)
        if not monthly_data:
            self.status_callback(f"错误: 未找到客户 {customer_id}, 月份 {month_str} 的输入数据。", status_type="ERROR")
            return None

        # 从月度数据中提取用户档案 Markdown
        profile_markdown = monthly_data.pop('user_profile_markdown', None)
        if not profile_markdown:
            self.status_callback(f"错误: 未在月度输入数据中找到 {customer_id} 的用户档案。", status_type="ERROR")
            return None

        # 2. 政策文件筛选 (KBFilterAgent)
        all_policies_content = self.data_manager.get_all_kb_policies()

        self.agent_status_callback("KBFilterAgent", f"正在筛选 {customer_id} {month_str} 政策文件...")
        policies = self._determine_policies_by_llm(profile_markdown, all_policies_content, month_str)
        self.agent_status_callback("KBFilterAgent", "筛选完成")

        if not policies:
            self.status_callback("警告: 知识库筛选失败，未找到任何政策文件。", status_type="ERROR")
            return "知识库筛选失败，无法进行审计。"

        # 3. 构造初审 Prompt (传入 reaudit_context)
        initial_prompt_messages = self._construct_audit_prompt(customer_id, month_str, profile_markdown, monthly_data,
                                                               policies, reaudit_context)

        # 4. 调用LLM (初审) - 输出 JSON
        self.agent_status_callback("AuditorAgent", f"正在执行 {customer_id} {month_str} 初审...")
        initial_report_json_str = self.llm_client.generate_completion(initial_prompt_messages)
        self.agent_status_callback("AuditorAgent", "初审完成")

        # 5. 解析初审结果：从 JSON 字符串转换为 JSON 字典
        if initial_report_json_str is None:
            self.status_callback("警告: LLM 返回空响应，初审失败。", status_type="ERROR")
            return None

        initial_report_json = self._parse_json_report(initial_report_json_str)

        if not initial_report_json or not initial_report_json.get("overall_conclusion"):
            self._log_audit_details(customer_id, month_str, initial_prompt_messages, initial_report_json_str)
            self.status_callback("警告: JSON 解析失败，可能 LLM 未遵循固定格式。", status_type="ERROR")
            error_json = json.dumps({"error": "解析失败", "raw_output": initial_report_json_str[:200]})
            return error_json

        final_report_json = initial_report_json  # 默认使用初审结果字典
        final_report_json_str = initial_report_json_str

        # 6. 检查初审结果，判断是否需要复审
        status = final_report_json.get("overall_conclusion", {}).get("status", "")
        PASS_STATUSES = ["合规", "正常", "通过"]

        if status not in PASS_STATUSES and self.enable_review:
            self.status_callback(f"    -> 初审发现问题 ({status})，启动复审机制...")

            review_messages = self._construct_review_prompt(final_report_json, initial_prompt_messages)

            self.agent_status_callback("ReviewAgent", f"正在复审 {customer_id} {month_str} 发现...")
            review_response = self.llm_client.generate_completion(review_messages)
            self.agent_status_callback("ReviewAgent", "复审完成")

            review_data = self._parse_json_report(review_response)

            if review_data:
                review_result = review_data.get('review_result', 'Unknown')
                review_reason = review_data.get('review_reason', '未提供理由。')

                if review_result == 'Overturned':
                    self.status_callback(f"    -> 复审成功推翻指控。理由: {review_reason}")

                    final_prompt_messages = [
                        {"role": "system", "content": initial_prompt_messages[0]['content']},
                        {"role": "user", "content":
                            f"根据原始数据，初审报告发现问题，但复审智能体已成功推翻指控。请根据以下复审结论，生成最终的、结论为'合规'或'基本合规'的审计报告 JSON 文档。\n\n"
                            f"复审结论: {review_reason}\n\n"
                            f"原始数据和政策:\n{initial_prompt_messages[1]['content']}"
                            f"\n\n--- 目标 JSON Schema ---\n{json.dumps(self.SINGLE_MONTH_SCHEMA, indent=2)}"
                         }
                    ]
                    self.agent_status_callback("AuditorAgent", f"正在生成 {customer_id} {month_str} 最终报告...")
                    final_report_json_str = self.llm_client.generate_completion(final_prompt_messages)
                    self.agent_status_callback("AuditorAgent", "最终报告生成完成")

                    final_report_json = self._parse_json_report(final_report_json_str)

                elif review_result == 'Confirmed':
                    self.status_callback("    -> 复审确认发现的问题。")
                else:
                    self.status_callback("    -> 复审结果解析失败或未知，使用初审报告。", status_type="WARNING")
            else:
                self.status_callback("    -> 复审智能体调用失败或返回格式错误，使用初审报告。", status_type="ERROR")

        elif "合规" not in status and not self.enable_review:
            self.status_callback("    -> 初审发现问题，但复审功能已关闭，跳过复审。", status_type="WARNING")

        # 7. 记录日志 (记录最终的 JSON 字符串)
        if isinstance(final_report_json_str, dict):
            final_report_json_str = json.dumps(final_report_json, ensure_ascii=False, indent=2)

        self._log_audit_details(customer_id, month_str, initial_prompt_messages, final_report_json_str)

        return final_report_json_str

    def generate_customer_profile_report(self, customer_id, audit_reports):
        """
        生成单个客户所有月份的审计结果汇总报告（客户画像），增加跨月一致性校验。
        """
        if self.audit_mode == "RULE":
            # 规则模式下的简化画像生成
            profile = {
                "customer_id": customer_id,
                "customer_details": [{"field": "客户编号", "value": customer_id}],
                "historical_summary": [],
                "risk_analysis": [],
                "optimization_suggestions": ["建议定期核对电费明细"],
                "consistency_warning": "规则模式下跳过跨月一致性深度校验"
            }
            for month, report_str in audit_reports.items():
                try:
                    report_json = json.loads(report_str)
                    profile["historical_summary"].append({
                        "month": month,
                        "status": report_json["overall_conclusion"]["status"],
                        "main_issue": report_json["overall_conclusion"]["main_issue"]
                    })
                    if report_json["overall_conclusion"]["status"] != "合规":
                        # 提取具体的风险点描述
                        findings = report_json.get("audit_findings", [])
                        for f in findings:
                            if f.get("conclusion") == "存在风险":
                                profile["risk_analysis"].append(f"{month}: {f.get('finding')}")
                except Exception as e:
                    print(f"解析月度报告失败: {e}")
            
            # 去重风险分析
            profile["risk_analysis"] = list(set(profile["risk_analysis"]))
            
            return json.dumps(profile, ensure_ascii=False, indent=2), None

        self.agent_status_callback("ConsistencyAgent", f"正在校验 {customer_id} 跨月一致性...")
        consistency_check_result = self.check_consistency(customer_id, audit_reports)
        self.agent_status_callback("ConsistencyAgent", "校验完成")

        is_inconsistent = consistency_check_result.get("inconsistent", False)
        inconsistency_reason = consistency_check_result.get("reason", "未发现明显矛盾。")

        # 2. 构造 LLM Prompt

        system_prompt = self.prompts["PROFILE_SYSTEM"].format(current_date=self.current_date)

        user_prompt = f"请为客户 **{customer_id}** 汇总以下所有月份的审计报告内容：\n\n"

        if is_inconsistent:
            user_prompt += "--- 跨月一致性校验发现 ---\n"
            user_prompt += f"系统发现审计结论存在跨月矛盾，建议重新审计。原因: {inconsistency_reason}\n\n"

        for month, report_json_str in audit_reports.items():
            user_prompt += f"--- {month} 审计报告 (JSON内容) ---\n\n{report_json_str}\n\n"

        user_prompt += "\n\n--- 目标 JSON Schema ---\n"
        user_prompt += f"{json.dumps(self.PROFILE_SCHEMA, indent=2)}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # 调用LLM
        self.agent_status_callback("AuditorAgent", f"正在生成 {customer_id} 客户画像...")
        report_json_str = self.llm_client.generate_completion(messages)
        self.agent_status_callback("AuditorAgent", "客户画像生成完成")

        if report_json_str is None:
            self.status_callback(f"警告: LLM 生成 {customer_id} 客户画像失败，将使用空报告。", status_type="WARNING")
            report_json_str = ""

            # 记录日志
        self._log_audit_details("PROFILE", customer_id, messages, report_json_str)

        # 返回 JSON 报告字符串和是否需要重新审计的标记
        return report_json_str, (REAUDIT_FLAG if is_inconsistent else None)

    def generate_summary_report(self, all_customer_profiles):
        """
        生成所有客户画像的总结报告，输出为 JSON 字符串。
        """
        if self.audit_mode == "RULE":
            # 规则模式下的汇总逻辑
            total_customers = len(all_customer_profiles)
            issue_customers = 0
            all_risks = []
            violation_stats = {} # {type: [customers]}

            for cid, profile_str in all_customer_profiles.items():
                try:
                    p = json.loads(profile_str)
                    has_issue = False
                    for hist in p.get("historical_summary", []):
                        if hist.get("status") != "合规":
                            has_issue = True
                            break
                    
                    if has_issue:
                        issue_customers += 1
                        # 收集风险点用于统计
                        for risk in p.get("risk_analysis", []):
                            # 尝试提取风险类型 (例如 "基金计算缺失")
                            risk_type = risk.split(":")[1].strip() if ":" in risk else risk
                            # 简单归类
                            if "基金" in risk_type: type_key = "政府性基金计收异常"
                            elif "单价" in risk_type or "电价" in risk_type: type_key = "电价标准执行偏差"
                            elif "制度" in risk_type or "两部制" in risk_type: type_key = "计费制度适用风险"
                            else: type_key = "其他计费异常"
                            
                            if type_key not in violation_stats:
                                violation_stats[type_key] = set()
                            violation_stats[type_key].add(cid)
                            all_risks.append(type_key)
                except:
                    continue

            common_violations = []
            for v_type, customers in violation_stats.items():
                common_violations.append({
                    "violation_type": v_type,
                    "prevalence": "高" if len(customers) / total_customers > 0.3 else "中",
                    "affected_customers": list(customers)
                })

            summary = {
                "report_period": "所有可用月份",
                "generation_date": datetime.now().strftime("%Y-%m-%d"),
                "conclusion": f"规则引擎审计完成，共发现 {issue_customers} 户存在潜在风险。",
                "overall_assessment": {
                    "total_customers_audited": total_customers,
                    "customers_with_compliance_issues": issue_customers
                },
                "cross_customer_analysis": {
                    "systemic_risks_identified": list(set(all_risks)) if all_risks else ["未发现明显系统性风险"],
                    "common_violations": common_violations
                },
                "recommendations": {
                    "immediate_actions": ["核对规则引擎发现的算术不一致项", "重点排查受影响客户的计费参数"],
                    "process_improvements": ["加强档案电压等级与计费制度的联动校验"],
                    "system_enhancements": ["在计费系统中增加政府性基金自动校验模块"]
                }
            }
            return json.dumps(summary, ensure_ascii=False, indent=2)

        self.agent_status_callback("AuditorAgent", "正在生成系统总总结报告...")

        current_date_str = datetime.now().strftime("%Y-%m-%d")

        system_prompt = self.prompts["SUMMARY_SYSTEM"].format(current_date_str=current_date_str)

        user_prompt = "请基于以下所有客户画像报告（JSON内容）生成总结报告：\n\n"
        for customer_id, profile_report_json_str in all_customer_profiles.items():
            user_prompt += f"--- 客户 {customer_id} 画像报告 (JSON内容) ---\n\n{profile_report_json_str}\n\n"

        user_prompt += "\n\n--- 目标 JSON Schema ---\n"
        user_prompt += f"{json.dumps(self.SUMMARY_SCHEMA, indent=2)}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        self.agent_status_callback("AuditorAgent", "正在生成系统总总结报告...")
        report_json_str = self.llm_client.generate_completion(messages)
        self.agent_status_callback("AuditorAgent", "系统总总结报告生成完成")

        self._log_audit_details("SYSTEM_WIDE", "FINAL_SUMMARY", messages, report_json_str)

        return report_json_str

    def _log_audit_details(self, customer_id, month_str, messages, response):
        """
        记录审计的输入上下文和LLM的响应到 output_reports 目录下的日志文件。
        """
        log_path = os.path.join(self.data_manager.output_dir, "audit_context_log.txt")

        with open(log_path, 'a', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"AUDIT LOG: {customer_id} - {month_str} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            f.write("--- LLM INPUT PROMPT (MESSAGES) ---\n")

            # --- 修改开始 ---
            # 步骤 1: 将 messages 列表（可能包含非序列化对象）转换为一个纯粹由字典组成的、可序列化的列表
            # 我们使用列表推导式来遍历原始 messages 列表。
            # 对于列表中的每一项 msg，我们检查它是否具有 'model_dump' 方法。
            # - 如果有（说明它是一个 OpenAI v1.x 的对象），我们调用 msg.model_dump() 将其转换为字典。
            # - 如果没有（说明它本身就是一个字典），我们直接使用 it。
            serializable_messages = [msg.model_dump() if hasattr(msg, 'model_dump') else msg for msg in messages]

            # 步骤 2: 将转换后的、可安全序列化的列表写入文件
            f.write(json.dumps(serializable_messages, ensure_ascii=False, indent=2))
            # --- 修改结束 ---

            f.write("\n\n--- LLM RESPONSE (JSON) / ERROR ---\n")
            if response is None:
                f.write("[API CALL FAILED - See console for specific error details (e.g., 504, 400)]\n")
            else:
                # 假设 response 变量已经是字符串格式
                f.write(response)
            f.write("\n\n\n")
