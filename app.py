# app.py

import pkgutil
import importlib.util

# 修复 Python 3.14+ 中 pkgutil.get_loader 被移除导致的 Flask 兼容性问题
if not hasattr(pkgutil, 'get_loader'):
    def get_loader(name):
        if name == '__main__':
            # 针对 __main__ 模块的特殊处理，避免 ValueError
            return None
        try:
            spec = importlib.util.find_spec(name)
            return spec.loader if spec else None
        except Exception:
            return None
    pkgutil.get_loader = get_loader

import os
import json
import threading
import time
from datetime import datetime
from flask import Flask, render_template, jsonify, request, send_from_directory, abort
from main_auditor import MainAuditor, MAX_AUDIT_ROUNDS
from data_manager import DataManager
from werkzeug.utils import secure_filename
import configparser  # 新增导入

# ====================================================================
# 全局状态管理
# ====================================================================

# 存储审计状态的字典，用于前端轮询
AUDIT_STATUS = {
    'running': False,
    'log': [],
    'agent_status': {},
    'navigation_path': None
}
STATUS_LOCK = threading.Lock()
AUDITOR_INSTANCE = None
DATA_MANAGER_INSTANCE = None
CONFIG_PATH = "config.ini"

# 定义导航报告的固定路由名
NAVIGATION_REPORT_ROUTE = '/reports/navigation_report.html'

# ====================================================================
# Flask 应用配置
# ====================================================================

app = Flask(__name__)

# 添加上下文处理器，注册datetime模块为全局变量
@app.context_processor
def inject_datetime():
    import datetime
    return {'datetime': datetime}

# 初始化数据管理器 (用于获取报告输出路径)
try:
    # 确保报告输出目录存在
    DATA_MANAGER_INSTANCE = DataManager(CONFIG_PATH)
    OUTPUT_REPORT_DIR = DATA_MANAGER_INSTANCE.output_dir
    if not os.path.isdir(OUTPUT_REPORT_DIR):
        os.makedirs(OUTPUT_REPORT_DIR, exist_ok=True)

except FileNotFoundError as e:
    print(f"初始化错误: {e}")
    exit(1)
except Exception as e:
    print(f"初始化数据管理器失败: {e}")
    exit(1)


# --- 检查现有导航报告并设置正确的路由 ---
def _initialize_navigation_path():
    """
    检查 output_reports 目录下是否存在 navigation_report.html，
    如果存在，则初始化 AUDIT_STATUS['navigation_path'] 为正确的 Flask 路由。
    """
    global AUDIT_STATUS
    nav_file_path = os.path.join(OUTPUT_REPORT_DIR, "navigation_report.html")

    if os.path.exists(nav_file_path):
        # 关键修复: 设置为 Flask 路由，而不是文件系统路径
        AUDIT_STATUS['navigation_path'] = NAVIGATION_REPORT_ROUTE
    else:
        AUDIT_STATUS['navigation_path'] = None


# 在 DataManager 初始化后立即调用，确保系统启动时按钮可用
_initialize_navigation_path()


# -----------------------------------


# ====================================================================
# 状态回调函数 (适配 Web 环境)
# ====================================================================

def web_status_callback(message, agent_name=None, status_type="INFO"):
    """
    将状态信息写入全局状态字典，供前端轮询。
    """
    with STATUS_LOCK:
        timestamp = datetime.now().strftime("[%H:%M:%S]")
        log_entry = {
            'time': timestamp,
            'type': status_type,
            'agent': agent_name,
            'message': message
        }
        AUDIT_STATUS['log'].append(log_entry)
        # 保持日志长度，防止内存溢出
        if len(AUDIT_STATUS['log']) > 500:
            AUDIT_STATUS['log'] = AUDIT_STATUS['log'][-500:]


def web_agent_status_callback(name, status):
    """
    更新特定智能体的状态。
    """
    with STATUS_LOCK:
        AUDIT_STATUS['agent_status'][name] = status


# ====================================================================
# 任务执行辅助函数
# ====================================================================

