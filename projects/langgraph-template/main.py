"""
物理环节分解与验证系统

系统目标：
- 输入：非结构化的物理文档（自然语言描述）
- 输出：经过验证的、可执行计算的物理环节

核心逻辑：
- 分解 -> 验证 -> 修正 的闭环迭代模式
- 三个专家代理协作：分解专家、验证专家、修正专家

图结构：
  START -> decompose_physics(分解专家) -> validate_decomposition(验证专家)
                                              |
                              ┌───────────────┴───────────────┐
                              ↓                               ↓
                        验证成功 -> END               验证失败 -> revise_physics_steps(修正专家)
                                                                      |
                                                                      ↓
                                                            validate_decomposition(循环)
"""

import os
from pathlib import Path
from typing import Literal, Annotated
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# 加载环境变量
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

if not os.getenv("OPENAI_API_KEY"):
    print("错误：未找到 OPENAI_API_KEY，请检查根目录 .env 文件")
    exit(1)


# ============================================================
# 第 1 步：定义状态 (AgentState)
# ============================================================
class AgentState(BaseModel):
    """物理分析系统的状态定义"""
    
    # 当前物理文档
    current_document: str = Field(default="", description="当前待分析的物理文档内容")
    
    # 当前分解出的物理环节
    current_physics_steps: str = Field(default="", description="当前分解出的物理环节")
    
    # 修改意见
    modification_opinions: str = Field(default="", description="验证专家给出的修改意见")
    
    # 历史记录队列（存储历次分解和修改记录）
    history_queue: list[str] = Field(default_factory=list, description="历次物理环节的修改历史")
    
    # 验证结果
    is_valid: bool = Field(default=False, description="验证是否通过")
    
    # 迭代次数
    iteration_count: int = Field(default=0, description="当前迭代次数")
    
    # 最大迭代次数（防止无限循环）
    max_iterations: int = Field(default=5, description="最大迭代次数")


# ============================================================
# 第 2 步：初始化 LLM
# ============================================================
llm = ChatOpenAI(
    model="qwen3.5-plus",
    temperature=0,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


# ============================================================
# 第 3 步：定义节点函数
# ============================================================

def decompose_physics(state: AgentState) -> dict:
    """
    物理学家一（分解专家）
    
    输入：物理文档
    任务：对物理文档进行初步分解，将复杂的物理过程拆解为独立的步骤或阶段
    输出：分解出的物理环节
    """
    print("\n" + "="*50)
    print("🔬 物理学家一（分解专家）正在工作...")
    print("="*50)
    
    system_prompt = """你是一位资深的物理学家，专门负责物理问题的分解分析。

你的任务是将物理文档中的问题描述分解为清晰的物理环节。

分解要求：
1. 识别问题中的关键物理量（变量、常量）
2. 确定适用的物理定律和公式
3. 明确初始条件和边界条件
4. 将物理过程拆解为顺序的、可计算的环节

输出格式：
[环节1名称] -> [环节2名称] -> ... -> [最终结果]

每个环节应包含：
- 环节名称
- 涉及的物理量
- 使用的物理定律/公式
- 计算步骤说明

请用中文回答。"""
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"请分析以下物理文档并分解物理环节：\n\n{state.current_document}")
    ]
    
    response = llm.invoke(messages)
    physics_steps = response.content
    
    print(f"\n📄 分解结果：\n{physics_steps}")
    
    return {
        "current_physics_steps": physics_steps,
        "iteration_count": state.iteration_count + 1
    }


def validate_decomposition(state: AgentState) -> dict:
    """
    物理学家二（验证专家）
    
    输入：物理文档 + 当前物理环节
    任务：判断当前物理环节是否无损分解了原始文档内容
    输出：
        - 如果无损：is_valid = True
        - 如果有损：is_valid = False + modification_opinions
    """
    print("\n" + "="*50)
    print("🔍 物理学家二（验证专家）正在验证...")
    print("="*50)
    
    system_prompt = """你是一位严谨的物理学家，专门负责验证物理分析的完整性和准确性。

你的任务是判断当前的"物理环节"是否无损分解了原始物理文档的内容。

验证标准：
1. 原始文档中的所有关键物理量是否都被包含？
2. 物理定律的应用是否正确？
3. 初始条件和边界条件是否明确？
4. 环节之间的逻辑关系是否正确？
5. 是否存在遗漏或曲解？

输出要求：
首先回答 "验证结果：通过" 或 "验证结果：不通过"
如果通过，说明理由。
如果不通过，详细列出修改意见。

请用中文回答。"""
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""原始物理文档：
{state.current_document}

当前分解的物理环节：
{state.current_physics_steps}

请验证上述分解是否无损地包含了原始文档的所有物理信息。""")
    ]
    
    response = llm.invoke(messages)
    validation_result = response.content
    
    print(f"\n📋 验证结果：\n{validation_result}")
    
    # 判断验证是否通过
    is_valid = "验证结果：通过" in validation_result or "验证结果:通过" in validation_result
    
    if is_valid:
        print("\n✅ 验证通过！")
        return {"is_valid": True}
    else:
        print("\n❌ 验证未通过，需要修正")
        # 添加到历史记录
        new_history = state.history_queue + [f"第{state.iteration_count}次分解：{state.current_physics_steps}"]
        return {
            "is_valid": False,
            "modification_opinions": validation_result,
            "history_queue": new_history
        }


def revise_physics_steps(state: AgentState) -> dict:
    """
    物理学家三（修正专家）
    
    输入：物理文档 + 历次物理环节 + 修改意见
    任务：根据修改意见修正物理环节
    输出：修正后的物理环节
    """
    print("\n" + "="*50)
    print("🔧 物理学家三（修正专家）正在修正...")
    print("="*50)
    
    # 构建历史记录摘要
    history_summary = "\n".join(state.history_queue) if state.history_queue else "暂无历史记录"
    
    system_prompt = """你是一位经验丰富的物理学家，专门负责修正和完善物理分析。

