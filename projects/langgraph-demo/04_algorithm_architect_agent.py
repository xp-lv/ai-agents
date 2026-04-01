import os
import re
from pathlib import Path
from typing import TypedDict, List
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# 0. 加载环境变量
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

if not os.getenv("OPENAI_API_KEY"):
    print("错误：未找到 OPENAI_API_KEY，请检查根目录 .env 文件")
    exit(1)

# 1. 定义状态 (State)
class GraphState(TypedDict):
    standard_doc_content: str   # 规范文档的内容
    algorithm_desc: str         # 物理算法的描述
    product_requirements: str   # 产品经理输出的初步要求
    technical_doc_draft: str    # 架构师输出的技术文档
    user_feedback: str          # 用户的反馈（如果需要修改）
    is_approved: bool           # 是否审核通过
    polished_doc_content: str   # 撰写员校对后的 Markdown 内容
    output_file_path: str       # 生成的文件路径
    validation_errors: List[str]  # 自动检测到的格式错误
    coder_feedback: str         # 代码师的评估意见
    update_standard_requested: bool  # 是否请求更新规范文档
    standard_update_proposal: str    # 规范文档更新建议

# 2. 初始化 LLM
llm = ChatOpenAI(
    model="qwen3.5-plus",
    temperature=0,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# ==========================================
# 3. 定义节点函数
# ==========================================

def product_manager_node(state: GraphState):
    """角色：产品经理 - 初步分析需求"""
    print("\n--- 产品经理正在分析需求... ---")
    
    system_prompt = """
    你是一位资深技术产品经理。你手头有一份《工业级算法工程详细设计文档编写规范》。
    
    你的任务：
    1. 阅读【规范文档】。
    2. 阅读用户提供的【物理算法描述】。
    3. 提炼出针对该算法的"设计需求简报"。
    
    注意：你不需要写具体代码或详细公式，你需要告诉架构师：
    - 这个算法涉及哪些核心模块（参考规范2.2）。
    - 哪些数据类型是关键的（参考规范2.1）。
    - 强调必须遵守的格式要求（如LaTeX公式、类型安全）。
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【规范文档内容】:
        {state['standard_doc_content']}
        
        【物理算法描述】:
        {state['algorithm_desc']}
        
        请输出给架构师的指令：
        """)
    ]
    
    response = llm.invoke(messages)
    return {"product_requirements": response.content}

def algorithm_architect_node(state: GraphState):
    """角色：算法架构师 - 编写技术文档"""
    print("\n--- 算法架构师正在编写详细设计文档... ---")
    
    system_prompt = """
    你是一位严谨的工业级算法架构师。
    
    你的任务：
    依据【产品经理的需求简报】和【物理算法描述】，编写一份符合《编写规范》的详细设计文档。
    
    必须严格遵守的格式：
    1. 必须包含章节：2.1 全局数据字典, 2.2 工程文件架构, 2.3 函数接口详细规格, 2.4 状态管理, 2.5 配置管理。
    2. 数学公式必须使用 LaTeX 格式（$...$）。
    3. 变量名必须符合 Python 规范，且必须在数据字典中定义。
    4. 必须明确数据类型（Type）和维度（Shape）。
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【产品经理指令】:
        {state['product_requirements']}
        
        【物理算法描述】:
        {state['algorithm_desc']}
        
        【用户修改意见】:
        {state['user_feedback'] if state['user_feedback'] else '无（首次编写）'}
        
        请开始编写详细设计文档：
        """)
    ]
    
    response = llm.invoke(messages)
    return {"technical_doc_draft": response.content}

def coder_node(state: GraphState):
    """角色：代码师 - 评估技术文档的可实现性"""
    print("\n--- 💻 代码师正在评估技术文档的可实现性... ---")
    
    system_prompt = """
    你是一位经验丰富的算法工程师/代码师。你将从纯代码实现的角度评估这份技术文档。
    
    你的任务：
    1. 仔细阅读【技术文档草稿】。
    2. 判断凭借这份文档是否能够写出完整、正确的代码实现。
    3. 如果可以，指出文档的优点。
    4. 如果不可以，详细说明缺失了哪些关键信息（如：接口不明确、参数不全、逻辑不清晰等）。
    
    输出格式：
    【结论】: 可以实现 / 不可以实现
    【优点】: （如果是可以实现）
    【问题】: （如果是不可以实现）
    【建议】: 具体的改进建议
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【技术文档草稿】:
        {state['technical_doc_draft']}
        
        请评估这份文档：
        """)
    ]
    
    response = llm.invoke(messages)
    return {"coder_feedback": response.content}