def _initialize_auditor():
    """初始化 MainAuditor 实例并设置全局状态"""
    global AUDITOR_INSTANCE

    # 如果已经初始化，直接返回成功
    if AUDITOR_INSTANCE is not None:
        return True

    # 重置状态
    with STATUS_LOCK:
        AUDIT_STATUS['running'] = True
        AUDIT_STATUS['log'] = []
        # 注意：navigation_path 不重置，因为它应该保持已知的状态
        AUDIT_STATUS['agent_status'] = {
            "AuditorAgent": "待命",
            "ReviewAgent": "待命",
            "KBFilterAgent": "待命",
            "ConsistencyAgent": "待命",
        }

    try:
        # 确保 MainAuditor 实例只在需要时初始化一次
        AUDITOR_INSTANCE = MainAuditor(
            config_path=CONFIG_PATH,
            status_callback=web_status_callback,
            agent_status_callback=web_agent_status_callback
        )
        return True
    except Exception as e:
        web_status_callback(f"初始化 MainAuditor 失败: {e}", status_type="ERROR")
        with STATUS_LOCK:
            AUDIT_STATUS['running'] = False
        return False


def _run_task_in_thread(task_func, *args, **kwargs):
    """
    【调试模式】在主线程中运行审计任务，阻塞服务器直到任务完成。
    这允许调试器进行单步跟踪。
    """

    def wrapper():
        navigation_file_path = None
        task_success = False
        try:
            web_status_callback("系统初始化成功，开始运行任务...")

            # 运行实际任务
            task_success = task_func(*args, **kwargs)

            if task_success is True:
                web_status_callback("任务已成功完成！", status_type="SUCCESS")

                # 只有 run_batch_audit_loop 成功时，才设置 navigation_path
                if task_func == AUDITOR_INSTANCE.run_batch_audit_loop:
                    navigation_file_path = os.path.join(
                        OUTPUT_REPORT_DIR,
                        "navigation_report.html"
                    )
            else:
                web_status_callback("任务执行失败，请检查日志。", status_type="ERROR")

        except Exception as e:
            error_message = f"运行时错误: {e}"
            web_status_callback(f"发生未知错误: {error_message}", status_type="ERROR")
        finally:
            with STATUS_LOCK:
                # 任务完成后，设置运行状态为 False
                AUDIT_STATUS['running'] = False

                # 只有任务成功完成，并且报告文件确实存在时，才更新 navigation_path
                if task_success and navigation_file_path and os.path.exists(navigation_file_path):
                    # 转换为 Flask 路由
                    AUDIT_STATUS['navigation_path'] = NAVIGATION_REPORT_ROUTE

                for name in AUDIT_STATUS['agent_status']:
                    AUDIT_STATUS['agent_status'][name] = "待命"

    # ----------------------------------------------------
    # 关键修改：直接调用 wrapper() 而不是启动线程
    # ----------------------------------------------------
    wrapper()

    # 因为任务已在主线程中完成，所以可以直接返回成功响应
    return jsonify({"status": "success", "message": "任务流程已完成 (同步调试模式)。"}), 200

    # --- 调试模式修改结束 ---


