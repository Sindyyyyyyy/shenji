#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查刚生成的规则代码
"""

import json
from pathlib import Path

# 读取备份文件（包含新规则）
backup_file = Path("knowledge_base/dynamic_rules_backup_realworld_20260123_003811.json")

with open(backup_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

rules = data['dynamic_rules']

print(f"总共 {len(rules)} 条规则")
print("\n" + "="*80)

# 找到新生成的规则（最后一条）
if len(rules) > 10:
    new_rule = rules[-1]
    print(f"新生成的规则:")
    print(f"ID: {new_rule['id']}")
    print(f"名称: {new_rule['name']}")
    print(f"优先级: {new_rule['priority']}")
    print("\n" + "-"*80)
    print("代码:")
    print("-"*80)
    print(new_rule['code'])
    print("-"*80)
    
    # 检查代码中的特殊字符
    code = new_rule['code']
    print("\n代码长度:", len(code))
    print("是否包含中文字段名:")
    
    # 检查findings.append中的字段
    if 'findings.append' in code:
        import re
        # 查找所有的字典键
        keys = re.findall(r"['\"]([^'\"]+)['\"]:\s*['\"]", code)
        print(f"  发现的字典键: {keys}")
        
        # 检查是否有中文键
        chinese_keys = [k for k in keys if any('\u4e00' <= c <= '\u9fff' for c in k)]
        if chinese_keys:
            print(f"  ❌ 发现中文字段名: {chinese_keys}")
        else:
            print(f"  ✅ 未发现中文字段名")
    
    # 检查代码中是否有反斜杠转义问题
    if '\\' in code:
        print("\n代码中包含反斜杠，检查转义:")
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if '\\' in line:
                print(f"  行 {i}: {line[:100]}")
    
    # 尝试编译代码
    print("\n尝试编译代码:")
    try:
        compile(code, '<string>', 'exec')
        print("  ✅ 代码编译成功")
    except SyntaxError as e:
        print(f"  ❌ 语法错误: {e}")
        print(f"     位置: 行 {e.lineno}, 列 {e.offset}")
        if e.lineno:
            lines = code.split('\n')
            if 0 < e.lineno <= len(lines):
                print(f"     问题行: {lines[e.lineno-1]}")
else:
    print("未找到新规则（规则总数 <= 10）")
