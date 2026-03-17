import re

# 读取文件内容
with open('output_reports/navigation_report.html', 'r', encoding='gbk', errors='ignore') as f:
    content = f.read()

# 修复customer_id错误
content = re.sub(r'str\(customer_id\)', "'1021客户1'", content)

# 修复month_str错误
content = re.sub(r'str\(month_str\)', "'202401'", content)

# 写回文件
with open('output_reports/navigation_report.html', 'w', encoding='gbk') as f:
    f.write(content)

print('错误修复完成！')