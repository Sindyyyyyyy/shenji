#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件编码检查工具
验证批处理文件的编码格式
"""

import os

def check_file_encoding(file_path):
    """
    检查文件的编码格式
    
    Args:
        file_path: 文件路径
    
    Returns:
        dict: 包含编码信息的字典
    """
    try:
        print(f"正在检查: {file_path}")
        print("-" * 50)
        
        # 检查文件是否存在
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            return {"exists": False, "error": "文件不存在"}
        
        # 检查BOM标记
        with open(file_path, 'rb') as f:
            header = f.read(3)
        
        has_bom = header.startswith(b'\xef\xbb\xbf')
        encoding_info = "UTF-8 with BOM" if has_bom else "UTF-8 without BOM"
        print(f"前3字节: {' '.join(f'{b:02X}' for b in header)}")
        print(f"编码格式: {encoding_info}")
        
        # 检查文件内容，查找可能的问题
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                content = f.read()
            print("文件内容读取成功，编码正确")
            
            # 检查是否有不可见字符
            lines = content.split('\n')
            for i, line in enumerate(lines[:30], 1):  # 检查前30行
                if any(ord(c) < 32 and c not in '\r\n\t' for c in line):
                    print(f"警告: 第{i}行包含不可见字符")
                    print(f"内容: {repr(line)}")
        except Exception as e:
            return {"exists": True, "error": f"文件读取失败: {str(e)}"}
        
        print("检查完成: 文件编码正常")
        return {
            "exists": True,
            "has_bom": has_bom,
            "encoding": encoding_info,
            "error": None
        }
    
    except Exception as e:
        return {"exists": True, "error": f"检查失败: {str(e)}"}

def main():
    """
    主函数
    """
    print("=====================================")
    print("文件编码检查工具")
    print("=====================================")
    print()
    
    # 检查数据转换.bat文件
    file_path = "convert_code\数据转换.bat"
    result = check_file_encoding(file_path)
    
    print()
    print("=====================================")
    if result["exists"] and not result["error"]:
        print("检查结果: 正常")
        print("文件编码格式正确，没有发现问题")
    else:
        print("检查结果: 异常")
        print(f"错误信息: {result.get('error', '未知错误')}")
    print("=====================================")

if __name__ == "__main__":
    main()
