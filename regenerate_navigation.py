#!/usr/bin/env python3
# 重新生成导航报告

from main_auditor import MainAuditor

if __name__ == "__main__":
    print("正在重新生成导航报告...")
    auditor = MainAuditor()
    # 传递空字典，因为我们只需要生成导航报告，不需要实际的审计结果
    if auditor.generate_navigation_report({}):
        print("导航报告重新生成成功！")
    else:
        print("导航报告重新生成失败！")
