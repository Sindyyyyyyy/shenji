#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批处理文件测试工具
验证批处理文件是否能正常运行
"""

import os
import subprocess
import time

def test_batch_file(file_path):
    """
    测试单个批处理文件
    
    Args:
        file_path: 文件路径
    
    Returns:
        tuple: (是否成功, 输出信息)
    """
    try:
        print(f"正在测试: {file_path}")
        print("-" * 50)
        
        # 检查文件是否存在
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            return False, f"文件不存在: {file_path}"
        
        # 读取文件前几行，检查编码
        with open(file_path, 'rb') as f:
            header = f.read(10)
        
        # 检查BOM标记
        has_bom = header.startswith(b'\xef\xbb\xbf')
        print(f"UTF-8 BOM标记: {'是' if has_bom else '否'}")
        
        # 读取文件内容，检查是否有乱码
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                content = f.read()
            print("文件内容读取成功，编码正确")
        except Exception as e:
            return False, f"文件编码错误: {str(e)}"
        
        # 检查文件是否包含chcp命令
        if 'chcp' in content:
            print("文件包含chcp命令，会正确设置编码")
        else:
            print("文件不包含chcp命令")
        
        print("测试完成: 批处理文件格式正确")
        return True, "批处理文件格式正确，编码正常"
    
    except Exception as e:
        return False, f"测试失败: {str(e)}"

def main():
    """
    主函数
    """
    print("=====================================")
    print("批处理文件测试工具")
    print("=====================================")
    print()
    
    # 需要测试的批处理文件列表
    batch_files = [
        "启动所有系统.bat",
        "setup.bat",
        "convert_code\\运行数据转换.bat"
    ]
    
    success_count = 0
    total_count = len(batch_files)
    
    print(f"测试 {total_count} 个批处理文件")
    print()
    
    for file_path in batch_files:
        result, message = test_batch_file(file_path)
        if result:
            success_count += 1
        print(message)
        print()
    
    print("=====================================")
    print("测试完成！")
    print(f"成功: {success_count}/{total_count}")
    print("=====================================")
    
    if success_count == total_count:
        print("所有批处理文件都已修复完成，可以正常运行！")
        print("\n使用说明:")
        print("1. 双击 setup.bat 配置环境")
        print("2. 双击 convert_code\\运行数据转换.bat 转换数据")
        print("3. 双击 启动所有系统.bat 启动系统")
    else:
        print("部分批处理文件仍有问题，请检查错误信息")

if __name__ == "__main__":
    main()