#
# def _run_task_in_thread(task_func, *args, **kwargs):
#     """在新的线程中运行审计任务，并处理任务结束后的状态清理"""
#
#     def wrapper():
#         navigation_file_path = None
#         task_success = False
#         try:
#             web_status_callback("系统初始化成功，开始运行任务...")
#
#             # 运行实际任务
#             task_success = task_func(*args, **kwargs)
#
#             if task_success is True:
#                 web_status_callback("任务已成功完成！", status_type="SUCCESS")
#
#                 # 只有 run_batch_audit_loop 成功时，才设置 navigation_path
#                 if task_func == AUDITOR_INSTANCE.run_batch_audit_loop:
#                     navigation_file_path = os.path.join(
#                         OUTPUT_REPORT_DIR,
#                         "navigation_report.html"
#                     )
#             else:
#                 web_status_callback("任务执行失败，请检查日志。", status_type="ERROR")
#
#         except Exception as e:
#             error_message = f"运行时错误: {e}"
#             web_status_callback(f"发生未知错误: {error_message}", status_type="ERROR")
#         finally:
#             with STATUS_LOCK:
#                 AUDIT_STATUS['running'] = False
#
#                 # 只有任务成功完成，并且报告文件确实存在时，才更新 navigation_path
#                 if task_success and navigation_file_path and os.path.exists(navigation_file_path):
#                     # 转换为 Flask 路由
#                     AUDIT_STATUS['navigation_path'] = NAVIGATION_REPORT_ROUTE
#
#                 for name in AUDIT_STATUS['agent_status']:
#                     AUDIT_STATUS['agent_status'][name] = "待命"
#
#     # 启动线程，并返回成功的 JSON 响应
#     audit_thread = threading.Thread(target=wrapper)
#     audit_thread.start()
#     return jsonify({"status": "success", "message": "任务流程已启动。"}), 200

# ====================================================================
# 报告加载辅助函数 (增强 JSON 解析健壮性)
# ====================================================================

def _load_report_json(customer_id, month_str=None, report_type='audit'):
    """
    从 output_reports 目录加载最新的 JSON 报告，增强对 LLM 输出格式的容错性。
    """
    filepath = None
    if report_type == 'audit':
        report_path = os.path.join(OUTPUT_REPORT_DIR, customer_id, month_str)
        try:
            files = [f for f in os.listdir(report_path) if f.startswith('audit_report_R') and f.endswith('.json')]
            if not files:
                return None
            # 获取最新轮次的报告
            latest_file = sorted(files, key=lambda x: int(x.split('_R')[1].split('.')[0]))[-1]
            filepath = os.path.join(report_path, latest_file)
        except FileNotFoundError:
            return None

    elif report_type == 'profile':
        filepath = os.path.join(OUTPUT_REPORT_DIR, customer_id, 'summary', 'customer_profile.json')

    elif report_type == 'summary':
        filepath = os.path.join(OUTPUT_REPORT_DIR, 'system_summary_report.json')

    else:
        return None

    try:
        if not os.path.exists(filepath):
            return None

        # 按行读取文件，提高处理大文件的效率
        with open(filepath, 'r', encoding='utf-8') as f:
            content = ''.join(f.readlines())

        # --- 健壮性增强逻辑 ---
        # 1. 清理 LLM 可能输出的 Markdown JSON 围栏 (```json ... ```)
        content = content.strip()
        if content.startswith('```'):
            # 移除开头的 ``` 和可能的语言标识符 (如 json)
            content = content[content.find('{'):]
        if content.endswith('```'):
            # 移除结尾的 ```
            content = content[:content.rfind('```')]

        # 2. 尝试解析 JSON
        return json.loads(content)

    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        # 打印错误信息到控制台，以便调试
        print(f"致命错误: JSON 解析失败 {filepath}. 错误: {e}")
        # 返回 None，触发前端的安全模式
        return None
    except Exception as e:
        print(f"加载报告文件时发生未知错误 {filepath}: {e}")
        return None


# ====================================================================
# 路由定义
# ====================================================================

@app.route('/')
def index():
    """主控制面板页面"""
    # 修复：移除对 DATA_MANAGER_INSTANCE.profile_file 的引用
    # profile_file_name = DATA_MANAGER_INSTANCE.profile_file
    return render_template('index.html', max_rounds=MAX_AUDIT_ROUNDS)


@app.route('/get_status')
def get_status():
    """前端轮询此路由以获取实时状态"""
    with STATUS_LOCK:
        return jsonify(AUDIT_STATUS)


# --- 审计目标 API ---