你的任务是根据验证专家的修改意见，对当前的物理环节进行修正。

修正要求：
1. 仔细阅读验证专家的修改意见
2. 对照原始物理文档，找出遗漏或错误
3. 保持已有的正确分析，只修正有问题的部分
4. 确保修正后的环节完整、准确、逻辑清晰

输出格式：
[环节1名称] -> [环节2名称] -> ... -> [最终结果]

每个环节应包含：
- 环节名称
- 涉及的物理量
- 使用的物理定律/公式
- 计算步骤说明

请用中文回答。"""
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""原始物理文档：
{state.current_document}

当前分解的物理环节：
{state.current_physics_steps}

修改意见：
{state.modification_opinions}

历史分解记录（供参考）：
{history_summary}

请根据修改意见修正物理环节。""")
    ]
    
    response = llm.invoke(messages)
    revised_steps = response.content
    
    print(f"\n📝 修正结果：\n{revised_steps}")
    
    return {"current_physics_steps": revised_steps}


# ============================================================
# 第 4 步：定义路由函数
# ============================================================
def should_continue(state: AgentState) -> Literal["revise_physics_steps", "__end__"]:
    """
    判断是否需要继续修正
    
    - 验证通过：结束
    - 验证失败且未超过最大迭代次数：继续修正
    - 验证失败但超过最大迭代次数：强制结束
    """
    if state.is_valid:
        return "__end__"
    
    if state.iteration_count >= state.max_iterations:
        print(f"\n⚠️ 已达到最大迭代次数 ({state.max_iterations})，强制结束")
        return "__end__"
    
    return "revise_physics_steps"


# ============================================================
# 第 5 步：构建并编译图
# ============================================================
def build_graph() -> StateGraph:
    """构建物理环节分解与验证系统的图"""
    graph_builder = StateGraph(AgentState)
    
    # 添加节点
    graph_builder.add_node("decompose_physics", decompose_physics)
    graph_builder.add_node("validate_decomposition", validate_decomposition)
    graph_builder.add_node("revise_physics_steps", revise_physics_steps)
    
    # 添加边
    graph_builder.add_edge(START, "decompose_physics")
    graph_builder.add_edge("decompose_physics", "validate_decomposition")
    graph_builder.add_conditional_edges("validate_decomposition", should_continue)
    graph_builder.add_edge("revise_physics_steps", "validate_decomposition")
    
    return graph_builder.compile()


# 编译图
graph = build_graph()


# ============================================================
# 第 6 步：运行入口
# ============================================================
def run():
    """运行物理环节分解与验证系统"""
    print("\n" + "="*60)
    print("🔬 物理环节分解与验证系统")
    print("="*60)
    print("\n本系统采用三个专家代理协作：")
    print("  1. 物理学家一（分解专家）：初步分解物理环节")
    print("  2. 物理学家二（验证专家）：验证分解是否无损")
    print("  3. 物理学家三（修正专家）：根据意见修正环节")
    print("\n输入 'quit' 退出")
    print("-"*60)
    
    while True:
        # 读取物理文档
        doc_path = Path(__file__).parent / "physics_documents" / "inverse-scatter-doc.txt"
        
        if doc_path.exists():
            print(f"\n📁 检测到物理文档：{doc_path}")
            with open(doc_path, "r", encoding="utf-8") as f:
                document = f.read().strip()
            
            if not document:
                print("⚠️ 文档内容为空，请先在 physics_documents/current_document.txt 中输入物理问题描述")
                user_input = input("\n按回车键重试，或输入 'quit' 退出：")
                if user_input.lower() in ("quit", "exit", "q"):
                    break
                continue
        else:
            print(f"\n⚠️ 未找到物理文档：{doc_path}")
            print("请先在 physics_documents/current_document.txt 中放入物理问题描述")
            user_input = input("\n按回车键重试，或输入 'quit' 退出：")
            if user_input.lower() in ("quit", "exit", "q"):
                break
            continue
        
        print(f"\n📄 物理文档内容：\n{document}")
        print("\n" + "-"*60)
        print("开始分析...")
        
        # 初始化状态
        initial_state = AgentState(current_document=document)
        
        # 运行图
        final_state = graph.invoke(initial_state)
        
        # 输出最终结果
        print("\n" + "="*60)
        print("📊 最终分析结果")
        print("="*60)
        print(f"\n物理环节：\n{final_state['current_physics_steps']}")
        print(f"\n迭代次数：{final_state['iteration_count']}")
        print(f"验证状态：{'✅ 通过' if final_state['is_valid'] else '⚠️ 未完全验证'}")
        
        # 询问是否继续
        print("\n" + "-"*60)
        user_input = input("\n是否继续分析新的文档？(输入 'quit' 退出，其他任意键继续)：")
        if user_input.lower() in ("quit", "exit", "q"):
            print("再见！")
            break


if __name__ == "__main__":
    run()
