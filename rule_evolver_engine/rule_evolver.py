#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
规则演进引擎 (Rule Evolver Engine)
自动化电力审计规则的生成、测试和更新流程
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path
import glob
import shutil

# 添加父目录到 Python 路径，以便导入 llm_client
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm_client import LLMClient
from test_rule_evolution import run_sandbox_test


class RuleEvolver:
    """规则演进引擎主类"""
    
    def __init__(self, base_dir=None):
        """初始化规则演进引擎"""
        if base_dir is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        
        self.base_dir = Path(base_dir)
        self.kb_dir = self.base_dir / "knowledge_base"
        self.rules_file = self.kb_dir / "dynamic_rules.json"
        self.log_file = self.base_dir / "evolution_log.json"
        self.guide_file = self.base_dir / "RULE_DEVELOPMENT_GUIDE.md"
        
        # 初始化 LLM 客户端（使用父目录的 config.ini）
        config_path = self.base_dir.parent / "config.ini"
        self.llm_client = LLMClient(config_path=str(config_path))
        
        # 加载开发指南
        self.dev_guide = self._load_dev_guide()
        
    def _load_dev_guide(self):
        """加载开发指南"""
        if not self.guide_file.exists():
            return "规则开发指南未找到"
        
        with open(self.guide_file, 'r', encoding='utf-8') as f:
            return f.read()
    
    def _load_existing_rules(self):
        """加载现有规则"""
        if not self.rules_file.exists():
            return []
        
        with open(self.rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('rules', [])
    
    def _save_rules(self, rules):
        """保存规则到 JSON 文件"""
        # 备份原文件
        if self.rules_file.exists():
            backup_file = self.rules_file.parent / f"dynamic_rules_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            shutil.copy(self.rules_file, backup_file)
            print(f"已备份原规则文件到: {backup_file}")
        
        # 保存新规则
        with open(self.rules_file, 'w', encoding='utf-8') as f:
            json.dump({"rules": rules}, f, ensure_ascii=False, indent=2)
        print(f"规则已更新: {self.rules_file}")
    
    def _log_evolution(self, log_entry):
        """记录演进日志"""
        logs = []
        if self.log_file.exists():
            with open(self.log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        
        logs.append(log_entry)
        
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    
    def scan_policies(self):
        """扫描所有政策文件"""
        policy_files = []
        
        # 扫描所有 .md 文件（政策文件）
        for pattern in ['*.md', '**/*.md']:
            for file_path in self.kb_dir.glob(pattern):
                # 排除特殊文件
                if file_path.name not in ['动态规则生成说明书.md', 'README.md']:
                    policy_files.append(file_path)
        
        return sorted(policy_files)
    
    def analyze_policy(self, policy_file):
        """分析单个政策文件并生成规则"""
        print(f"\n{'='*60}")
        print(f"分析政策文件: {policy_file.name}")
        print(f"{'='*60}\n")
        
        # 读取政策内容
        with open(policy_file, 'r', encoding='utf-8') as f:
            policy_content = f.read()
        
        # 读取现有规则
        existing_rules = self._load_existing_rules()
        
        # 构造 LLM 提示词
        prompt = self._build_analysis_prompt(policy_content, existing_rules, policy_file.name)
        
        # 调用 LLM 分析
        messages = [
            {"role": "system", "content": "你是一个电力审计规则开发专家。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm_client.generate_completion(messages)
        
        if not response:
            print("LLM 调用失败")
            return None
        
        print(f"\n{'='*60}")
        print("LLM 分析结果:")
        print(f"{'='*60}")
        print(response)
        
        # 解析 LLM 返回的规则 JSON
        rule_json = self._extract_json_from_response(response)
        
        if not rule_json:
            print("未能从 LLM 响应中提取规则 JSON")
            return None
        
        return rule_json
    
    def _build_analysis_prompt(self, policy_content, existing_rules, policy_filename):
        """构造分析提示词"""
        existing_rule_names = [r.get('name', '') for r in existing_rules]
        
        prompt = f"""
## 任务说明
分析以下电价政策文件，判断是否需要创建新的审计规则或更新现有规则。

## 政策文件名
{policy_filename}

## 政策内容
```
{policy_content[:5000]}  
```

## 现有规则列表
{json.dumps(existing_rule_names, ensure_ascii=False, indent=2)}

## 开发指南（精简版）
{self._get_guide_summary()}

## 你的任务
1. 分析该政策的核心审计要点（如：电价标准、峰谷比例、基本电费计算等）
2. 判断是否需要新建规则（如果现有规则中没有覆盖）
3. 如果需要新建，请生成完整的规则 JSON，包含：
   - name: 规则名称（简洁且具有描述性）
   - description: 规则自然语言描述
   - priority: 优先级（1-100，越大越优先）
   - code: Python 审计代码（字符串形式，可直接 exec()）

## 代码要求
- 使用注入的变量：df（DataFrame）、capacity、voltage、total_energy、base_fee_val等
- 审计结果通过 `findings.append({{...}})` 添加
- 代码必须是完整的、可执行的 Python 代码块

## 输出格式
如果需要新建规则，请按以下格式返回（纯 JSON，不要Markdown代码块）：
{{
  "action": "create",
  "rule": {{
    "name": "规则名称",
    "description": "规则描述",
    "priority": 50,
    "code": "Python代码字符串"
  }}
}}

如果不需要新建规则，返回：
{{
  "action": "skip",
  "reason": "原因说明"
}}
"""
        return prompt
    
    def _get_guide_summary(self):
        """获取开发指南摘要"""
        return """
### 可用变量
- df: 电费数据 DataFrame
- capacity: 变压器容量（可能是字符串，如 "1000kVA"）
- voltage: 电压等级（可能是字符串，如 "10kV" 或 "1-10(20)千伏"）
- total_energy: 总电量
- base_fee_val: 基本电费
- billing_system: 计费方式（两部制/单一制）
- category: 用电类别

### 助手函数
- **parse_number(val)**: 从包含单位的字符串中提取数字。例如：
  - `parse_number("10kV")` 返回 `10.0`
  - `parse_number("1000kVA")` 返回 `1000.0`
  - `parse_number("1-10(20)千伏")` 返回 `1.0`
  - 在进行数值比较前，**必须对 voltage 和 capacity 使用此函数**

### 输出格式
```python
findings.append({
    'check_item': '检查项名称',
    'status': '正常' or '异常',
    'description': '具体描述'
})
```

### 示例代码
```python
# 检查电压等级（使用 parse_number 处理字符串）
voltage_num = parse_number(voltage)
if 1 <= voltage_num <= 20:
    target_price = 100.5
    # 校验逻辑...

# 检查峰谷比例
peak_energy = df[df['时段'] == '高峰']['电量(kWh)'].sum()
valley_energy = df[df['时段'] == '低谷']['电量(kWh)'].sum()
if peak_energy > 0 and valley_energy > 0:
    ratio = peak_energy / valley_energy
    if ratio > 2.0:
        findings.append({
            'check_item': '峰谷比例异常',
            'status': '异常',
            'description': f'峰谷比例为 {ratio:.2f}，超过正常范围'
        })
```
"""
    
    def _extract_json_from_response(self, response):
        """从 LLM 响应中提取 JSON"""
        if not response:
            return None
            
        # 尝试直接解析
        try:
            return json.loads(response)
        except:
            pass
        
        # 尝试提取 JSON 代码块
        import re
        json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass
        
        # 尝试查找包含关键字段的裸 JSON
        json_match = re.search(r'(\{[\s\S]*?("(action|name)"[\s\S]*?)\})', response)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass
        
        return None
    
    def _clean_code(self, code):
        """清理 LLM 生成的代码中的转义字符"""
        if not code:
            return code
        
        # 将常见的转义序列转换为真实字符
        # 注意：这里使用 encode().decode('unicode_escape') 方法
        # 但需要小心处理，因为可能会影响代码中的真实字符串
        
        # 方法1：简单替换（推荐，更安全）
        cleaned = code.replace('\\n', '\n')
        cleaned = cleaned.replace('\\t', '\t')
        cleaned = cleaned.replace('\\r', '\r')
        cleaned = cleaned.replace("\\'", "'")
        cleaned = cleaned.replace('\\"', '"')
        
        return cleaned
    
    def test_and_fix_rule(self, rule_json, max_attempts=5):
        """测试规则并自动修正（最多尝试 max_attempts 次）"""
        print(f"\n{'='*60}")
        print("开始测试生成的规则...")
        print(f"{'='*60}\n")
        
        test_csv = self.base_dir.parent / "input_data" / "1021客户1" / "202401" / "202401.csv"
        
        if not test_csv.exists():
            print(f"警告: 测试数据文件不存在: {test_csv}")
            print("跳过测试环节")
            return rule_json, True
        
        for attempt in range(1, max_attempts + 1):
            print(f"\n--- 测试尝试 {attempt}/{max_attempts} ---")
            
            # 清理代码中的转义字符
            if 'code' in rule_json:
                rule_json['code'] = self._clean_code(rule_json['code'])
                print(f"代码已清理，长度: {len(rule_json['code'])} 字符")
            
            # 运行沙盒测试
            rule_str = json.dumps(rule_json, ensure_ascii=False)
            test_result = run_sandbox_test(rule_str, str(test_csv))
            
            if test_result.get('success'):
                print(f"✓ 测试通过！发现 {test_result['findings_count']} 条审计结果")
                return rule_json, True
            else:
                error_info = test_result.get('error', '')
                traceback_info = test_result.get('traceback', '')
                print(f"✗ 测试失败: {error_info}")
                
                if attempt < max_attempts:
                    print(f"\n尝试通过 LLM 修正代码...")
                    rule_json = self._fix_rule_with_llm(rule_json, error_info, traceback_info)
                    if not rule_json:
                        print("LLM 修正失败")
                        return None, False
                else:
                    print(f"\n已达到最大尝试次数 ({max_attempts})，放弃")
                    return None, False
        
        return None, False
    
    def _fix_rule_with_llm(self, rule_json, error_info, traceback_info):
        """使用 LLM 修正代码"""
        prompt = f"""
## 任务说明
以下 Python 审计规则代码执行时出现错误，请修正代码。

## 原始规则
```json
{json.dumps(rule_json, ensure_ascii=False, indent=2)}
```

## 错误信息
{error_info}

## 错误堆栈
```
{traceback_info}
```

## 修正要求
1. 仔细分析错误原因
2. 修正代码中的语法错误或逻辑错误
3. 确保代码可以正确执行
4. 保持规则的 name、description、priority 不变

## 输出格式
请返回修正后的完整规则 JSON（不要Markdown代码块）：
{{
  "name": "...",
  "description": "...",
  "priority": ...,
  "code": "修正后的Python代码"
}}
"""
        
        messages = [
            {"role": "system", "content": "你是一个 Python 代码调试专家。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm_client.generate_completion(messages)
        
        if not response:
            return None
        
        print("\nLLM 修正结果:")
        print(response[:500])
        
        fixed_rule = self._extract_json_from_response(response)
        return fixed_rule
    
    def evolve_all(self):
        """分析所有政策并演进规则"""
        print(f"\n{'#'*60}")
        print("# 规则演进引擎启动")
        print(f"# 工作目录: {self.base_dir}")
        print(f"{'#'*60}\n")
        
        policy_files = self.scan_policies()
        print(f"发现 {len(policy_files)} 个政策文件")
        
        existing_rules = self._load_existing_rules()
        print(f"现有规则数量: {len(existing_rules)}")
        
        new_rules_count = 0
        
        for policy_file in policy_files:
            # 分析政策
            rule_json = self.analyze_policy(policy_file)
            
            if not rule_json:
                continue
            
            action = rule_json.get('action', 'skip')
            
            if action == 'skip':
                reason = rule_json.get('reason', '无需新建规则')
                print(f"跳过: {reason}")
                continue
            
            if action == 'create':
                rule = rule_json.get('rule')
                if not rule:
                    print("警告: 未找到规则定义")
                    continue
                
                # 测试并修正规则
                fixed_rule, success = self.test_and_fix_rule(rule)
                
                if success and fixed_rule:
                    # 添加到规则列表
                    existing_rules.append(fixed_rule)
                    new_rules_count += 1
                    
                    # 记录日志
                    log_entry = {
                        'timestamp': datetime.now().isoformat(),
                        'policy_file': policy_file.name,
                        'action': 'create',
                        'rule_name': fixed_rule.get('name'),
                        'status': 'success'
                    }
                    self._log_evolution(log_entry)
                    
                    print(f"\n✓ 成功添加新规则: {fixed_rule.get('name')}")
                else:
                    print(f"\n✗ 规则创建失败")
        
        # 保存更新后的规则
        if new_rules_count > 0:
            self._save_rules(existing_rules)
            print(f"\n{'='*60}")
            print(f"演进完成！新增 {new_rules_count} 条规则")
            print(f"{'='*60}")
        else:
            print(f"\n{'='*60}")
            print(f"演进完成！未新增规则")
            print(f"{'='*60}")
    
    def show_log(self):
        """显示演进日志"""
        if not self.log_file.exists():
            print("暂无演进日志")
            return
        
        with open(self.log_file, 'r', encoding='utf-8') as f:
            logs = json.load(f)
        
        print(f"\n{'='*60}")
        print(f"规则演进日志（共 {len(logs)} 条）")
        print(f"{'='*60}\n")
        
        for log in logs[-10:]:  # 只显示最近10条
            print(f"时间: {log['timestamp']}")
            print(f"政策: {log['policy_file']}")
            print(f"操作: {log['action']}")
            print(f"规则: {log.get('rule_name', 'N/A')}")
            print(f"状态: {log['status']}")
            print("-" * 60)


def main():
    parser = argparse.ArgumentParser(description="规则演进引擎")
    parser.add_argument('--analyze-all', action='store_true', help='分析所有政策并生成规则')
    parser.add_argument('--policy', type=str, help='分析指定政策文件')
    parser.add_argument('--show-log', action='store_true', help='显示演进日志')
    
    args = parser.parse_args()
    
    evolver = RuleEvolver()
    
    if args.show_log:
        evolver.show_log()
    elif args.analyze_all:
        evolver.evolve_all()
    elif args.policy:
        policy_path = evolver.kb_dir / args.policy
        if not policy_path.exists():
            print(f"错误: 文件不存在: {policy_path}")
            sys.exit(1)
        rule_json = evolver.analyze_policy(policy_path)
        if rule_json and rule_json.get('action') == 'create':
            fixed_rule, success = evolver.test_and_fix_rule(rule_json['rule'])
            if success:
                print(f"\n✓ 规则生成成功")
                print(json.dumps(fixed_rule, ensure_ascii=False, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
