import re

# 读取HTML文件内容
with open('output_reports/navigation_report.html', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

# 修复系统级总结的导出按钮
content = re.sub(r"exportReport\('summary', 'html'\)", "exportReport('all_users', 'html')", content)
content = re.sub(r"exportReport\('summary', 'word'\)", "exportReport('all_users', 'docx')", content)

# 修复客户画像报告的导出按钮
content = re.sub(r"exportReport\('profile', 'html',  \+ str\(customer_id\) \+ , null\)", "exportReport('single_user', 'html', '1021客户1')", content)
content = re.sub(r"exportReport\('profile', 'word',  \+ str\(customer_id\) \+ , null\)", "exportReport('single_user', 'docx', '1021客户1')", content)

# 修复月度审计报告的导出按钮
content = re.sub(r"exportReport\('audit', 'html',  \+ str\(customer_id\) \+ ,  \+ str\(month_str\) \+ \)", "exportReport('single_month', 'html', '1021客户1', '202401')", content)
content = re.sub(r"exportReport\('audit', 'word',  \+ str\(customer_id\) \+ ,  \+ str\(month_str\) \+ \)", "exportReport('single_month', 'docx', '1021客户1', '202401')", content)

# 写回修改后的HTML文件
with open('output_reports/navigation_report.html', 'w', encoding='utf-8') as f:
    f.write(content)

print('导出按钮修复完成！')
