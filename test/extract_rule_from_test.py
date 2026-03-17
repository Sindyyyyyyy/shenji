#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重新运行规则生成的第一步，提取LLM生成的代码
"""

import os
import sys
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rule_evolver_engine.web_app import llm_client
from llm_client import LLMClient

# 读取政策文件
policy_path = Path("rule_evolver_engine/test_framework/test_cases/real_world_test_policy.md")
with open(policy_path, 'r', encoding='utf-8') as f:
    policy_content = f.read()

# 读取开发指南
guide_path = Path("rule_evolver_engine/RULE_DEVELOPMENT_GUIDE.md")
with open(guide_path, 'r', encoding='utf-8') as f:
    dev_guide = f.read()

# 读取CSV schema
csv_schema_path = Path("rule_evolver_engine/knowledge_base/CSV_SCHEMA.md")
with open(csv_schema_path, 'r', encoding='utf-8') as f:
    csv_schema = f.read()

# 构造prompt（与test_real_world_rule.py中相同）
prompt = f"""
你是Python代码专家，负责根据政策生成审计规则代码。

## 政策内容

{policy_content}

## 数据结构说明

{csv_schema}

## 可用变量（完整列表）

{dev_guide[dev_guide.find("### 4.1 核心数据源"):dev_guide.find("## 5. 示例")]}

## 算术运算规范（必须遵守！）

✅ 正确：使用标准Python语法
- 加法：value1 + value2 或 sum([v1, v2])
- 乘法：quantity * price
- 除法：a / b if b != 0 else 0

❌ 错误：不要使用不存在的函数
- calculate_sum()  # 不存在
- calculate_product()  # 不存在

## 任务

生成"基本电费单价合理性"审计规则的完整Python代码。

要求：
1. 只对两部制用户进行检查
2. 计算基本电费单价 = 基本电费 / 合同容量
3. 判断单价是否在20-35元/kVA范围内
4. 使用 profile.get() 安全访问字典
5. 使用 float() 确保数值类型转换
6. 输出到 findings 列表

## 输出格式

直接返回JSON（不要用```包裹）：

{{
  "name": "基本电费单价合理性校验",
  "description": "检查两部制用户的基本电费单价是否在20-35元/kVA合理范围内",
  "priority": 15,
  "code": "完整Python代码"
}}
"""

print("🤖 调用LLM生成规则...")
messages = [
    {"role": "system", "content": "你是Python审计规则开发专家。"},
    {"role": "user", "content": prompt}
]

response = llm_client.generate_completion(messages)

print("\n" + "="*80)
print("LLM原始响应:")
print("="*80)
print(response)
print("="*80)

# 解析JSON
try:
    import re
    json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
    if json_match:
        response = json_match.group(1)
    
    rule = json.loads(response)
    
    print("\n" + "="*80)
    print("解析后的规则:")
    print("="*80)
    print(f"名称: {rule['name']}")
    print(f"优先级: {rule['priority']}")
    print("\n代码:")
    print("-"*80)
    print(rule['code'])
    print("-"*80)
    
    # 检查代码
    code = rule['code']
    print(f"\n代码长度: {len(code)} 字符")
    
    # 检查字段名
    if 'findings.append' in code:
        keys = re.findall(r"['\"]([^'\"]+)['\"]:\s*['\"]", code)
        print(f"\n发现的字典键: {keys}")
        
        chinese_keys = [k for k in keys if any('\u4e00' <= c <= '\u9fff' for c in k)]
        if chinese_keys:
            print(f"❌ 发现中文字段名: {chinese_keys}")
        else:
            print(f"✅ 未发现中文字段名")
    
    # 尝试编译
    print("\n尝试编译代码:")
    try:
        compile(code, '<string>', 'exec')
        print("✅ 代码编译成功")
    except SyntaxError as e:
        print(f"❌ 语法错误: {e}")
        print(f"   位置: 行 {e.lineno}, 列 {e.offset}")
        if e.lineno:
            lines = code.split('\n')
            if 0 < e.lineno <= len(lines):
                print(f"   问题行: {lines[e.lineno-1]}")
    
except Exception as e:
    print(f"\n❌ JSON解析失败: {e}")
