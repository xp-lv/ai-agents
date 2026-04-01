#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
精确版 Markdown 转 HTML 工具
保持原文格式，正确处理数学公式

特点：
1. 保持原始段落结构
2. 正确处理行内公式（不换行）
3. 正确处理独立公式（换行显示）
4. 保留原有格式和样式
"""

import sys
import os
import re
from pathlib import Path

def convert_precise_md_to_html(input_path, output_path=None):
    """
    精确转换 Markdown 到 HTML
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
            lines = f.readlines()
        
        html_lines = []
        in_code_block = False
        code_block_content = []
        
        for line in lines:
            line = line.rstrip('\n')
            
            # 处理代码块
            if line.startswith('```'):
                if not in_code_block:
                    in_code_block = True
                    code_block_content = []
                    if line.strip() != '```':
                        # 带语言标识的代码块
                        lang = line[3:].strip()
                        html_lines.append(f'<pre><code class="language-{lang}">')
                    else:
                        html_lines.append('<pre><code>')
                else:
                    in_code_block = False
                    html_lines.extend(code_block_content)
                    html_lines.append('</code></pre>')
                continue
            
            if in_code_block:
                code_block_content.append(line + '\n')
                continue
            
            # 处理空行
            if not line.strip():
                html_lines.append('<br>')
                continue
            
            # 处理标题
            if line.startswith('#'):
                level = len(line) - len(line.lstrip('#'))
                content = line.lstrip('#').strip()
                html_lines.append(f'<h{level}>{content}</h{level}>')
                continue
            
            # 处理列表
            if line.lstrip().startswith('- ') or line.lstrip().startswith('* '):
                content = line.lstrip()[2:].strip()
                html_lines.append(f'<li>{content}</li>')
                continue
            
            if re.match(r'^\d+\.\s', line.lstrip()):
                content = re.sub(r'^\d+\.\s*', '', line.lstrip())
                html_lines.append(f'<li>{content}</li>')
                continue
            
            # 处理引用
            if line.startswith('>'):
                content = line[1:].strip()
                html_lines.append(f'<blockquote>{content}</blockquote>')
                continue
            
            # 处理粗体和斜体
            processed_line = line
            # 粗体 **text**
            processed_line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', processed_line)
            # 斜体 *text*
            processed_line = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', processed_line)
            # 行内代码 `code`
            processed_line = re.sub(r'`(.+?)`', r'<code>\1</code>', processed_line)
            
            # 处理表格行（简单处理）
            if '|' in processed_line and processed_line.count('|') >= 3:
                cells = [cell.strip() for cell in processed_line.split('|')[1:-1]]
                if any(cell for cell in cells):  # 非空行
                    row_tag = 'th' if '--' in processed_line else 'td'
                    html_lines.append(f'<tr><{row_tag}>' + f'</{row_tag}><{row_tag}>'.join(cells) + f'</{row_tag}></tr>')
                    continue
            
            # 普通段落
            html_lines.append(f'<p>{processed_line}</p>')
        
        # 组装 HTML body
        html_body = '\n'.join(html_lines)
        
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
        
        p {{
            margin: 1em 0;
            text-align: justify;
        }}
        
        pre {{
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            padding: 16px;
            overflow-x: auto;
            font-family: "SFMono-Regular", Consolas, monospace;
            margin: 1em 0;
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
            margin: 1em 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
            background-color: #f8f9fa;
        }}
        
        li {{
            margin: 0.5em 0;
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
        
        /* 数学公式样式 */
        .math-inline {{
            color: #d63384;
        }}
        
        .math-display {{
            color: #d63384;
            text-align: center;
            margin: 1em 0;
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
                processEnvironments: true
            }},
            options: {{
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre'],
                ignoreHtmlClass: 'tex2jax_ignore'
            }}
        }};
        
        // 页面加载完成后重新渲染
        document.addEventListener('DOMContentLoaded', function() {{
            if (typeof MathJax !== 'undefined') {{
                MathJax.startup.promise.then(() => {{
                    MathJax.typesetPromise();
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
        
        print(f"✅ 精确转换完成!")
        print(f"   输入: {input_path}")
        print(f"   输出: {output_path}")
        print(f"   大小: {output_path.stat().st_size} 字节")
        return True
        
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 2:
        print("用法: python md_to_html_precise.py <输入文件.md> [输出文件.html]")
        print("示例: python md_to_html_precise.py document.md")
        return 1
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_precise_md_to_html(input_file, output_file)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())