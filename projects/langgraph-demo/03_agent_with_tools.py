"""
LangGraph 工具调用 Agent 演示 - ReAct 模式

核心概念：
- Tool (工具): LLM 可以调用的外部函数
- Conditional Edge: LLM 决定是调用工具还是直接回复
- 循环: 调用工具 -> 将结果返回 LLM -> LLM 再次判断 -> 直到 LLM 决定不再调用工具

本示例构建一个可以查询天气和做数学计算的 Agent。
图结构：
  START -> agent(LLM 推理) -> 是否调用工具?
           |                     |
           |-- 否 --> END        |-- 是 --> tools(执行工具) -> agent(继续推理)
"""

import os
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode

# 加载环境变量
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

if not os.getenv("OPENAI_API_KEY"):
    print("错误：未找到 OPENAI_API_KEY，请检查根目录 .env 文件")
    exit(1)


# ============================================================
# 第 1 步：定义工具 (Tools)
# 使用 @tool 装饰器，LangGraph 会自动处理工具的调用和结果返回
# ============================================================
@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气信息"""
    # 模拟天气数据（实际项目中会调用天气 API）
    weather_data = {
        "北京": "晴天，25°C，湿度 40%",
        "上海": "多云，22°C，湿度 65%",
        "广州": "小雨，28°C，湿度 80%",
        "深圳": "阴天，27°C，湿度 70%",
    }
    return weather_data.get(city, f"暂无 {city} 的天气数据，仅支持：北京、上海、广州、深圳")


@tool
def calculator(expression: str) -> str:
    """计算数学表达式，例如: '2 + 3 * 4'"""
    try:
        # 仅允许安全的数学运算
        allowed_chars = set("0123456789+-*/.() ")
        if not all(c in allowed_chars for c in expression):
            return "错误：表达式包含不允许的字符"
        result = eval(expression)  # noqa: S307 - 已做输入过滤
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误：{e}"


# 工具列表
tools = [get_weather, calculator]


# ============================================================
# 第 2 步：初始化 LLM 并绑定工具
# bind_tools 让 LLM 知道有哪些工具可以调用
# ============================================================
llm = ChatOpenAI(
    model="qwen-plus",
    temperature=0,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
llm_with_tools = llm.bind_tools(tools)


# ============================================================
# 第 3 步：定义节点
# ============================================================
def agent(state: MessagesState) -> dict:
    """Agent 节点：调用 LLM 进行推理"""
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}


# 使用 LangGraph 预置的 ToolNode，自动处理工具调用
tool_node = ToolNode(tools)


# ============================================================
# 第 4 步：定义路由函数
# 检查 LLM 的输出是否包含工具调用请求
# ============================================================
def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
    """判断是否需要继续调用工具"""
    last_message = state["messages"][-1]
    # 如果 LLM 返回了工具调用请求，则路由到 tools 节点
    if last_message.tool_calls:
        return "tools"
    # 否则结束
    return "__end__"


# ============================================================
# 第 5 步：构建图
# ============================================================
graph_builder = StateGraph(MessagesState)

# 添加节点
graph_builder.add_node("agent", agent)
graph_builder.add_node("tools", tool_node)

# 添加边
graph_builder.add_edge(START, "agent")
graph_builder.add_conditional_edges("agent", should_continue)  # agent -> 条件路由
graph_builder.add_edge("tools", "agent")                       # tools -> agent（循环回去）

# 编译
graph = graph_builder.compile()


# ============================================================
# 第 6 步：运行
# ============================================================
if __name__ == "__main__":
    print("LangGraph 工具调用 Agent 已启动")
    print("可用工具: get_weather(查天气), calculator(计算器)")
    print("输入 'quit' 退出")
    print("-" * 40)

    system_msg = SystemMessage(
        content="你是一个智能助手，可以查询天气和做数学计算。如果用户的问题需要使用工具，请调用相应的工具。用中文回答。"
    )

    while True:
        user_input = input("\n你: ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            print("再见！")
            break
        if not user_input:
            continue

        from langchain_core.messages import HumanMessage

        messages = [system_msg, HumanMessage(content=user_input)]

        print("\nAgent 正在思考...")

        # 使用 stream 模式，可以看到每一步的执行过程
        for event in graph.stream({"messages": messages}):
            for node_name, node_output in event.items():
                if node_name == "agent":
                    msg = node_output["messages"][-1]
                    if msg.tool_calls:
                        for tc in msg.tool_calls:
                            print(f"  -> 调用工具: {tc['name']}({tc['args']})")
                    elif msg.content:
                        print(f"\n助手: {msg.content}")
                elif node_name == "tools":
                    for msg in node_output["messages"]:
                        print(f"  <- 工具返回: {msg.content}")