@app.route('/api/targets', methods=['GET'])
def get_targets():
    """获取所有可用的客户和月份组合，用于填充下拉菜单"""
    try:
        # 直接使用 DataManager 获取目标
        targets = DATA_MANAGER_INSTANCE.get_all_audit_targets()

        customer_months = {}
        for customer_id, month_str in targets:
            if customer_id not in customer_months:
                customer_months[customer_id] = []
            customer_months[customer_id].append(month_str)

        return jsonify({"status": "success", "data": customer_months})
    except Exception as e:
        # 确保即使 DataManager 出现问题，也能返回结构化的错误信息
        return jsonify({"status": "error", "message": f"获取审计目标失败: {e}"}), 500


# --- 任务执行 API ---

@app.route('/api/run/batch', methods=['POST'])
def run_batch_task():
    """执行完整的批量审计和自我纠错流程"""
    if AUDIT_STATUS['running']:
        return jsonify({"status": "error", "message": "审计正在运行中。"}), 400

    # 确保 AUDITOR_INSTANCE 在访问其方法前被初始化
    if not _initialize_auditor():
        return jsonify({"status": "error", "message": "审计器初始化失败。"}), 500

    return _run_task_in_thread(AUDITOR_INSTANCE.run_batch_audit_loop)


@app.route('/api/run/single', methods=['POST'])
def run_single_task():
    """执行单月审计任务"""
    if AUDIT_STATUS['running']:
        return jsonify({"status": "error", "message": "审计正在运行中。"}), 400

    data = request.get_json()
    customer_id = data.get('customer_id')
    month_str = data.get('month_str')

    if not customer_id or not month_str:
        return jsonify({"status": "error", "message": "缺少客户ID或月份。"}), 400

    # 确保 AUDITOR_INSTANCE 在访问其方法前被初始化
    if not _initialize_auditor():
        return jsonify({"status": "error", "message": "审计器初始化失败。"}), 500

    return _run_task_in_thread(AUDITOR_INSTANCE.run_single_audit, customer_id, month_str)


@app.route('/api/run/profile', methods=['POST'])
def run_profile_task():
    """执行客户画像生成任务"""
    if AUDIT_STATUS['running']:
        return jsonify({"status": "error", "message": "审计正在运行中。"}), 400

    data = request.get_json()
    customer_id = data.get('customer_id')
    audit_all_months = data.get('audit_all_months', False)

    if not customer_id:
        return jsonify({"status": "error", "message": "缺少客户ID。"}), 400

    # 确保 AUDITOR_INSTANCE 在访问其方法前被初始化
    if not _initialize_auditor():
        return jsonify({"status": "error", "message": "审计器初始化失败。"}), 500

    return _run_task_in_thread(AUDITOR_INSTANCE.run_customer_profile, customer_id, audit_all_months)


@app.route('/api/run/summary', methods=['POST'])
def run_summary_task():
    """执行系统总总结报告生成任务"""
    if AUDIT_STATUS['running']:
        return jsonify({"status": "error", "message": "审计正在运行中。"}), 400

    # 确保 AUDITOR_INSTANCE 在访问其方法前被初始化
    if not _initialize_auditor():
        return jsonify({"status": "error", "message": "审计器初始化失败。"}), 500

    return _run_task_in_thread(AUDITOR_INSTANCE.run_system_summary)


# --- 报告渲染路由 ---

@app.route('/reports/audit/<customer_id>/<month_str>')
def render_audit_report(customer_id, month_str):
    """渲染单个客户的月度审计报告"""
    report_data = _load_report_json(customer_id, month_str, 'audit')
    if not report_data:
        abort(404, description="未找到指定的月度审计报告。")

    return render_template('audit_report_template.html', report=report_data, customer_id=customer_id,
                           month_str=month_str)


@app.route('/reports/profile/<customer_id>')
def render_profile_report(customer_id):
    """渲染客户画像报告 (修复 Jinja2 UndefinedError)"""
    report_data = _load_report_json(customer_id, report_type='profile')

    if not report_data:
        # 如果报告文件不存在或加载失败，提供一个最小化的安全结构
        report_data = {
            "customer_details": [],
            "historical_summary": [],
            "risk_analysis": [],
            "optimization_suggestions": [],
            "consistency_warning": "未找到客户画像报告文件，请先运行画像生成任务。",
            "customer_id": customer_id
        }

    return render_template('customer_profile_template.html', report=report_data, customer_id=customer_id)


