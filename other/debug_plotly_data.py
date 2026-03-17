#!/usr/bin/env python3
"""精确调试 Plotly 图表数据格式"""

import re
import json

# 读取生成的 HTML
with open('anomaly_comprehensive_report.html', 'r', encoding='utf-8') as f:
    html_content = f.read()

# 提取所有 Plotly 图表的数据
pattern = r'Plotly\.newPlot\([^,]+,\s*(\[.*?\]),\s*\{.*?\}\);'
matches = re.findall(pattern, html_content, re.DOTALL)

print(f"找到 {len(matches)} 个 Plotly 图表\n")

for i, match in enumerate(matches[:3], 1):  # 只检查前3个
    print(f"=== 图表 {i} ===")
    try:
        data = json.loads(match)
        print(f"Trace 数量: {len(data)}")
        for j, trace in enumerate(data):
            print(f"\nTrace {j+1}:")
            print(f"  type: {trace.get('type', 'N/A')}")
            print(f"  x type: {type(trace.get('x', []))}")
            print(f"  y type: {type(trace.get('y', []))}")
            if 'x' in trace:
                x_data = trace['x']
                print(f"  x length: {len(x_data) if isinstance(x_data, list) else 'N/A'}")
                print(f"  x sample: {x_data[:3] if isinstance(x_data, list) and len(x_data) > 0 else 'Empty'}")
            if 'y' in trace:
                y_data = trace['y']
                print(f"  y length: {len(y_data) if isinstance(y_data, list) else 'N/A'}")
                print(f"  y sample: {y_data[:3] if isinstance(y_data, list) and len(y_data) > 0 else 'Empty'}")
    except Exception as e:
        print(f"  解析失败: {e}")
    print()

# 检查是否有空数据
print("\n=== 空数据检测 ===")
for i, match in enumerate(matches):
    try:
        data = json.loads(match)
        for j, trace in enumerate(data):
            x = trace.get('x', [])
            y = trace.get('y', [])
            if not x or not y:
                print(f"⚠️ 图表 {i+1} Trace {j+1} 存在空数据：x={len(x) if isinstance(x, list) else 'not list'}, y={len(y) if isinstance(y, list) else 'not list'}")
    except:
        pass
