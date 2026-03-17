#!/usr/bin/env python3
# 修复导航报告HTML文件中的JavaScript语法错误

import os

if __name__ == "__main__":
    navigation_path = os.path.join("output_reports", "navigation_report.html")
    
    if not os.path.exists(navigation_path):
        print(f"错误：文件 {navigation_path} 不存在！")
        exit(1)
    
    print(f"正在修复 {navigation_path} 文件...")
    
    # 读取文件内容
    with open(navigation_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修复所有的JavaScript语法错误
    # 使用简单的字符串替换
    content = content.replace(" + str(customer_id) + ", "'customer_id'")
    content = content.replace(" + str(month_str) + ", "'month_str'")
    
    # 保存修复后的内容
    with open(navigation_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("导航报告HTML文件修复成功！")
