import re

# 读取当前文件
with open('output_reports/navigation_report.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 修复所有转义的引号
content = content.replace('\\"', '"')

# 修复系统级总结的导出按钮（不需要客户ID和月份）
system_summary_pattern = r"onclick=\"exportReport\('all_users', '([^']+)', '1021客户1'\)\""
system_summary_replacement = r"onclick=\"exportReport('all_users', '\1')\""
content = re.sub(system_summary_pattern, system_summary_replacement, content)

# 修复所有客户画像报告的导出按钮
# 找到所有客户画像报告链接和对应的导出按钮
profile_pattern = r"(<a href=\"/reports/profile/([^\"]+)\"[^>]+>.*?)(<button class=\"export-btn[^>]+onclick=\"exportReport\('single_user', '([^']+)', '1021客户1'\)\")"
def replace_profile_button(match):
    link_part = match.group(1)
    customer_id = match.group(2)
    button_part = match.group(3)
    # 替换按钮中的客户ID
    fixed_button = button_part.replace("'1021客户1'", f"'{customer_id}'")
    return link_part + fixed_button

content = re.sub(profile_pattern, replace_profile_button, content, flags=re.DOTALL)

# 修复所有月度审计报告的导出按钮
# 找到所有月度审计报告链接和对应的导出按钮
monthly_pattern = r"(<a href=\"/reports/audit/([^/]+)/([^\"]+)\"[^>]+>.*?)(<button class=\"export-btn[^>]+onclick=\"exportReport\('single_month', '([^']+)', '1021客户1', '202401'\)\")"
def replace_monthly_button(match):
    link_part = match.group(1)
    customer_id = match.group(2)
    month = match.group(3)
    button_part = match.group(4)
    # 替换按钮中的客户ID和月份
    fixed_button = button_part.replace("'1021客户1'", f"'{customer_id}'").replace("'202401'", f"'{month}'")
    return link_part + fixed_button

content = re.sub(monthly_pattern, replace_monthly_button, content, flags=re.DOTALL)

# 写入修复后的文件
with open('output_reports/navigation_report.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("导出按钮参数修复完成！")