@app.route('/reports/summary')
def render_summary_report():
    """渲染系统总总结报告 (修复 Jinja2 UndefinedError)"""
    report_data = _load_report_json(None, report_type='summary')

    if not report_data:
        # 如果报告加载失败，我们构造一个包含错误信息的结构，确保模板能安全处理
        report_data = {
            "overall_assessment": {"summary": "报告数据加载失败或内容为空。", "total_customers_audited": "N/A",
                                   "customers_with_compliance_issues": "N/A"},
            "executive_summary": "N/A",
            "conclusion": "报告数据加载失败或内容为空。",
            "report_period": "N/A",
            "cross_customer_analysis": {"systemic_risks_identified": [], "common_violations": []},
            "recommendations": {"immediate_actions": [], "process_improvements": [], "system_enhancements": []},
        }

    # 注入所有客户的月度报告数据，确保核心发现与问题汇总表能正确显示
    from export_reports import ReportExporter
    exporter = ReportExporter()
    report_data['all_customers_data'] = exporter._get_all_customers_data()

    # 注入当前日期作为备用
    if 'generation_date' not in report_data:
        report_data['generation_date'] = datetime.now().strftime("%Y年%m月%d日")

    return render_template('system_summary_template.html', report=report_data)


@app.route('/api/export', methods=['POST'])
def export_report():
    """导出报告接口"""
    try:
        data = request.get_json()
        export_type = data.get('type')
        export_format = data.get('format')
        customer_id = data.get('customer_id')
        month_str = data.get('month_str')

        if not export_type or not export_format:
            return jsonify({"status": "error", "message": "缺少导出类型或格式。"}), 400

        # 映射参数到ReportExporter期望的格式
        type_mapping = {
            'summary': 'all_users',
            'profile': 'single_user',
            'audit': 'single_month'
        }
        format_mapping = {
            'html': 'html',
            'word': 'docx'
        }

        # 转换参数
        mapped_type = type_mapping.get(export_type)
        mapped_format = format_mapping.get(export_format)

        if not mapped_type:
            return jsonify({"status": "error", "message": f"不支持的导出类型: {export_type}"}), 400
        if not mapped_format:
            return jsonify({"status": "error", "message": f"不支持的导出格式: {export_format}"}), 400

        from export_reports import ReportExporter
        exporter = ReportExporter(CONFIG_PATH)
        
        # 运行导出
        export_path = exporter.run_export(mapped_type, mapped_format, customer_id, month_str)
        
        if export_path and os.path.exists(export_path):
            # 统一处理所有文件类型的导出，确保浏览器下载而不是打开
            return send_from_directory(os.path.dirname(export_path), os.path.basename(export_path), as_attachment=True)
        else:
            return jsonify({"status": "error", "message": "导出文件生成失败。"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": f"导出失败: {e}"}), 500


@app.route(NAVIGATION_REPORT_ROUTE)
def serve_navigation_report():
    """服务导航报告文件 (使用定义的路由)"""
    # 此路由直接通过 send_from_directory 服务静态文件
    return send_from_directory(OUTPUT_REPORT_DIR, 'navigation_report.html')


# --- 知识库管理 API (保持不变) ---

@app.route('/api/kb/list', methods=['GET'])
def kb_list():
    """获取知识库文件列表及其元数据"""
    try:
        kb_list = DATA_MANAGER_INSTANCE.get_kb_list_with_metadata()
        return jsonify({"status": "success", "data": kb_list})
    except Exception as e:
        return jsonify({"status": "error", "message": f"获取知识库列表失败: {e}"}), 500


@app.route('/api/kb/upload', methods=['POST'])
def kb_upload():
    """上传新的政策文件"""
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "请求中未包含文件"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "未选择文件"}), 400

    success, message = DATA_MANAGER_INSTANCE.upload_kb_file(file)
    if success:
        return jsonify({"status": "success", "message": f"文件 {message} 上传成功，请编辑其元数据。"})
    else:
        return jsonify({"status": "error", "message": message}), 400


