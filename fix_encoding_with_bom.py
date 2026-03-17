#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批处理文件编码修复工具（带BOM标记）
确保批处理文件使用带有BOM标记的UTF-8编码
这样Windows命令行才能正确处理中文字符
"""

import os

def check_file_encoding(file_path):
    """
    检查文件的编码格式
    
    Args:
        file_path: 文件路径
    
    Returns:
        tuple: (has_bom, encoding_info)
    """
    try:
        with open(file_path, 'rb') as f:
            header = f.read(3)
        
        has_bom = header.startswith(b'\xef\xbb\xbf')
        encoding_info = "UTF-8 with BOM" if has_bom else "UTF-8 without BOM"
        
        return has_bom, encoding_info
    
    except Exception as e:
        return False, f"Error: {str(e)}"

def fix_file_encoding(file_path):
    """
    修复文件编码，确保使用带有BOM标记的UTF-8编码
    
    Args:
        file_path: 文件路径
    
    Returns:
        bool: 是否修复成功
    """
    try:
        print(f"正在处理: {file_path}")
        
        # 检查当前编码
        has_bom, current_encoding = check_file_encoding(file_path)
        print(f"当前编码: {current_encoding}")
        
        if has_bom:
            print("✅ 文件已经是UTF-8 with BOM编码，无需修复")
            return True
        
        # 读取文件内容
        try:
            # 尝试用UTF-8编码读取
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print("文件内容读取成功")
        except UnicodeDecodeError:
            # 尝试用其他编码读取
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                print("文件内容读取成功（使用GBK编码）")
            except Exception as e:
                print(f"❌ 文件读取失败: {str(e)}")
                return False
        
        # 写入带有BOM标记的UTF-8编码
        with open(file_path, 'w', encoding='utf-8-sig') as f:
            f.write(content)
        
        # 验证修复结果
        new_has_bom, new_encoding = check_file_encoding(file_path)
        if new_has_bom:
            print("✅ 修复成功: 文件现在是UTF-8 with BOM编码")
            return True
        else:
            print("❌ 修复失败: 文件仍然不是UTF-8 with BOM编码")
            return False
    
    except Exception as e:
        print(f"❌ 修复失败: {str(e)}")
        return False

def main():
    """
    主函数
    """
    print("=====================================")
    print("批处理文件编码修复工具（带BOM标记）")
    print("=====================================")
    print()
    
    # 需要修复的批处理文件列表
    batch_files = [
        "setup.bat",
        "convert_code\\数据转换.bat"
    ]
    
    success_count = 0
    total_count = len(batch_files)
    
    print(f"修复 {total_count} 个批处理文件")
    print()
    
    for file_path in batch_files:
        # 检查文件是否存在
        if os.path.exists(file_path) and os.path.isfile(file_path):
            result = fix_file_encoding(file_path)
            if result:
                success_count += 1
        else:
            print(f"❌ 文件不存在: {file_path}")
        print()
    
    print("=====================================")
    print("修复完成！")
    print(f"成功: {success_count}/{total_count}")
    print("=====================================")
    
    if success_count == total_count:
        print("所有批处理文件都已修复完成，现在使用UTF-8 with BOM编码")
        print("Windows命令行应该能够正确处理中文字符，不会出现乱码")
        print("\n使用说明:")
        print("1. 双击 setup.bat 配置环境")
        print("2. 双击 convert_code\\数据转换.bat 转换数据")
        print("3. 双击 启动所有系统.bat 启动系统")
    else:
        print("部分批处理文件仍有问题，请检查错误信息")

if __name__ == "__main__":
    main()
