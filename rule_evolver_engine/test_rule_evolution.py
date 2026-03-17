
# test_rule_evolution.py
import json
import os
import pandas as pd
import sys
import re
from io import StringIO

#虚拟数据字典（每个字段的含义与合法取值）
VIRTUAL_DATA_DICT = {
    "capacity": {"val": 1000.0, "desc": "变压器容量(kVA)", "range": ">=0"},
    "voltage": {"val": "10kV", "desc": "电压等级", "options": ["10kV", "35kV", "110kV"]},
    "base_fee_val": {"val": 5000.0, "desc": "基本电费(元)", "range": ">=0"},
    "billing_system": {"val": "两部制", "desc": "计费方式", "options": ["两部制", "单一制"]},
    "category": {"val": "大工业用电", "desc": "用电类别", "options": ["大工业用电", "一般工商业"]},
    "total_energy": {"val": 50000.0, "desc": "总电量(kWh)"},
    "col_energy": {"val": "电量", "desc": "电量列名"},
    "col_time_period": {"val": "时段类型", "desc": "时段类型列名"},
    # 可以继续扩展...
}


def parse_number(val):
    """从字符串中提取数字的助手函数"""
    if isinstance(val, (int, float)):
        return float(val)
    if not val:
        return 0.0
    match = re.search(r'(\d+\.?\d*)', str(val))
    return float(match.group(1)) if match else 0.0

# 模拟 auditor_agent.py 中的执行环境
#def run_sandbox_test(rule_json_str, test_data_path, mock_profile=None):
def run_sandbox_test(rule_json_str, test_data_path, profile_path):
    """
    在沙箱环境中测试单条规则
    """
    try:
        rule = json.loads(rule_json_str)
        code = rule.get("code", "")
        
        # 准备模拟上下文
        findings = []
        missing_fields_accessed = [] # 记录代码访问了但数据中缺失的字段
        
        # 加载测试数据 (模拟 DataManager 行为)
        # 这里简单读取一个 csv 作为 df
        if os.path.exists(test_data_path):
            df = pd.read_csv(test_data_path)
        else:
            df = pd.DataFrame()

        if os.path.exists(profile_path):
            profile_df = pd.read_csv(profile_path)
            profile = profile_df.to_dict(orient='records')[0]
        else:
            profile = pd.DataFrame().to_dict(orient='records')[0] if not profile_df.empty else {}
            
        # --- 辅助函数：安全获取变量，若缺失则记录并返回虚拟值 ---
        def get_safe_var(var_name, real_val):
            # 如果真实值为 None, 0 (对于列名), 或空字符串，且字典里有备选
            is_missing = real_val is None or real_val == "" or (isinstance(real_val, pd.DataFrame) and real_val.empty)
            
            if is_missing and var_name in VIRTUAL_DATA_DICT:
                missing_fields_accessed.append({
                    "field": var_name,
                    "desc": VIRTUAL_DATA_DICT[var_name]["desc"],
                    "virtual_val": VIRTUAL_DATA_DICT[var_name]["val"]
                })
                return VIRTUAL_DATA_DICT[var_name]["val"]
            return real_val

        '''
        profile = {
            "客户编号": "1021MOCK",
            "用电类别": "大工业用电",
            "电压等级": "10kV",
            "合同容量": 1000.0,
            "有功总电量": 5000.0,
            "有功变损电量": 100.0,
            "基本电费": 2000.0,
            "电费年月": "202401",
            "代购电价名称": 1002011,
            "尖电量": 0.0,
            "峰电量": 40026.0,
            "平电量": 31704.0,
            "谷电量": 14082.0
        }
        
        if mock_profile:
            profile.update(mock_profile)
        '''
        # 模拟 auditor_agent.py 中的变量注入逻辑
        # 预先计算真实值
        real_capacity = float(profile.get("合同容量", 0))
        real_voltage = str(profile.get("电压等级", ""))
        real_billing_system = "两部制" if "两部制" in str(profile.get("用电类别", "")) or "大工业" in str(profile.get("用电类别", "")) else "单一制"
        
        # 注入变量（通过 get_safe_var 包装）
        context = {
            "df": df,
            "pd": pd,
            "profile": profile,
            "findings": findings,
            "capacity": get_safe_var("capacity", real_capacity),
            "voltage": get_safe_var("voltage", real_voltage),
            "total_energy": get_safe_var("total_energy", float(profile.get("有功总电量", 0))),
            "base_fee_val": get_safe_var("base_fee_val", float(profile.get("基本电费", 0))),
            "billing_system": get_safe_var("billing_system", real_billing_system),
            "category": get_safe_var("category", str(profile.get("用电类别", ""))),
            "lookup_month": str(profile.get("电费年月", "202401")),
            "parse_number": parse_number,
            "get_col": lambda d, names: next((c for c in names if c in d.columns), None),
            # 列名也进行虚拟保护
            "col_energy": get_safe_var("col_energy", next((c for c in ["计费电量", "电量"] if c in df.columns), None)),
            "col_time_period": get_safe_var("col_time_period", next((c for c in ["时段类型", "时段"] if c in df.columns), None)),
            "rules_config": {},
            "month_rules": {}
        }
        
        # 执行代码
        exec(code, context, context)

        # 从规则上下文读取“无目标取值字段”
        missing_value_fields = context.get("missing_value_fields", [])
        if not isinstance(missing_value_fields, list):
            missing_value_fields = []

        if missing_fields_accessed:
            fields_str = ", ".join([f"{m['field']}({m['desc']})" for m in missing_fields_accessed])
            findings.append({
                "item": "数据完整性提示",
                "conclusion": "虚拟运行",
                "finding": f"由于测试数据缺失以下字段，系统使用了虚拟字典值进行模拟运行: {fields_str}",
                "policy_basis": "系统自动注入"
            })

        return {
            "success": True,
            "findings_count": len([f for f in findings if f.get('conclusion') != '虚拟运行']),
            "findings": findings,
            "virtual_usage": missing_fields_accessed, # 返回给前端展示
            "missing_value_fields": missing_value_fields # 新增：无目标取值字段
        }
    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

if __name__ == "__main__":
    # 命令行调用示例: python test_rule_evolution.py '{"code": "..."}' "path/to/test.csv"
    if len(sys.argv) > 2:
        result = run_sandbox_test(sys.argv[1], sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("Usage: python test_rule_evolution.py <rule_json> <test_csv_path>")