@app.route('/api/kb/metadata/<filename>', methods=['POST'])
def kb_update_metadata(filename):
    """更新指定文件的元数据"""
    try:
        data = request.get_json()

        description = data.get('description')
        applicable_types = data.get('applicable_types')
        usage_tier = data.get('usage_tier')
        is_selector_input = data.get('is_selector_input')

        if not isinstance(applicable_types, list):
            return jsonify({"status": "error", "message": "适用类型必须是列表。"}), 400

        success = DATA_MANAGER_INSTANCE.update_kb_file_metadata(
            filename, description, applicable_types, usage_tier, is_selector_input
        )

        if success:
            return jsonify({"status": "success", "message": f"文件 {filename} 元数据更新成功。"})
        else:
            return jsonify({"status": "error", "message": f"文件 {filename} 不存在或无法更新。"}), 404

    except Exception as e:
        return jsonify({"status": "error", "message": f"更新元数据失败: {e}"}), 500


@app.route('/api/kb/delete/<filename>', methods=['DELETE'])
def kb_delete(filename):
    """删除知识库文件"""
    success, message = DATA_MANAGER_INSTANCE.delete_kb_file(filename)
    if success:
        return jsonify({"status": "success", "message": message})
    else:
        return jsonify({"status": "error", "message": message}), 400


# --- 提示词管理 API (保持不变) ---

@app.route('/api/prompts', methods=['GET'])
def get_prompts():
    """获取所有提示词模板"""
    try:
        prompts = DATA_MANAGER_INSTANCE.get_prompt_templates()
        # 直接返回字典格式，与前端期望匹配
        return jsonify({"status": "success", "data": prompts})
    except Exception as e:
        return jsonify({"status": "error", "message": f"获取提示词失败: {e}"}), 500


@app.route('/api/prompts/<key>', methods=['POST'])
def update_prompt(key):
    """更新单个提示词模板"""
    try:
        data = request.get_json()
        content = data.get('content')

        if not content:
            return jsonify({"status": "error", "message": "提示词内容不能为空。"}), 400

        success = DATA_MANAGER_INSTANCE.update_prompt_template(key, content)

        if success:
            return jsonify({"status": "success", "message": f"提示词 '{key}' 更新成功。"}), 200
        else:
            return jsonify({"status": "error", "message": f"提示词 '{key}' 不存在或更新失败。"}), 404

    except Exception as e:
        return jsonify({"status": "error", "message": f"更新提示词失败: {e}"}), 500





# --- 规则引擎管理 API ---

@app.route('/api/rules', methods=['GET'])
def get_rules():
    """获取所有动态审计规则"""
    try:
        rules_file = os.path.join('knowledge_base', 'dynamic_rules.json')
        if not os.path.exists(rules_file):
            return jsonify({"status": "success", "data": []})
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify({"status": "success", "data": data.get('dynamic_rules', [])})
    except Exception as e:
        return jsonify({"status": "error", "message": f"获取规则失败: {e}"}), 500


