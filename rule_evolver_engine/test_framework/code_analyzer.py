#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代码质量分析器
静态分析生成的规则代码，检测潜在问题
"""

import re
import ast
from typing import List, Dict, Set, Any


class CodeQualityAnalyzer:
    """规则代码质量分析器"""
    
    # 禁止使用的变量名（不存在的变量）
    FORBIDDEN_VARS = {
        'customer_name', 'user_voltage', 'total_bill', 'energy_consumption',
        'price', 'fee', 'bill_amount', 'calculated_amount', 'user_category',
        'customer_voltage', 'voltage_level', 'capacity_value', 'total_power'
    }
    
    # 必须存在的预注入变量（白名单）
    ALLOWED_VARS = {
        # 核心数据源
        'df', 'profile', 'pd',
        # 预处理业务指标
        'capacity', 'voltage', 'total_energy', 'total_fee_yuan', 'base_fee_val',
        'category', 'billing_system', 'raw_category', 'raw_system', 'customer_id',
        # 预匹配列名变量
        'col_energy', 'col_price_dg', 'col_fee_dg', 'col_price_sp', 'col_price_xs',
        'col_price_xt', 'col_price_daigou', 'col_fee_sp', 'col_category_bill',
        'col_time_period', 'col_metering_point',
        # 配置与输出
        'rules_config', 'month_rules', 'lookup_month', 'findings',
        # 辅助函数
        'get_col', 'load_kb_json'
    }
    
    def __init__(self):
        self.issues = []
    
    def check_forbidden_variables(self, code: str) -> List[str]:
        """
        检测禁止使用的变量名
        
        Args:
            code: 规则代码
            
        Returns:
            发现的禁止变量列表
        """
        found_forbidden = []
        
        for var in self.FORBIDDEN_VARS:
            # 使用单词边界匹配，避免误报
            pattern = r'\b' + re.escape(var) + r'\b'
            if re.search(pattern, code):
                found_forbidden.append(var)
        
        return found_forbidden
    
    def check_hardcoded_columns(self, code: str) -> List[str]:
        """
        检测硬编码的DataFrame列名
        
        Args:
            code: 规则代码
            
        Returns:
            发现的硬编码列名列表
        """
        # 匹配 df['列名'] 或 df["列名"] 模式
        pattern = r"df\[(['\"])(.*?)\1\]"
        matches = re.findall(pattern, code)
        
        hardcoded_columns = [match[1] for match in matches]
        
        return hardcoded_columns
    
    def check_safe_dict_access(self, code: str) -> Dict[str, Any]:
        """
        检查是否使用安全的字典访问模式
        
        Args:
            code: 规则代码
            
        Returns:
            包含safe_access和unsafe_access的字典
        """
        # 安全访问: profile.get('key', default)
        safe_pattern = r"profile\.get\(['\"].*?['\"].*?\)"
        safe_accesses = re.findall(safe_pattern, code)
        
        # 不安全访问: profile['key']
        unsafe_pattern = r"profile\[(['\"])(.*?)\1\]"
        unsafe_accesses = re.findall(unsafe_pattern, code)
        
        return {
            'safe_count': len(safe_accesses),
            'unsafe_accesses': [match[1] for match in unsafe_accesses],
            'is_safe': len(unsafe_accesses) == 0
        }
    
    def check_findings_format(self, code: str) -> Dict[str, Any]:
        """
        检查findings.append的格式是否正确
        
        Args:
            code: 规则代码
            
        Returns:
            格式检查结果字典
        """
        # 查找所有 findings.append 调用
        pattern = r"findings\.append\({([^}]+)}\)"
        matches = re.findall(pattern, code, re.DOTALL)
        
        required_keys = ['item', 'policy_basis', 'finding', 'conclusion', 'bill_value', 'calculated_value']
        
        results = {
            'total_findings': len(matches),
            'valid_findings': 0,
            'invalid_findings': []
        }
        
        for i, match in enumerate(matches):
            # 简单检查是否包含必要的键
            has_all_keys = all(key in match for key in required_keys)
            
            if has_all_keys:
                results['valid_findings'] += 1
            else:
                missing_keys = [key for key in required_keys if key not in match]
                results['invalid_findings'].append({
                    'index': i,
                    'missing_keys': missing_keys
                })
        
        return results
    
    def extract_used_variables(self, code: str) -> Set[str]:
        """
        提取代码中使用的所有变量名
        
        Args:
            code: 规则代码
            
        Returns:
            变量名集合
        """
        try:
            # 使用AST解析代码
            tree = ast.parse(code)
            
            variables = set()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    variables.add(node.id)
            
            return variables
        except SyntaxError:
            # 如果代码有语法错误，返回空集合
            return set()
    
    def check_variable_usage(self, code: str) -> Dict[str, Any]:
        """
        检查变量使用情况
        
        Args:
            code: 规则代码
            
        Returns:
            变量使用分析结果
        """
        used_vars = self.extract_used_variables(code)
        
        # 过滤掉Python内置名称和常见库
        builtin_names = {'print', 'len', 'str', 'int', 'float', 'list', 'dict', 'set', 'tuple', 
                        'range', 'enumerate', 'zip', 'map', 'filter', 'sum', 'min', 'max', 'abs',
                        'round', 'all', 'any', 'sorted', 'reversed'}
        
        used_vars = used_vars - builtin_names
        
        # 检查未在白名单中的变量
        unknown_vars = used_vars - self.ALLOWED_VARS - {'findings'}  # findings不算未知
        
        # 检查使用了哪些预定义变量
        used_allowed_vars = used_vars & self.ALLOWED_VARS
        
        return {
            'total_vars': len(used_vars),
            'unknown_vars': list(unknown_vars),
            'used_allowed_vars': list(used_allowed_vars),
            'has_unknown': len(unknown_vars) > 0
        }
    
    def analyze(self, code: str) -> Dict[str, Any]:
        """
        执行完整的代码质量分析
        
        Args:
            code: 规则代码
            
        Returns:
            完整的分析报告
        """
        report = {
            'code_length': len(code),
            'checks': {}
        }
        
        # 1. 检查禁止变量
        forbidden = self.check_forbidden_variables(code)
        report['checks']['forbidden_variables'] = {
            'found': forbidden,
            'count': len(forbidden),
            'passed': len(forbidden) == 0
        }
        
        # 2. 检查硬编码列名
        hardcoded = self.check_hardcoded_columns(code)
        report['checks']['hardcoded_columns'] = {
            'found': hardcoded,
            'count': len(hardcoded),
            'passed': len(hardcoded) == 0
        }
        
        # 3. 检查安全字典访问
        dict_access = self.check_safe_dict_access(code)
        report['checks']['safe_dict_access'] = dict_access
        report['checks']['safe_dict_access']['passed'] = dict_access['is_safe']
        
        # 4. 检查findings格式
        findings_check = self.check_findings_format(code)
        report['checks']['findings_format'] = findings_check
        report['checks']['findings_format']['passed'] = (
            findings_check['total_findings'] > 0 and 
            len(findings_check['invalid_findings']) == 0
        )
        
        # 5. 检查变量使用
        var_usage = self.check_variable_usage(code)
        report['checks']['variable_usage'] = var_usage
        report['checks']['variable_usage']['passed'] = not var_usage['has_unknown']
        
        # 计算总体分数
        passed_checks = sum(1 for check in report['checks'].values() if check.get('passed', False))
        total_checks = len(report['checks'])
        report['score'] = (passed_checks / total_checks) * 100 if total_checks > 0 else 0
        report['passed_checks'] = passed_checks
        report['total_checks'] = total_checks
        report['all_passed'] = passed_checks == total_checks
        
        return report
    
    def generate_summary(self, report: Dict[str, Any]) -> str:
        """
        生成可读的分析摘要
        
        Args:
            report: analyze方法返回的报告
            
        Returns:
            格式化的摘要文本
        """
        lines = []
        lines.append("=== 代码质量分析报告 ===")
        lines.append(f"代码长度: {report['code_length']} 字符")
        lines.append(f"质量分数: {report['score']:.1f}/100")
        lines.append(f"通过检查: {report['passed_checks']}/{report['total_checks']}")
        lines.append("")
        
        checks = report['checks']
        
        # 1. 禁止变量
        fv = checks['forbidden_variables']
        status = "✅" if fv['passed'] else "❌"
        lines.append(f"{status} 禁止变量检查: {fv['count']} 个问题")
        if not fv['passed']:
            lines.append(f"   发现: {', '.join(fv['found'])}")
        
        # 2. 硬编码列名
        hc = checks['hardcoded_columns']
        status = "✅" if hc['passed'] else "⚠️ "
        lines.append(f"{status} 硬编码列名检查: {hc['count']} 个问题")
        if not hc['passed']:
            lines.append(f"   发现: {', '.join(hc['found'])}")
        
        # 3. 安全访问
        sa = checks['safe_dict_access']
        status = "✅" if sa['passed'] else "⚠️ "
        unsafe_msg = '全部安全' if sa['passed'] else f"{len(sa['unsafe_accesses'])} 个不安全"
        lines.append(f"{status} 安全字典访问: {unsafe_msg}")
        if not sa['passed']:
            lines.append(f"   不安全访问: {', '.join(sa['unsafe_accesses'])}")
        
        # 4. findings格式
        ff = checks['findings_format']
        status = "✅" if ff['passed'] else "❌"
        lines.append(f"{status} findings格式: {ff['valid_findings']}/{ff['total_findings']} 正确")
        if not ff['passed'] and ff['invalid_findings']:
            for invalid in ff['invalid_findings']:
                lines.append(f"   findings[{invalid['index']}] 缺少: {', '.join(invalid['missing_keys'])}")
        
        # 5. 变量使用
        vu = checks['variable_usage']
        status = "✅" if vu['passed'] else "⚠️ "
        lines.append(f"{status} 变量使用: {vu['total_vars']} 个变量，{len(vu['unknown_vars'])} 个未知")
        if not vu['passed']:
            lines.append(f"   未知变量: {', '.join(vu['unknown_vars'][:10])}")  # 只显示前10个
        
        lines.append("")
        lines.append(f"总体评价: {'通过 ✅' if report['all_passed'] else '存在问题 ⚠️'}")
        
        return "\n".join(lines)


if __name__ == '__main__':
    # 测试代码
    test_code = """
# 测试代码示例
if col_energy:
    total = df[col_energy].sum()

voltage_str = str(profile.get('电压等级', '未知'))
bad_access = profile['用电类别']  # 不安全访问

findings.append({
    'item': '电量校验',
    'policy_basis': '电量规则',
    'finding': '发现问题',
    'conclusion': '存在风险',
    'bill_value': '100',
    'calculated_value': '120'
})
"""
    
    print("=== 代码质量分析器测试 ===\n")
    
    analyzer = CodeQualityAnalyzer()
    report = analyzer.analyze(test_code)
    
    print(analyzer.generate_summary(report))
    
    print("\n=== 测试完成 ===")
