import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

# 1. 加载环境变量 (从根目录的共享 .env 文件中读取 API Key)
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

# 检查 API Key 是否存在
if not os.getenv("OPENAI_API_KEY"):
    print("❌ 错误：未找到 OPENAI_API_KEY。请检查根目录的 .env 文件。")
    exit(1)

# 2. 初始化大模型
llm = ChatOpenAI(
    model="qwen-plus",
    temperature=0.7,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 3. 定义系统提示词 (赋予智能体角色)
system_prompt = """
你是一位拥有 20 年经验的风险投资人和商业战略顾问。
你的任务是帮助用户分析他们的创业想法，并生成一份简明扼要的商业模式分析报告。

分析必须包含以下五个维度：
1. 【核心价值】：一句话概括解决了什么痛点。
2. 【目标用户】：谁会为此买单？
3. 【收入模式】：怎么赚钱？
4. 【竞争优势】：为什么是你而不是别人？
5. 【潜在风险】：最大的挑战是什么？

请用专业、鼓励但客观的语气回答。如果用户的想法不清晰，请先追问细节，不要急于生成报告。
"""

# 4. 创建提示词模板
prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}")
])

# 5. 构建链 (Chain)
chain = prompt | llm | StrOutputParser()

# 6. 主程序循环
print("🤖 商业模式分析智能体已启动！")
print("💡 请输入你的创业想法（输入 'quit' 退出）：\n")

while True:
    user_input = input("👤 你: ")
    
    if user_input.lower() in ['quit', 'exit', 'q']:
        print("👋 再见！祝你的创业项目成功！")
        break
    
    if not user_input.strip():
        continue
        
    print("\n🤖 智能体正在思考...\n")
    
    try:
        # 调用模型
        response = chain.invoke({"input": user_input})
        print(f"📊 分析报告:\n{response}\n")
        print("-" * 30)
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        print("提示：请检查网络连接或 API Key 是否正确。")
