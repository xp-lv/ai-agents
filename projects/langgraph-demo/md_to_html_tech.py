#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
专业技术文档转换器
专门处理包含复杂数学公式的 Markdown 文档

此工具会：
1. 保护数学公式不被 Markdown 解析器破坏
2. 使用 MathJax 正确渲染 LaTeX 公式
3. 生成专业的 HTML 技术文档
"""

import sys
import os
import re
from pathlib import Path

def escape_latex_formulas(content):
    """
    保护 LaTeX 公式，防止 Markdown 解析器干扰
    """
    # 存储所有公式
    formulas = []
    
    # 提取并替换独立公式 $$...$$
    def replace_display_math(match):
        formula = match.group(1)
        placeholder = f"DISPLAY_MATH_PLACEHOLDER_{len(formulas)}"
        formulas.append(('display', formula))
        return placeholder
    
    # 提取并替换行内公式 $...$
    def replace_inline_math(match):
        formula = match.group(1)
        placeholder = f"INLINE_MATH_PLACEHOLDER_{len(formulas)}"
        formulas.append(('inline', formula))
        return placeholder
    
    # 先处理独立公式（避免与行内公式冲突）
    content = re.sub(r'\$\$(.*?)\$\$', replace_display_math, content, flags=re.DOTALL)
    
    # 再处理行内公式
    content = re.sub(r'\$(.*?)\$', replace_inline_math, content, flags=re.DOTALL)
    
    return content, formulas

def restore_latex_formulas(content, formulas):
    """
    恢复被保护的 LaTeX 公式
    """
    # 恢复独立公式
    for i, (ftype, formula) in enumerate(formulas):
        if ftype == 'display':
            placeholder = f"DISPLAY_MATH_PLACEHOLDER_{i}"
            content = content.replace(placeholder, f"$$\n{formula}\n$$")
    
    # 恢复行内公式
    for i, (ftype, formula) in enumerate(formulas):
        if ftype == 'inline':
            placeholder = f"INLINE_MATH_PLACEHOLDER_{i}"
            content = content.replace(placeholder, f"${formula}$")
    
    return content

def simple_markdown_to_html(markdown_content):
    """
    简单的 Markdown 到 HTML 转换（避免复杂解析器的问题）
    """
    # 基本转换规则
    html = markdown_content
    
    # 标题
    html = re.sub(r'^###### (.+)$', r'<h6>\1</h6>', html, flags=re.MULTILINE)
    html = re.sub(r'^##### (.+)$', r'<h5>\1</h5>', html, flags=re.MULTILINE)
    html = re.sub(r'^#### (.+)$', r'<h4>\1</h4>', html, flags=re.MULTILINE)
    html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
    
    # 粗体和斜体
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
    
    # 代码块
    html = re.sub(r'```(.+?)```', r'<pre><code>\1</code></pre>', html, flags=re.DOTALL)
    html = re.sub(r'`(.+?)`', r'<code>\1</code>', html)
    
    # 引用
    html = re.sub(r'^> (.+)$', r'<blockquote>\1</blockquote>', html, flags=re.MULTILINE)
    
    # 列表
    html = re.sub(r'^\d+\. (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    
    # 换行
    html = html.replace('\n\n', '</p><p>')
    html = '<p>' + html + '</p>'
    
    return html

def convert_technical_doc(input_path, output_path=None):
    """
    转换技术文档
    """
    if not os.path.exists(input_path):
        print(f"错误：找不到文件 '{input_path}'")
        return False
    
    if output_path is None:
        input_path_obj = Path(input_path)
        output_path = input_path_obj.with_suffix('.html')
    else:
        output_path = Path(output_path)
    
    try:
        # 读取源文件
        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 保护数学公式
        protected_content, formulas = escape_latex_formulas(content)
        
        # 转换 Markdown（简单方式）
        html_body = simple_markdown_to_html(protected_content)
        
        # 恢复数学公式
        html_body = restore_latex_formulas(html_body, formulas)
        
        # 生成完整 HTML
        html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{Path(input_path).stem} - 技术文档</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #fff;
        }}
        
        h1, h2, h3, h4, h5, h6 {{
            color: #2c3e50;
            margin-top: 1.5em;
            margin-bottom: 0.5em;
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
        
        pre {{
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            padding: 16px;
            overflow-x: auto;
            font-family: "SFMono-Regular", Consolas, monospace;
        }}
        
        code {{
            background-color: #f1f3f4;
            padding: 0.2em 0.4em;
            border-radius: 3px;
            font-family: "SFMono-Regular", Consolas, monospace;
        }}
        
        pre code {{
            background-color: transparent;
            padding: 0;
        }}
        
        blockquote {{
            margin: 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
            background-color: #f8f9fa;
            padding: 1em;
        }}
        
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 1em 0;
        }}
        
        th, td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: left;
        }}
        
        th {{
            background-color: #f8f9fa;
            font-weight: 600;
        }}
    </style>
    
    <!-- MathJax 配置 -->
    <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
    <script>
        MathJax = {{
            tex: {{
                inlineMath: [['$', '$']],
                displayMath: [['$$', '$$']],
                processEscapes: true,
                processEnvironments: true
            }},
            options: {{
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre']
            }}
        }};
    </script>
</head>
<body>
    {html_body}
</body>
</html>"""
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_template)
        
        print(f"✅ 成功转换!")
        print(f"   输入: {input_path}")
        print(f"   输出: {output_path}")
        print(f"   大小: {output_path.stat().st_size} 字节")
        print(f"   保护了 {len([f for f in formulas if f[0]=='display'])} 个独立公式")
        print(f"   保护了 {len([f for f in formulas if f[0]=='inline'])} 个行内公式")
        return True
        
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 2:
        print("用法: python md_to_html_tech.py <输入文件.md> [输出文件.html]")
        print("示例: python md_to_html_tech.py document.md")
        return 1
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_technical_doc(input_file, output_file)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())