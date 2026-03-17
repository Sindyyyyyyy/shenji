#!/usr/bin/env python3
# 删除导航报告HTML文件中的导出按钮，以避免JavaScript语法错误

import os
import re

if __name__ == "__main__":
    navigation_path = os.path.join("output_reports", "navigation_report.html")
    
    if not os.path.exists(navigation_path):
        print(f"错误：文件 {navigation_path} 不存在！")
        exit(1)
    
    print(f"正在删除 {navigation_path} 文件中的导出按钮...")
    
    # 读取文件内容
    with open(navigation_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 删除所有的导出按钮
    # 使用正则表达式匹配导出按钮的div
    # 匹配 <div class="flex space-x-2">...</div>
    pattern = r'<div class="flex space-x-2">.*?</div>'
    content = re.sub(pattern, '', content, flags=re.DOTALL)
    
    # 保存修复后的内容
    with open(navigation_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("导航报告HTML文件修复成功！所有导出按钮已删除，避免了JavaScript语法错误。")
