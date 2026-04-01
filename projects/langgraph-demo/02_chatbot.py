"""
LangGraph 聊天机器人演示 - 接入 LLM + 消息状态管理

核心概念：
- MessagesState: LangGraph 内置的消息状态，自动追加消息列表
- 使用 LLM 作为节点逻辑
- 循环交互：用户输入 -> LLM 回复 -> 用户输入 ...

本示例创建一个可以多轮对话的聊天机器人。
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END, MessagesState

# 加载环境变量
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

if not os.getenv("OPENAI_API_KEY"):
    print("错误：未找到 OPENAI_API_KEY，请检查根目录 .env 文件")
    exit(1)


# ============================================================
# 第 1 步：初始化 LLM
# ============================================================
llm = ChatOpenAI(
    model="qwen-plus",
    temperature=0.7,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


# ============================================================
# 第 2 步：定义节点函数
# MessagesState 内置了 messages 字段，类型是消息列表
# 返回 {"messages": [new_msg]} 会自动追加到列表中
# ============================================================
def chatbot(state: MessagesState) -> dict:
    """调用 LLM 生成回复"""
    response = llm.invoke(state["messages"])
    return {"messages": [response]}


# ============================================================
# 第 3 步：构建图
# ============================================================
graph_builder = StateGraph(MessagesState)

graph_builder.add_node("chatbot", chatbot)

graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("chatbot", END)

graph = graph_builder.compile()


# ============================================================
# 第 4 步：交互式运行
# ============================================================
if __name__ == "__main__":
    from langchain_core.messages import HumanMessage, SystemMessage

    print("LangGraph 聊天机器人已启动（输入 'quit' 退出）")
    print("-" * 40)

    # 维护对话历史
    message_history = [
        SystemMessage(content="你是一个友善的助手，用简洁的中文回答问题。")
    ]

    while True:
        user_input = input("\n你: ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            print("再见！")
            break
        if not user_input:
            continue

        message_history.append(HumanMessage(content=user_input))

        # 调用图
        result = graph.invoke({"messages": message_history})

        # 获取最新的 AI 回复
        ai_message = result["messages"][-1]
        print(f"\n助手: {ai_message.content}")

        # 更新历史（用图返回的完整消息列表）
        message_history = result["messages"]