@app.route('/api/rules', methods=['POST'])
def add_rule():
    """添加新规则"""
    try:
        new_rule = request.get_json()
        rules_file = os.path.join('knowledge_base', 'dynamic_rules.json')
        
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        data['dynamic_rules'].append(new_rule)
        
        with open(rules_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        return jsonify({"status": "success", "message": "规则添加成功"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"添加规则失败: {e}"}), 500


@app.route('/api/rules/<rule_id>', methods=['PUT'])
def update_rule(rule_id):
    """更新现有规则"""
    try:
        updated_rule = request.get_json()
        rules_file = os.path.join('knowledge_base', 'dynamic_rules.json')
        
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        found = False
        for i, rule in enumerate(data['dynamic_rules']):
            if rule['id'] == rule_id:
                data['dynamic_rules'][i] = updated_rule
                found = True
                break
        
        if not found:
            return jsonify({"status": "error", "message": "未找到该规则"}), 404
            
        with open(rules_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        return jsonify({"status": "success", "message": "规则更新成功"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"更新规则失败: {e}"}), 500


@app.route('/api/rules/<rule_id>', methods=['DELETE'])
def delete_rule(rule_id):
    """删除规则"""
    try:
        rules_file = os.path.join('knowledge_base', 'dynamic_rules.json')
        
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        data['dynamic_rules'] = [r for r in data['dynamic_rules'] if r['id'] != rule_id]
        
        with open(rules_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        return jsonify({"status": "success", "message": "规则删除成功"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"删除规则失败: {e}"}), 500


# --- 系统设置 API (新增) ---

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """获取当前的审计设置"""
    try:
        config = configparser.ConfigParser()
        config.read(CONFIG_PATH, encoding='utf-8')

        settings = {}
        if 'AUDIT_SETTINGS' in config:
            # 确保布尔值和数字类型正确转换，字段名使用小写以匹配前端期望
            settings['enable_review_agent'] = config.getboolean('AUDIT_SETTINGS', 'ENABLE_REVIEW_AGENT', fallback=True)
            settings['enable_cross_month_consistency'] = config.getboolean('AUDIT_SETTINGS', 'ENABLE_CONSISTENCY_CHECK',
                                                                     fallback=True)
            settings['max_audit_rounds'] = config.getint('AUDIT_SETTINGS', 'MAX_AUDIT_ROUNDS', fallback=3)
        else:
            # 提供默认值以防配置缺失，字段名使用小写以匹配前端期望
            settings = {
                'enable_review_agent': True,
                'enable_cross_month_consistency': True,
                'max_audit_rounds': 3
            }

        return jsonify({"status": "success", "data": settings})
    except Exception as e:
        return jsonify({"status": "error", "message": f"获取设置失败: {e}"}), 500


@app.route('/api/settings', methods=['POST'])
def update_settings():
    """更新审计设置"""
    try:
        data = request.get_json()

        config = configparser.ConfigParser()
        config.read(CONFIG_PATH, encoding='utf-8')

        if 'AUDIT_SETTINGS' not in config:
            config['AUDIT_SETTINGS'] = {}

        # 字段名映射：前端小写字段名 -> 配置文件大写字段名
        field_mapping = {
            'enable_review_agent': 'ENABLE_REVIEW_AGENT',
            'enable_cross_month_consistency': 'ENABLE_CONSISTENCY_CHECK',
            'max_audit_rounds': 'MAX_AUDIT_ROUNDS'
        }

        # 确保只更新传入的字段，并保持字符串格式
        for frontend_field, config_field in field_mapping.items():
            if frontend_field in data:
                if config_field == 'MAX_AUDIT_ROUNDS':
                    # 确保轮次是正整数
                    rounds = int(data[frontend_field])
                    if rounds < 1: rounds = 1
                    config['AUDIT_SETTINGS'][config_field] = str(rounds)
                else:
                    config['AUDIT_SETTINGS'][config_field] = str(data[frontend_field])

        with open(CONFIG_PATH, 'w', encoding='utf-8') as configfile:
            config.write(configfile)

        return jsonify(
            {"status": "success", "message": "审计设置更新成功。请注意，部分设置可能需要重启系统才能完全生效。"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"更新设置失败: {e}"}), 500


# 确保 Flask 能够找到报告目录
@app.before_request
def setup_report_dir():
    # 确保在请求处理前，目录存在（虽然在初始化时已经做过，但作为安全措施保留）
    if not os.path.isdir(OUTPUT_REPORT_DIR):
        os.makedirs(OUTPUT_REPORT_DIR, exist_ok=True)


if __name__ == '__main__':
    # 在主入口点再次检查目录，确保独立运行时的健壮性
    if not os.path.isdir(OUTPUT_REPORT_DIR):
        os.makedirs(OUTPUT_REPORT_DIR, exist_ok=True)

    app.run(debug=True, host='0.0.0.0', port=5000)
