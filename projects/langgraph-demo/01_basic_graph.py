"""
LangGraph 基础演示 - 纯图结构（不依赖 LLM）

核心概念：
- State: 图中流转的数据（用 TypedDict 定义）
- Node: 处理数据的函数
- Edge: 节点之间的连接关系
- Conditional Edge: 根据条件选择下一个节点

本示例模拟一个简单的文本处理管道：
  输入文本 -> 分类(classify) -> 根据类型路由 -> 处理(handle) -> 输出
"""

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END


# ============================================================
# 第 1 步：定义 State（图中流转的数据结构）
# ============================================================
class State(TypedDict):
    text: str          # 输入文本
    category: str      # 分类结果
    result: str        # 处理结果


# ============================================================
# 第 2 步：定义 Node（处理函数）
# 每个 node 接收当前 state，返回要更新的字段
# ============================================================
def classify(state: State) -> dict:
    """分类节点：根据文本内容判断类别"""
    text = state["text"]
    if "bug" in text.lower() or "错误" in text:
        category = "bug_report"
    elif "功能" in text or "feature" in text.lower():
        category = "feature_request"
    else:
        category = "general"
    print(f"  [classify] 文本分类为: {category}")
    return {"category": category}


def handle_bug(state: State) -> dict:
    """处理 bug 类型"""
    print("  [handle_bug] 进入 bug 处理流程")
    return {"result": f"[BUG] 已记录问题：'{state['text']}'，优先级：高"}


def handle_feature(state: State) -> dict:
    """处理功能请求类型"""
    print("  [handle_feature] 进入功能请求处理流程")
    return {"result": f"[FEATURE] 已记录需求：'{state['text']}'，进入评审队列"}


def handle_general(state: State) -> dict:
    """处理一般类型"""
    print("  [handle_general] 进入通用处理流程")
    return {"result": f"[GENERAL] 已收到消息：'{state['text']}'"}


# ============================================================
# 第 3 步：定义路由函数（决定 conditional edge 的走向）
# ============================================================
def route_by_category(state: State) -> Literal["handle_bug", "handle_feature", "handle_general"]:
    """根据分类结果路由到不同的处理节点"""
    category = state["category"]
    if category == "bug_report":
        return "handle_bug"
    elif category == "feature_request":
        return "handle_feature"
    else:
        return "handle_general"


# ============================================================
# 第 4 步：构建图
# ============================================================
graph_builder = StateGraph(State)

# 添加节点
graph_builder.add_node("classify", classify)
graph_builder.add_node("handle_bug", handle_bug)
graph_builder.add_node("handle_feature", handle_feature)
graph_builder.add_node("handle_general", handle_general)

# 添加边
graph_builder.add_edge(START, "classify")              # 入口 -> 分类
graph_builder.add_conditional_edges(                    # 分类 -> 条件路由
    "classify",
    route_by_category,
)
graph_builder.add_edge("handle_bug", END)              # 处理完 -> 结束
graph_builder.add_edge("handle_feature", END)
graph_builder.add_edge("handle_general", END)

# 编译图
graph = graph_builder.compile()


# ============================================================
# 第 5 步：运行
# ============================================================
if __name__ == "__main__":
    test_inputs = [
        "登录页面有一个 bug，点击后没有反应",
        "希望增加一个导出 PDF 的功能",
        "你好，请问营业时间是几点？",
    ]

    for text in test_inputs:
        print(f"\n{'='*50}")
        print(f"输入: {text}")
        print("-" * 50)
        result = graph.invoke({"text": text})
        print(f"输出: {result['result']}")
