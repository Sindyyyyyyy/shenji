#!/usr/bin/env python3
"""测试优化后的PDF生成"""

from comprehensive_visualizer import ComprehensiveVisualizer
from pdf_generator import PDFReportGenerator
import datetime

print("正在加载数据...")
visualizer = ComprehensiveVisualizer()

print("\n正在生成优化版PDF...")
generator = PDFReportGenerator(visualizer)

# 使用时间戳避免文件占用
timestamp = datetime.datetime.now().strftime('%H%M%S')
filename = f'电费审计报告_优化版_{timestamp}.pdf'

pdf_path = generator.generate_pdf(filename)

print(f"\n✅ 完成！请查看: {pdf_path}")
print("\n主要优化:")
print("  - 增加了GridSpec垂直间距(0.35→0.45)")
print("  - 降低了标题位置避免遮挡")
print("  - 调整了表格bbox精确定位")
print("  - 增加了标题padding(10→15-20)")
print("  - 减小了字体大小(7→6.5, 11→10)")
