#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终极版 Markdown 转 HTML 工具
完美处理技术文档，正确区分行内公式和独立公式

功能特色：
✅ 保持原始段落格式
✅ 行内公式 ($...$) 保持在同一行
✅ 独立公式 ($$...$$) 单独成行居中显示
✅ 支持复杂 LaTeX 数学公式
✅ 专业级样式和排版
"""

import sys
import os
import re
from pathlib import Path

def process_formulas(text):
    """
    处理文本中的数学公式
    """
    # 存储公式及其类型
    formulas = []
    
    # 处理独立公式 $$...$$
    def replace_display_formula(match):
        formula = match.group(1).strip()
        placeholder = f"DISPLAY_FORMULA_{len(formulas)}"
        formulas.append(('display', formula))
        return f"\n{placeholder}\n"
    
    # 处理行内公式 $...$
    def replace_inline_formula(match):
        formula = match.group(1).strip()
        placeholder = f"INLINE_FORMULA_{len(formulas)}"
        formulas.append(('inline', formula))
        return placeholder
    
    # 先处理独立公式
    text = re.sub(r'\$\$(.*?)\$\$', replace_display_formula, text, flags=re.DOTALL)
    
    # 再处理行内公式
    text = re.sub(r'\$(.*?)\$', replace_inline_formula, text)
    
    return text, formulas

def restore_formulas(html_content, formulas):
    """
    恢复公式到 HTML 中
    """
    # 恢复独立公式（块级元素）
    for i, (ftype, formula) in enumerate(formulas):
        if ftype == 'display':
            placeholder = f"DISPLAY_FORMULA_{i}"
            # 独立公式居中显示
            html_content = html_content.replace(
                f"<p>{placeholder}</p>", 
                f'<div class="math-display">$${formula}$$</div>'
            )
            # 处理没有被 <p> 包裹的情况
            html_content = html_content.replace(
                placeholder, 
                f'<div class="math-display">$${formula}$$</div>'
            )
    
    # 恢复行内公式（行内元素）
    for i, (ftype, formula) in enumerate(formulas):
        if ftype == 'inline':
            placeholder = f"INLINE_FORMULA_{i}"
            html_content = html_content.replace(
                placeholder, 
                f'<span class="math-inline">${formula}$</span>'
            )
    
    return html_content

def convert_ultimate_md_to_html(input_path, output_path=None):
    """
    终极版 Markdown 转 HTML 转换器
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
        
        # 处理公式
        processed_content, formulas = process_formulas(content)
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', processed_content)
        
        html_parts = []
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            # 处理代码块
            if para.startswith('```'):
                lines = para.split('\n')
                if len(lines) >= 2:
                    lang = lines[0][3:].strip() if len(lines[0]) > 3 else ''
                    code_content = '\n'.join(lines[1:-1]) if len(lines) > 2 else ''
                    if lang:
                        html_parts.append(f'<pre><code class="language-{lang}">{code_content}</code></pre>')
                    else:
                        html_parts.append(f'<pre><code>{code_content}</code></pre>')
                continue
            
            # 处理标题
            if para.startswith('#'):
                level = len(para) - len(para.lstrip('#'))
                content = para.lstrip('#').strip()
                html_parts.append(f'<h{level}>{content}</h{level}>')
                continue
            
            # 处理列表项
            list_items = []
            lines = para.split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('- ') or line.startswith('* '):
                    content = line[2:].strip()
                    list_items.append(f'<li>{content}</li>')
                elif re.match(r'^\d+\.\s', line):
                    content = re.sub(r'^\d+\.\s*', '', line)
                    list_items.append(f'<li>{content}</li>')
            
            if list_items:
                html_parts.append('<ul>' + ''.join(list_items) + '</ul>')
                continue
            
            # 处理引用
            if para.startswith('>'):
                content = para[1:].strip()
                html_parts.append(f'<blockquote>{content}</blockquote>')
                continue
            
            # 普通段落处理
            # 处理粗体和斜体
            processed_para = para
            processed_para = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', processed_para)
            processed_para = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', processed_para)
            processed_para = re.sub(r'`(.+?)`', r'<code>\1</code>', processed_para)
            
            html_parts.append(f'<p>{processed_para}</p>')
        
        # 组装 HTML
        html_body = '\n'.join(html_parts)
        
        # 恢复公式
        html_body = restore_formulas(html_body, formulas)
        
        # 生成完整 HTML
        html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{Path(input_path).stem} - 技术文档</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #fff;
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
        
        /* 段落样式 */
        p {{
            margin: 1em 0;
            text-align: justify;
            text-justify: inter-ideograph;
        }}
        
        /* 代码样式 */
        pre {{
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            padding: 16px;
            overflow-x: auto;
            font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
            font-size: 0.9em;
            line-height: 1.4;
            margin: 1em 0;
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
        
        /* 引用样式 */
        blockquote {{
            margin: 1em 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
            background-color: #f8f9fa;
        }}
        
        /* 列表样式 */
        ul, ol {{
            padding-left: 2em;
            margin: 1em 0;
        }}
        
        li {{
            margin: 0.5em 0;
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
        
        /* 数学公式样式 */
        .math-inline {{
            color: #d63384;
        }}
        
        .math-display {{
            color: #d63384;
            text-align: center;
            margin: 2em 0;
            padding: 1em;
        }}
        
        /* 链接样式 */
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
    </style>
    
    <!-- MathJax 配置 -->
    <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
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
        
        // 确保页面加载后渲染公式
        document.addEventListener('DOMContentLoaded', function() {{
            if (typeof MathJax !== 'undefined') {{
                MathJax.startup.promise.then(() => {{
                    MathJax.typesetPromise().catch((err) => {{
                        console.log('MathJax 渲染错误:', err);
                    }});
                }});
            }}
        }});
    </script>
</head>
<body>
    {html_body}
</body>
</html>"""
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_template)
        
        print(f"✅ 终极版转换完成!")
        print(f"   输入: {input_path}")
        print(f"   输出: {output_path}")
        print(f"   大小: {output_path.stat().st_size} 字节")
        print(f"   处理了 {len([f for f in formulas if f[0]=='inline'])} 个行内公式")
        print(f"   处理了 {len([f for f in formulas if f[0]=='display'])} 个独立公式")
        return True
        
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 2:
        print("用法: python md_to_html_ultimate.py <输入文件.md> [输出文件.html]")
        print("示例: python md_to_html_ultimate.py document.md")
        return 1
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_ultimate_md_to_html(input_file, output_file)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())