def human_review_node(state: GraphState):
    """角色：人工审核 - 生成 HTML 和 Markdown 双文件供审核"""
    print("\n--- 📄 正在生成待审核材料... ---")
    
    script_dir = Path(__file__).resolve().parent
    timestamp = os.urandom(4).hex()
    
    # 1. 生成 Markdown 文件
    md_filename = f"draft_for_review_{timestamp}.md"
    md_file_path = script_dir / md_filename
    
    # 将代码师意见附加到文档末尾
    full_content = state['technical_doc_draft']
    if state['coder_feedback']:
        full_content += f"\n\n---\n## 💻 代码师评估意见\n\n{state['coder_feedback']}\n"
    
    with open(md_file_path, "w", encoding="utf-8") as f:
        f.write(full_content)
    
    # 2. 生成 HTML 文件（支持 MathJax 渲染公式）
    try:
        import markdown
        html_content = markdown.markdown(
            full_content,
            extensions=['fenced_code', 'tables', 'nl2br']
        )
        
        html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>算法设计文档审核稿</title>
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
        h1, h2, h3, h4, h5, h6 {{
            color: #2c3e50;
            border-bottom: 1px solid #eee;
            padding-bottom: 0.3em;
            margin-top: 1.5em;
        }}
        h1 {{ font-size: 2em; }}
        h2 {{ font-size: 1.5em; }}
        h3 {{ font-size: 1.3em; }}
        pre {{
            background-color: #f6f8fa;
            padding: 16px;
            overflow: auto;
            border-radius: 6px;
            border: 1px solid #e1e4e8;
        }}
        code {{
            background-color: rgba(27,31,35,0.05);
            padding: 0.2em 0.4em;
            border-radius: 3px;
            font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
        }}
        pre code {{
            background-color: transparent;
            padding: 0;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 20px 0;
        }}
        th, td {{
            border: 1px solid #dfe2e5;
            padding: 8px 12px;
            text-align: left;
        }}
        th {{
            background-color: #f6f8fa;
            font-weight: 600;
        }}
        blockquote {{
            margin: 0;
            padding: 0 1em;
            color: #6a737d;
            border-left: 0.25em solid #dfe2e5;
        }}
        hr {{
            margin: 24px 0;
            border: 0;
            border-top: 1px solid #e1e4e8;
        }}
        /* 公式样式 */
        .math-inline, .math-display {{
            color: #d63384;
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
                processEnvironments: true
            }},
            options: {{
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre']
            }}
        }};
    </script>
</head>
<body>
    {html_content}
