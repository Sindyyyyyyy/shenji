#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Markdown to PDF 转换工具
将总使用文档.md 转换为 PDF 格式
"""

import os
import markdown
from weasyprint import HTML, CSS
from weasyprint.fonts import FontConfiguration

def convert_md_to_pdf(md_file, pdf_file):
    """
    将 Markdown 文件转换为 PDF 文件
    
    Args:
        md_file: Markdown 文件路径
        pdf_file: 输出 PDF 文件路径
    """
    try:
        # 读取 Markdown 文件
        with open(md_file, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        # 转换 Markdown 为 HTML
        html_content = markdown.markdown(
            md_content,
            extensions=[
                'markdown.extensions.tables',
                'markdown.extensions.fenced_code',
                'markdown.extensions.codehilite',
                'markdown.extensions.footnotes',
                'markdown.extensions.toc'
            ],
            extension_configs={
                'markdown.extensions.codehilite': {
                    'css_class': 'highlight'
                }
            }
        )
        
        # 添加 CSS 样式
        css = CSS(string='''
            @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&display=swap');
            
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }
            
            body {
                font-family: 'Noto Sans SC', sans-serif;
                line-height: 1.6;
                color: #333;
                background-color: #fff;
                padding: 20px;
            }
            
            .container {
                max-width: 800px;
                margin: 0 auto;
                background-color: #fff;
                padding: 40px;
                box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
            }
            
            h1, h2, h3, h4, h5, h6 {
                color: #2c3e50;
                margin-top: 24px;
                margin-bottom: 16px;
                font-weight: 600;
            }
            
            h1 {
                font-size: 2.5em;
                border-bottom: 3px solid #3498db;
                padding-bottom: 0.3em;
                margin-bottom: 0.8em;
            }
            
            h2 {
                font-size: 2em;
                border-bottom: 2px solid #e0e0e0;
                padding-bottom: 0.2em;
            }
            
            h3 {
                font-size: 1.5em;
            }
            
            h4 {
                font-size: 1.25em;
            }
            
            p {
                margin-bottom: 16px;
                text-align: justify;
            }
            
            ul, ol {
                margin-bottom: 16px;
                margin-left: 24px;
            }
            
            li {
                margin-bottom: 8px;
            }
            
            table {
                border-collapse: collapse;
                width: 100%;
                margin-bottom: 16px;
                font-size: 0.9em;
            }
            
            th, td {
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }
            
            th {
                background-color: #f2f2f2;
                font-weight: 600;
            }
            
            tr:nth-child(even) {
                background-color: #f9f9f9;
            }
            
            code {
                font-family: 'Courier New', Courier, monospace;
                background-color: #f5f5f5;
                padding: 2px 4px;
                border-radius: 3px;
                font-size: 0.9em;
            }
            
            pre {
                background-color: #f5f5f5;
                padding: 16px;
                border-radius: 4px;
                overflow-x: auto;
                margin-bottom: 16px;
            }
            
            pre code {
                background-color: transparent;
                padding: 0;
            }
            
            blockquote {
                border-left: 4px solid #3498db;
                margin: 16px 0;
                padding: 10px 20px;
                background-color: #f9f9f9;
                color: #666;
            }
            
            a {
                color: #3498db;
                text-decoration: none;
            }
            
            a:hover {
                text-decoration: underline;
            }
            
            img {
                max-width: 100%;
                height: auto;
                margin: 16px 0;
            }
            
            .toc {
                background-color: #f8f9fa;
                border: 1px solid #e9ecef;
                border-radius: 4px;
                padding: 16px;
                margin-bottom: 24px;
            }
            
            .toc-title {
                font-weight: 600;
                margin-bottom: 12px;
            }
        ''')
        
        # 构建完整的 HTML
        full_html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{os.path.basename(md_file)}</title>
</head>
<body>
    <div class="container">
        {html_content}
    </div>
</body>
</html>'''
        
        # 生成 PDF
        font_config = FontConfiguration()
        HTML(string=full_html).write_pdf(
            pdf_file,
            stylesheets=[css],
            font_config=font_config
        )
        
        print(f"✅ 转换成功！")
        print(f"📄 输入文件: {md_file}")
        print(f"📊 输出文件: {pdf_file}")
        print(f"📏 文件大小: {os.path.getsize(pdf_file) / 1024:.2f} KB")
        
    except Exception as e:
        print(f"❌ 转换失败: {str(e)}")
        raise

def main():
    """
    主函数
    """
    print("🚀 Markdown to PDF 转换工具")
    print("=" * 50)
    
    # 定义文件路径
    md_file = "总使用文档.md"
    pdf_file = "总使用文档.pdf"
    
    # 检查输入文件是否存在
    if not os.path.exists(md_file):
        print(f"❌ 错误: 输入文件 '{md_file}' 不存在！")
        return
    
    # 检查并创建输出目录
    output_dir = os.path.dirname(pdf_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"📁 创建输出目录: {output_dir}")
    
    # 执行转换
    print(f"🔄 正在转换: {md_file} -> {pdf_file}")
    print("⏳ 转换中...")
    
    try:
        convert_md_to_pdf(md_file, pdf_file)
        print("\n🎉 转换完成！")
        print(f"📋 请查看: {os.path.abspath(pdf_file)}")
    except Exception as e:
        print(f"\n💥 转换过程中发生错误: {str(e)}")

if __name__ == "__main__":
    main()
