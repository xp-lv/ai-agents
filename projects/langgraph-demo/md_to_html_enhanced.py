#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版 Markdown 转 HTML 工具
专门优化数学公式渲染，解决复杂 LaTeX 公式显示问题

使用方法：
    python md_to_html_enhanced.py input.md [output.html]
"""

import sys
import os
import re
from pathlib import Path

def preprocess_math_formulas(markdown_content):
    """
    预处理数学公式，确保它们能被 MathJax 正确识别
    """
    # 保护行内公式中的特殊字符
    def protect_inline_math(match):
        formula = match.group(1)
        # 转义下划线等特殊字符，但保持 LaTeX 语法
        protected = formula.replace('_', '\\_')
        return f'${protected}$'
    
    # 保护独立公式中的特殊字符  
    def protect_display_math(match):
        formula = match.group(1)
        # 对于独立公式，通常不需要转义下划线
        return f'$${formula}$$'
    
    # 处理行内公式 $...$
    content = re.sub(r'\$(.*?)\$', protect_inline_math, markdown_content, flags=re.DOTALL)
    
    # 处理独立公式 $$...$$ (暂时不处理，保持原样)
    # content = re.sub(r'\$\$(.*?)\$\$', protect_display_math, content, flags=re.DOTALL)
    
    return content

def convert_md_to_html_enhanced(input_path, output_path=None):
    """
    增强版 Markdown 转 HTML 转换器
    """
    # 检查输入文件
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
            original_content = f.read()
        
        # 预处理数学公式
        processed_content = preprocess_math_formulas(original_content)
        
        # 转换为 HTML
        try:
            import markdown
        except ImportError:
            print("错误：未安装 markdown 库")
            print("请运行: pip install markdown")
            return False
            
        # 使用 markdown 库转换（基础配置）
        html_body = markdown.markdown(
            processed_content,
            extensions=[
                'fenced_code',
                'tables', 
                'nl2br'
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
        
        blockquote {{
            margin: 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
            background-color: #f8f9fa;
            padding: 1em;
        }}
    </style>
    
    <!-- MathJax 配置 - 增强版 -->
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
            }},
            startup: {{
                ready: () => {{
                    console.log('MathJax is loaded, but not yet initialized');
                    MathJax.startup.defaultReady();
                    console.log('MathJax is initialized, and the initial typeset is queued');
                }}
            }}
        }};
    </script>
</head>
<body>
    {html_body}
    
    <!-- 确保 MathJax 在页面加载后重新处理 -->
    <script>
        document.addEventListener('DOMContentLoaded', function() {{
            if (typeof MathJax !== 'undefined') {{
                MathJax.typesetPromise().then(() => {{
                    console.log('MathJax 渲染完成');
                }}).catch((err) => {{
                    console.log('MathJax 渲染出错:', err);
                }});
            }}
        }});
    </script>
</body>
</html>"""
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_template)
        
        print(f"✅ 成功转换!")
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
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python md_to_html_enhanced.py <输入文件.md> [输出文件.html]")
        print("示例: python md_to_html_enhanced.py document.md")
        return 1
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_md_to_html_enhanced(input_file, output_file)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())