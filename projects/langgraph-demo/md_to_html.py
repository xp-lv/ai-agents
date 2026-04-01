#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Markdown 转 HTML 工具
支持 MathJax 渲染数学公式，适用于技术文档转换

使用方法：
    python md_to_html.py input.md [output.html]
    
如果没有指定输出文件，默认生成 input.html
"""

import sys
import os
from pathlib import Path

def convert_md_to_html(input_path, output_path=None):
    """
    将 Markdown 文件转换为带 MathJax 支持的 HTML 文件
    
    Args:
        input_path (str): 输入的 Markdown 文件路径
        output_path (str, optional): 输出的 HTML 文件路径
    """
    # 检查输入文件是否存在
    if not os.path.exists(input_path):
        print(f"错误：找不到文件 '{input_path}'")
        return False
    
    # 确定输出路径
    if output_path is None:
        input_path_obj = Path(input_path)
        output_path = input_path_obj.with_suffix('.html')
    else:
        output_path = Path(output_path)
    
    try:
        # 读取 Markdown 内容
        with open(input_path, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        
        # 转换为 HTML
        try:
            import markdown
        except ImportError:
            print("错误：未安装 markdown 库")
            print("请运行: pip install markdown")
            return False
            
        # 使用 markdown 库转换
        html_body = markdown.markdown(
            markdown_content,
            extensions=[
                'fenced_code',    # 代码块支持
                'tables',         # 表格支持
                'nl2br',          # 换行支持
                'toc',            # 目录支持
                'attr_list',      # 属性列表
                'def_list',       # 定义列表
                'smarty'          # 智能引号
            ]
        )
        
        # 生成完整的 HTML 页面
        html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{Path(input_path).stem} - 技术文档</title>
    <style>
        /* 基础样式 */
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji";
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #ffffff;
        }}
        
        /* 标题样式 */
        h1, h2, h3, h4, h5, h6 {{
            color: #2c3e50;
            margin-top: 1.5em;
            margin-bottom: 0.5em;
            font-weight: 600;
        }}
        
        h1 {{
            font-size: 2em;
            border-bottom: 2px solid #3498db;
            padding-bottom: 0.3em;
        }}
        
        h2 {{
            font-size: 1.5em;
            border-bottom: 1px solid #eee;
            padding-bottom: 0.3em;
        }}
        
        h3 {{
            font-size: 1.3em;
        }}
        
        /* 段落和文本 */
        p {{
            margin: 1em 0;
        }}
        
        /* 代码样式 */
        pre {{
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            padding: 16px;
            overflow-x: auto;
            margin: 1em 0;
            font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
            font-size: 0.9em;
            line-height: 1.4;
        }}
        
        code {{
            background-color: #f1f3f4;
            padding: 0.2em 0.4em;
            border-radius: 3px;
            font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
            font-size: 0.85em;
        }}
        
        pre code {{
            background-color: transparent;
            padding: 0;
        }}
        
        /* 表格样式 */
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 1em 0;
            background-color: #fff;
        }}
        
        th, td {{
            border: 1px solid #dee2e6;
            padding: 12px;
            text-align: left;
        }}
        
        th {{
            background-color: #f8f9fa;
            font-weight: 600;
        }}
        
        tr:nth-child(even) {{
            background-color: #f8f9fa;
        }}
        
        /* 引用块 */
        blockquote {{
            margin: 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
            background-color: #f8f9fa;
            padding: 1em;
            border-radius: 0 4px 4px 0;
        }}
        
        /* 列表 */
        ul, ol {{
            padding-left: 2em;
            margin: 1em 0;
        }}
        
        li {{
            margin: 0.5em 0;
        }}
        
        /* 链接 */
        a {{
            color: #007bff;
            text-decoration: none;
        }}
        
        a:hover {{
            text-decoration: underline;
        }}
        
        /* 分割线 */
        hr {{
            margin: 2em 0;
            border: 0;
            border-top: 1px solid #e9ecef;
        }}
        
        /* 数学公式样式 */
        .math-inline, .math-display {{
            color: #d63384;
        }}
        
        /* 目录样式 */
        #table-of-contents {{
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            padding: 16px;
            margin: 1em 0;
        }}
        
        #table-of-contents h2 {{
            margin-top: 0;
            font-size: 1.2em;
        }}
        
        /* 响应式设计 */
        @media (max-width: 768px) {{
            body {{
                padding: 10px;
                font-size: 16px;
            }}
            
            pre {{
                padding: 12px;
                font-size: 0.8em;
            }}
        }}
        
        /* 打印样式 */
        @media print {{
            body {{
                max-width: 100%;
                padding: 0;
            }}
            
            pre {{
                white-space: pre-wrap;
                word-wrap: break-word;
            }}
        }}
    </style>
    
    <!-- MathJax 配置 -->
    <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
    <script>
        MathJax = {{
            tex: {{
                inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],
                displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']],
                processEscapes: true,
                processEnvironments: true,
                packages: {{'[+]': ['ams']}}
            }},
            options: {{
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre'],
                ignoreHtmlClass: 'tex2jax_ignore',
                processHtmlClass: 'tex2jax_process'
            }}
        }};
    </script>
</head>
<body>
    {html_body}
</body>
</html>"""
        
        # 写入 HTML 文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_template)
        
        print(f"✅ 成功转换!")
        print(f"   输入: {input_path}")
        print(f"   输出: {output_path}")
        print(f"   大小: {output_path.stat().st_size} 字节")
        return True
        
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        return False

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python md_to_html.py <输入文件.md> [输出文件.html]")
        print("示例: python md_to_html.py document.md")
        print("      python md_to_html.py document.md output.html")
        return 1
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_md_to_html(input_file, output_file)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())