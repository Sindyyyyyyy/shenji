#!/usr/bin/env python3
# 测试导出功能

import os
from export_reports import ReportExporter

# 测试导出HTML
print("测试导出HTML...")
exporter = ReportExporter("config.ini")
try:
    # 测试导出单个客户的HTML报告
    export_path = exporter.run_export('single_user', 'html', '1021客户1')
    print(f"导出路径: {export_path}")
    if export_path and os.path.exists(export_path):
        print("导出成功！")
        print(f"文件大小: {os.path.getsize(export_path)} 字节")
    else:
        print("导出失败，未生成文件")
except Exception as e:
    print(f"导出错误: {e}")

print("\n测试导出Word...")
try:
    # 测试导出单个客户的Word报告
    export_path = exporter.run_export('single_user', 'docx', '1021客户1')
    print(f"导出路径: {export_path}")
    if export_path and os.path.exists(export_path):
        print("导出成功！")
        print(f"文件大小: {os.path.getsize(export_path)} 字节")
    else:
        print("导出失败，未生成文件")
except Exception as e:
    print(f"导出错误: {e}")
