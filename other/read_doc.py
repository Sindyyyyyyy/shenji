#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取DOC文件并提取用电量信息
"""

import os
import win32com.client as win32

def read_doc_file(doc_path):
    """读取DOC文件内容"""
    if not os.path.exists(doc_path):
        print(f'文件不存在: {doc_path}')
        return None

    try:
        print('正在尝试读取DOC文件...')

        # 创建Word应用实例
        word = win32.Dispatch('Word.Application')
        word.Visible = False

        # 打开文档
        doc = word.Documents.Open(os.path.abspath(doc_path))

        # 读取文档内容
        content = doc.Content.Text

        print('DOC文件读取成功！')
        print('文档内容长度:', len(content))

        return content

    except Exception as e:
        print(f'读取DOC文件失败: {e}')
        import traceback
        traceback.print_exc()
        return None
    finally:
        try:
            doc.Close()
            word.Quit()
        except:
            pass

def extract_electricity_data(content):
    """从DOC内容中提取用电量数据"""
    if not content:
        return {}

    print('\n正在分析文档内容...')

    # 清理文档内容，移除控制字符
    import re
    cleaned_content = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', content)
    cleaned_content = re.sub(r'\r+', '\n', cleaned_content)

    print(f'清理后的内容长度: {len(cleaned_content)}')

    # 查找可能的用电量相关信息
    data = {}

    # 查找峰平谷电量 - 改进的模式
    patterns = {
        '峰电量': ['峰', 'peak'],
        '平电量': ['平', 'flat', 'level'],
        '谷电量': ['谷', 'valley', 'off-peak', '谷电'],
        '尖电量': ['尖', 'sharp', 'spike']
    }

    lines = cleaned_content.split('\n')
    print(f'文档共有 {len(lines)} 行')

    # 分析每一行，寻找用电量模式
    for i, line in enumerate(lines):
        line = line.strip()
        if not line or len(line) < 3:  # 跳过空行和太短的行
            continue

        # 查找数字模式（电量通常是数字，可能包含小数点）
        numbers = re.findall(r'\d+\.?\d*', line)

        # 检查是否包含时段关键词
        found_period = None
        for period_name, keywords in patterns.items():
            for keyword in keywords:
                if keyword in line:
                    found_period = period_name
                    break
            if found_period:
                break

        if found_period and numbers:
            print(f'第{i+1}行找到 {found_period} 相关信息: {line[:100]}...')
            # 尝试提取数字作为电量
            # 通常电量是比较大的数字（度），我们选择合适的数值
            valid_numbers = []
            for num in numbers:
                try:
                    value = float(num)
                    if value > 0 and value < 1000000:  # 合理的电量范围
                        valid_numbers.append(value)
                except:
                    pass

            if valid_numbers:
                # 选择最合适的数值（通常是最大的，或者位置最合适的）
                selected_value = max(valid_numbers) if len(valid_numbers) > 1 else valid_numbers[0]
                data[found_period] = selected_value
                print(f'  提取电量: {selected_value}')

    # 如果没有找到具体数据，尝试查找更宽泛的模式
    if not data:
        print('未找到明确的时段电量，尝试查找所有数字...')
        all_numbers = re.findall(r'\b\d+\.?\d*\b', cleaned_content)
        valid_electricity = [float(n) for n in all_numbers if float(n) > 10 and float(n) < 1000000]
        if valid_electricity:
            print(f'找到可能的电量数值: {valid_electricity}')

    return data

def main():
    """主函数"""
    # 测试读取DOC文件
    doc_path = '20260122原始数据/农业生产/10月客户1-3电费数据/客户1复核单.doc'

    content = read_doc_file(doc_path)
    if content:
        print('\n文档内容预览（前500字符）：')
        print(repr(content[:500]))

        # 提取用电量数据
        electricity_data = extract_electricity_data(content)
        print('\n提取的用电量数据:')
        for key, value in electricity_data.items():
            print(f'  {key}: {value}')

if __name__ == "__main__":
    main()