</body>
</html>"""
        
        html_filename = f"draft_for_review_{timestamp}.html"
        html_file_path = script_dir / html_filename
        
        with open(html_file_path, "w", encoding="utf-8") as f:
            f.write(html_template)
            
        print(f"📝 Markdown 文档已保存至: {md_file_path}")
        print(f"🌐 HTML 文档已保存至: {html_file_path}")
        print("请打开 HTML 文件查看渲染效果（支持数学公式），Markdown 文件供参考。\n")
        
    except ImportError:
        print(f"⚠️  未安装 markdown 库，仅生成 Markdown 文件: {md_file_path}")
        print("如需 HTML 渲染，请运行: pip install markdown\n")
    
    decision = input("请审核文档 (输入 'y' 通过, 输入 'r' 并重写并附带修改意见): ")
    
    if decision.lower() == 'y':
        return {"is_approved": True, "user_feedback": ""}
    else:
        feedback = input("请输入修改意见: ")
        return {"is_approved": False, "user_feedback": feedback}

def pm_revision_node(state: GraphState):
    """角色：产品经理（修订版）- 结合审核意见和代码师意见重新指导"""
    print("\n--- 🔧 产品经理正在结合审核意见和代码师意见重新指导... ---")
    
    system_prompt = """
    你是一位资深技术产品经理。你现在需要根据：
    1. 人工审核的反馈
    2. 代码师的评估意见
    来重新指导架构师修改文档。
    
    你的任务：
    1. 阅读【规范文档】。
    2. 阅读【人工审核反馈】。
    3. 阅读【代码师评估意见】。
    4. 结合之前的【产品经理原始指令】，生成一份详细的"修改指令"给架构师。
    
    输出要求：
    - 明确指出哪些地方需要修改
    - 说明为什么要这样修改（引用规范条款、代码实现角度）
    - 给出具体的修改建议
    - 保持语气专业但友好
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【规范文档内容】:
        {state['standard_doc_content']}
        
        【人工审核反馈】:
        {state['user_feedback']}
        
        【代码师评估意见】:
        {state['coder_feedback']}
        
        【产品经理原始指令】:
        {state['product_requirements']}
        
        请输出给架构师的修改指令：
        """)
    ]
    
    response = llm.invoke(messages)
    return {"product_requirements": response.content}

def technical_writer_node(state: GraphState):
    """角色：技术文档撰写员 - 校对并输出最终 Markdown"""
    print("\n--- 📝 技术文档撰写员正在校对文档... ---")
    
    draft = state['technical_doc_draft']
    errors = []

    # --- A. 代码级自动化检查 ---
    temp = re.sub(r'\$\$.*?\$\$', '', draft, flags=re.DOTALL)
    single_dollar_count = temp.count('$')
    if single_dollar_count % 2 != 0:
        errors.append("检测到 LaTeX 行内公式 ($) 数量为奇数，可能存在未闭合的公式。")

    code_blocks = re.findall(r'```python(.*?)```', draft, re.DOTALL)
    invalid_vars = []
    for block in code_blocks:
        vars_found = re.findall(r'^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=', block, re.MULTILINE)
        for v in vars_found:
            if not re.match(r'^[a-z_][a-z0-9_]*$', v):
                invalid_vars.append(v)
    
    if invalid_vars:
        errors.append(f"发现不符合 PEP8 规范的变量名: {', '.join(invalid_vars)}")

    # --- B. LLM 修复与优化 ---
    system_prompt = """
    你是一位专业的技术文档撰写员和排版专家。
    
    任务：
    1. 阅读【原始草稿】和【检测到的错误列表】。
    2. 如果存在错误，请修正它们（闭合公式、重命名变量）。
    3. 优化文档的可读性：确保标题层级清晰，列表格式统一。
    4. **关键**：输出必须是纯净的、优化的 Markdown 格式，不要包含任何额外的解释性文字。
    """
    
    feedback_context = "\n".join(errors) if errors else "无明显格式错误，请直接优化排版。"

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【检测到的错误】:
        {feedback_context}
        
        【原始草稿】:
        {draft}
        
        请输出修正并优化后的 Markdown 内容：
        """)
    ]
    
    response = llm.invoke(messages)
    polished_markdown = response.content
    
    # --- C. 保存最终文档 ---
    script_dir = Path(__file__).resolve().parent
    filename = f"final_design_doc_{os.urandom(4).hex()}.md"
    file_path = script_dir / filename
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(polished_markdown)
        
    print(f"✅ 最终文档已生成并保存至: {file_path}")
    
    return {
        "polished_doc_content": polished_markdown,
        "output_file_path": str(file_path),
        "validation_errors": errors
    }

def doc_maintainer_node(state: GraphState):
    """角色：文档维护员 - 评估是否需要更新规范文档"""
    print("\n--- 📚 文档维护员正在评估是否需要更新规范文档... ---")
    
    system_prompt = """
    你是一位专业的文档维护专家。你的任务是判断基于本次生成的技术文档，
    是否需要对《算法开发前置技术文档要求说明》进行更新。
    
    判断标准：
    1. 本次技术文档中是否有新的最佳实践值得纳入规范
    2. 规范文档中是否有遗漏的重要内容被本次实践证明是必要的
    3. 是否发现了规范中不合理或过时的要求
    4. 本次项目的特殊需求是否具有普遍性，值得推广到规范中
    
    如果需要更新，请提出具体的修改建议。
    如果不需要更新，请说明原因。
    
    输出格式：
    【是否需要更新】: 是 / 否
    【理由】: 简要说明
    【修改建议】: （如果需要更新）
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【最终技术文档】:
        {state['polished_doc_content']}
        
        【原规范文档】:
        {state['standard_doc_content']}
        
        请评估是否需要更新规范文档：
        """)
    ]
    
    response = llm.invoke(messages)
    return {"standard_update_proposal": response.content}

def standard_update_review_node(state: GraphState):
    """角色：人工审核规范更新 - 决定是否更新规范文档"""
    print("\n" + "="*60)
    print("📚 规范文档更新提议")
    print("="*60)
    print(state['standard_update_proposal'])
    print("="*60)
    
    decision = input("\n是否要更新《算法开发前置技术文档要求说明》？(y/n): ")
    
    if decision.lower() == 'y':
        return {"update_standard_requested": True}
    else:
        return {"update_standard_requested": False}

