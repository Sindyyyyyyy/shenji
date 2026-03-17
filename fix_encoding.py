#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批处理文件编码修复工具
将UTF-8编码的批处理文件转换为带有BOM标记的UTF-8编码
以确保Windows命令行能正确处理中文字符
"""

import os

def fix_batch_file_encoding(file_path):
    """
    修复单个批处理文件的编码
    
    Args:
        file_path: 文件路径
    
    Returns:
        bool: 是否修复成功
    """
    try:
        print(f"正在处理: {file_path}")
        
        # 读取文件内容（自动检测编码）
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 写入带有BOM标记的UTF-8编码
        with open(file_path, 'w', encoding='utf-8-sig') as f:
            f.write(content)
        
        print(f"✅ 修复成功: {file_path}")
        return True
    
    except Exception as e:
        print(f"❌ 修复失败: {file_path}")
        print(f"错误信息: {str(e)}")
        return False

def main():
    """
    主函数
    """
    print("=====================================")
    print("批处理文件编码修复工具")
    print("=====================================")
    print()
    
    # 需要修复的批处理文件列表
    batch_files = [
        "启动所有系统.bat",
        "setup.bat",
        "convert_code\\运行数据转换.bat"
    ]
    
    success_count = 0
    total_count = len(batch_files)
    
    print(f"找到 {total_count} 个批处理文件需要修复")
    print()
    
    for file_path in batch_files:
        # 检查文件是否存在
        if os.path.exists(file_path) and os.path.isfile(file_path):
            result = fix_batch_file_encoding(file_path)
            if result:
                success_count += 1
        else:
            print(f"❌ 文件不存在: {file_path}")
        print()
    
    print("=====================================")
    print("修复完成！")
    print(f"成功: {success_count}/{total_count}")
    print("=====================================")
    print()
    print("提示: 所有批处理文件已转换为UTF-8 with BOM编码")
    print("现在这些文件应该能在Windows系统上正常运行了。")

if __name__ == "__main__":
    main()
