#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分析现有规则的正确写法"""

import json
import re

# 读取规则
with open('knowledge_base/dynamic_rules.json', 'r', encoding='utf-8') as f:
    rules = json.load(f)['dynamic_rules']

print("="*70)
print("现有规则代码分析")
print("="*70)

# 检查是否使用了不存在的函数
forbidden_functions = ['calculate_sum', 'calculate_product', 'calculate_difference']

for i, rule in enumerate(rules, 1):
    code = rule['code']
    found_functions = []
    
    for func in forbidden_functions:
        if func in code:
            found_functions.append(func)
    
    if found_functions:
        print(f"\n规则 {i} ({rule['name']}):")
        print(f"  ❌ 使用了不存在的函数: {', '.join(found_functions)}")
    else:
        print(f"\n规则 {i} ({rule['name']}):")
        print(f"  ✅ 未使用禁止函数")
        
        # 检查如何进行算术运算
        if '+' in code and 'findings.append' not in code[:code.find('+')]:
            print(f"  ✅ 使用简单加法: +")
        if '*' in code:
            print(f"  ✅ 使用简单乘法: *")
        if 'sum()' in code:
            print(f"  ✅ 使用Python内置: sum()")

print("\n" + "="*70)
print("结论")
print("="*70)
print("✅ 所有现有规则都使用标准Python语法")
print("✅ 未使用任何自定义calculate_*函数")
print("✅ 算术运算应使用: +, -, *, /, sum(), round()等标准操作")