def standard_updater_node(state: GraphState):
    """角色：规范文档更新者 - 根据提议更新规范文档"""
    print("\n--- 📝 正在更新规范文档... ---")
    
    system_prompt = """
    你是一位文档编辑专家。请根据【更新提议】来修改【原规范文档】。
    
    要求：
    1. 保持原文风格和结构
    2. 只添加或修改必要的部分
    3. 确保语言准确、专业
    4. 输出完整的更新后文档内容
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""
        【更新提议】:
        {state['standard_update_proposal']}
        
        【原规范文档】:
        {state['standard_doc_content']}
        
        请输出更新后的完整规范文档：
        """)
    ]
    
    response = llm.invoke(messages)
    updated_content = response.content
    
    # 保存更新后的规范文档
    script_dir = Path(__file__).resolve().parent
    standard_path = script_dir / "算法开发前置技术文档要求说明.md"
    
    with open(standard_path, "w", encoding="utf-8") as f:
        f.write(updated_content)
    
    print(f"✅ 规范文档已更新并保存至: {standard_path}")
    
    return {"standard_doc_content": updated_content}

# ==========================================
# 4. 定义路由逻辑
# ==========================================

def route_after_review(state: GraphState):
    if state['is_approved']:
        return "technical_writer"
    else:
        return "pm_revision"

def route_after_writer(state: GraphState):
    return "doc_maintainer"

def route_after_standard_review(state: GraphState):
    if state['update_standard_requested']:
        return "standard_updater"
    else:
        return END

# ==========================================
# 5. 构建图谱
# ==========================================

builder = StateGraph(GraphState)

# 添加节点
builder.add_node("product_manager", product_manager_node)
builder.add_node("architect", algorithm_architect_node)
builder.add_node("coder", coder_node)
builder.add_node("human_review", human_review_node)
builder.add_node("pm_revision", pm_revision_node)
builder.add_node("technical_writer", technical_writer_node)
builder.add_node("doc_maintainer", doc_maintainer_node)
builder.add_node("standard_update_review", standard_update_review_node)
builder.add_node("standard_updater", standard_updater_node)

# 定义边
builder.set_entry_point("product_manager")
builder.add_edge("product_manager", "architect")
builder.add_edge("architect", "coder")
builder.add_edge("coder", "human_review")
builder.add_edge("pm_revision", "architect")

# 审核后分流
builder.add_conditional_edges(
    "human_review",
    route_after_review,
    {
        "technical_writer": "technical_writer",
        "pm_revision": "pm_revision"
    }
)

# 技术文档完成后 -> 文档维护员
builder.add_conditional_edges(
    "technical_writer",
    route_after_writer,
    {
        "doc_maintainer": "doc_maintainer"
    }
)

# 文档维护员 -> 人工审核规范更新
builder.add_edge("doc_maintainer", "standard_update_review")

# 规范更新审核后分流
builder.add_conditional_edges(
    "standard_update_review",
    route_after_standard_review,
    {
        "standard_updater": "standard_updater",
        END: END
    }
)

# 更新完成后结束
builder.add_edge("standard_updater", END)

# 编译图
app = builder.compile()

# ==========================================
# 6. 运行示例
# ==========================================

if __name__ == "__main__":
    # 读取规范文档和物理模型文档
    script_dir = Path(__file__).resolve().parent
    standard_path = script_dir / "算法开发前置技术文档要求说明.md"
    algorithm_path = script_dir / "物理模型指导文档.md"

    with open(standard_path, "r", encoding="utf-8") as f:
        standard_text = f.read()

    with open(algorithm_path, "r", encoding="utf-8") as f:
        algorithm_text = f.read()

    # 初始状态
    inputs = {
        "standard_doc_content": standard_text,
        "algorithm_desc": algorithm_text,
        "product_requirements": "",
        "technical_doc_draft": "",
        "user_feedback": "",
        "is_approved": False,
        "polished_doc_content": "",
        "output_file_path": "",
        "validation_errors": [],
        "coder_feedback": "",
        "update_standard_requested": False,
        "standard_update_proposal": ""
    }

    # 运行
    for output in app.stream(inputs):
        for key, value in output.items():
            print(f"节点 [{key}] 执行完毕。")