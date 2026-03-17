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
        lines = f.readlines()
    
    # 修复所有的JavaScript语法错误
    # 遍历每一行，修复有问题的行
    fixed_lines = []
    for line in lines:
        # 检查是否包含无效的JavaScript代码
        if " + str(customer_id) + " in line or " + str(month_str) + " in line:
            # 修复客户画像报告的导出按钮
            if "'profile', 'html'" in line:
                # 替换为正确的JavaScript代码
                line = line.replace("onclick=\"exportReport('profile', 'html',  + str(customer_id) + , null)\"
",
                                   "onclick=\"exportReport('profile', 'html', 'customer_id', null)\"
")
            elif "'profile', 'word'" in line:
                line = line.replace("onclick=\"exportReport('profile', 'word',  + str(customer_id) + , null)\"
",
                                   "onclick=\"exportReport('profile', 'word', 'customer_id', null)\"
")
            # 修复月度审计报告的导出按钮
            elif "'audit', 'html'" in line:
                line = line.replace("onclick=\"exportReport('audit', 'html',  + str(customer_id) + ,  + str(month_str) + )\"
",
                                   "onclick=\"exportReport('audit', 'html', 'customer_id', 'month_str')\"
")
            elif "'audit', 'word'" in line:
                line = line.replace("onclick=\"exportReport('audit', 'word',  + str(customer_id) + ,  + str(month_str) + )\"
",
                                   "onclick=\"exportReport('audit', 'word', 'customer_id', 'month_str')\"
")
        # 添加修复后的行
        fixed_lines.append(line)
    
    # 保存修复后的内容
    with open(navigation_path, 'w', encoding='utf-8') as f:
        f.writelines(fixed_lines)
    
    print("导航报告HTML文件修复成功！")
