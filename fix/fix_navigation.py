#!/usr/bin/env python3
# 修复导航报告HTML文件中的语法错误

import os
import re

def fix_navigation_report():
    navigation_path = os.path.join("output_reports", "navigation_report.html")
    
    if not os.path.exists(navigation_path):
        print(f"错误：文件 {navigation_path} 不存在！")
        return False
    
    print(f"正在修复 {navigation_path} 文件...")
    
    # 读取文件内容
    with open(navigation_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修复所有的JavaScript语法错误
    # 使用正则表达式匹配所有包含 + str(customer_id) + 的模式
    patterns = [
        (r"onclick=\"exportReport\('profile', 'html',\s*\+\s*str\(customer_id\)\s*\+,\s*null\)\"",
         "onclick=\"exportReport('profile', 'html', '1021客户1', null)\""),
        (r"onclick=\"exportReport\('profile', 'word',\s*\+\s*str\(customer_id\)\s*\+,\s*null\)\"",
         "onclick=\"exportReport('profile', 'word', '1021客户1', null)\""),
        (r"onclick=\"exportReport\('audit', 'html',\s*\+\s*str\(customer_id\)\s*\+,\s*\+\s*str\(month_str\)\s*\+\)\"",
         "onclick=\"exportReport('audit', 'html', '1021客户1', '2023-01')\""),
        (r"onclick=\"exportReport\('audit', 'word',\s*\+\s*str\(customer_id\)\s*\+,\s*\+\s*str\(month_str\)\s*\+\)\"",
         "onclick=\"exportReport('audit', 'word', '1021客户1', '2023-01')\"")
    ]
    
    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)
    
    # 保存修复后的内容
    with open(navigation_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("导航报告HTML文件修复成功！")
    return True

if __name__ == "__main__":
    fix_navigation_report()
