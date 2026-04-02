"""
商业模式画布（BMC）多智能体改进系统

系统目标：
- 输入：用户用自然语言描述的商业想法
- 输出：经过多智能体分析、验证、改进的完整BMC报告

核心逻辑：
- 分析师（分解）-> 策略师（改进）-> 验证师（验证）-> 人工审核 -> 综合师（输出）
- 支持多轮迭代优化（人工反馈循环）

图结构：
  START -> analyst(分析师) -> strategist(策略师) -> validator(验证师)
                                                              |
                                                              v
                                                        human_review(人工审核)
                                                              |
                              ┌───────────────────────────────┘
                              |
                              v
                      [user_approved?]
                        /          \
                      Yes           No
                       |             |
                       |    [iteration < max?]
                       |        /        \
                       |      Yes         No
                       |       |           |
                       v       v           v
                 synthesizer <------------ (forced end)
                       |
                       v
                  output(保存文件) -> END
"""

import os
import json
import re
import time
from pathlib import Path
from typing import Literal
from datetime import datetime
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END

# 加载环境变量
root_dir = Path(__file__).resolve().parent.parent.parent
load_dotenv(root_dir / ".env")

# 文件路径配置
PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "input.txt"
REVIEW_FILE = PROJECT_DIR / "review.txt"

if not os.getenv("OPENAI_API_KEY"):
    print("错误：未找到 OPENAI_API_KEY，请检查根目录 .env 文件")
    exit(1)


# ============================================================
# 第 1 步：定义状态 (BMCState)
# ============================================================
class BMCState(BaseModel):
    """商业模式画布改进系统的状态定义"""

    # 用户输入
    user_input: str = Field(default="", description="用户输入的商业想法描述")

    # BMC 9大板块（由分析师填充）
    key_partners: str = Field(default="", description="关键合作伙伴")
    key_activities: str = Field(default="", description="关键活动")
    key_resources: str = Field(default="", description="关键资源")
    value_propositions: str = Field(default="", description="价值主张")
    customer_relationships: str = Field(default="", description="客户关系")
    channels: str = Field(default="", description="渠道通路")
    customer_segments: str = Field(default="", description="客户细分")
    cost_structure: str = Field(default="", description="成本结构")
    revenue_streams: str = Field(default="", description="收入来源")

    # 策略与验证
    improvement_proposals: str = Field(default="", description="策略师输出的改进建议")
    validation_report: str = Field(default="", description="验证师输出的一致性报告")
    is_consistent: bool = Field(default=False, description="验证是否通过")

    # 最终输出
    final_report: str = Field(default="", description="综合师输出的最终报告")
    output_file_path: str = Field(default="", description="保存的Markdown文件路径")

    # 迭代控制
    iteration_count: int = Field(default=0, description="当前迭代次数")
    max_iterations: int = Field(default=3, description="最大迭代次数")
    user_feedback: str = Field(default="", description="用户反馈意见")
    is_approved: bool = Field(default=False, description="是否通过审核")


# ============================================================
# 第 2 步：初始化 LLM
# ============================================================
llm = ChatOpenAI(
    model="qwen3.5-plus",
    temperature=0.7,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


# ============================================================
# 第 3 步：定义节点函数
# ============================================================

def analyst_node(state: BMCState) -> dict:
    """
    分析师 - 将用户文本分解为BMC九大板块

    输入：用户的商业想法描述
    任务：从非结构化文本中提取关键信息，映射到BMC九宫格
    输出：填充完整的9个BMC板块
    """
    print("\n" + "=" * 60)
    print("📊 分析师正在分解您的商业模式...")
    print("=" * 60)

    system_prompt = """你是一位资深的商业模式分析师，擅长从非结构化的商业描述中提取关键信息。

你的任务是将用户提供的商业想法描述分解为商业模式画布（BMC）的9个核心板块。

BMC九大板块定义：
1. 【关键合作伙伴】：供应商、合作伙伴、战略联盟等外部协作方
2. 【关键活动】：创造价值的核心活动（生产、问题解决、平台运营等）
3. 【关键资源】：实体资源、知识产权、人力资源、金融资源
4. 【价值主张】：为客户创造的价值、解决的问题、满足的需求
5. 【客户关系】：与客户建立和维护关系的方式（自助服务、个人助理、社区等）
6. 【渠道通路】：如何触达客户、传递价值主张的渠道
7. 【客户细分】：目标客户群体及其特征
8. 【成本结构】：运营模式的主要成本构成
9. 【收入来源】：客户支付的方式和收入来源

输出要求：
- 对每个板块提供清晰、具体的内容
- 如果用户描述中未提及某板块，标注"未明确提及"并提供合理的推断建议
- 保持客观，不要添加用户未暗示的内容

请严格按照以下JSON格式输出（不要包含其他文字）：
{
  "key_partners": "...",
  "key_activities": "...",
  "key_resources": "...",
  "value_propositions": "...",
  "customer_relationships": "...",
  "channels": "...",
  "customer_segments": "...",
  "cost_structure": "...",
  "revenue_streams": "..."
}"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"请分析以下商业想法并分解为BMC九大板块：\n\n{state.user_input}")
    ]

    response = llm.invoke(messages)
    content = response.content

    # 解析JSON
    bmc_data = {}
    try:
        # 尝试提取JSON块
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            bmc_data = json.loads(json_match.group())
        else:
            bmc_data = json.loads(content)
    except json.JSONDecodeError:
        print("⚠️ JSON解析失败，使用正则提取...")
        # 正则提取各个字段
        patterns = {
            "key_partners": r'"key_partners"\s*:\s*"([^"]*)"',
            "key_activities": r'"key_activities"\s*:\s*"([^"]*)"',
            "key_resources": r'"key_resources"\s*:\s*"([^"]*)"',
            "value_propositions": r'"value_propositions"\s*:\s*"([^"]*)"',
            "customer_relationships": r'"customer_relationships"\s*:\s*"([^"]*)"',
            "channels": r'"channels"\s*:\s*"([^"]*)"',
            "customer_segments": r'"customer_segments"\s*:\s*"([^"]*)"',
            "cost_structure": r'"cost_structure"\s*:\s*"([^"]*)"',
            "revenue_streams": r'"revenue_streams"\s*:\s*"([^"]*)"',
        }
        for key, pattern in patterns.items():
            match = re.search(pattern, content)
            if match:
                bmc_data[key] = match.group(1)

    # 打印提取结果
    print("\n📋 BMC九宫格提取结果：")
    print("-" * 40)
    print(f"🤝 关键合作伙伴：{bmc_data.get('key_partners', '未提取')}")
    print(f"⚙️  关键活动：{bmc_data.get('key_activities', '未提取')}")
    print(f"📦 关键资源：{bmc_data.get('key_resources', '未提取')}")
    print(f"💡 价值主张：{bmc_data.get('value_propositions', '未提取')}")
    print(f"🤝 客户关系：{bmc_data.get('customer_relationships', '未提取')}")
    print(f"📢 渠道通路：{bmc_data.get('channels', '未提取')}")
    print(f"👥 客户细分：{bmc_data.get('customer_segments', '未提取')}")
    print(f"💰 成本结构：{bmc_data.get('cost_structure', '未提取')}")
    print(f"💵 收入来源：{bmc_data.get('revenue_streams', '未提取')}")

    return {
        "key_partners": bmc_data.get("key_partners", ""),
        "key_activities": bmc_data.get("key_activities", ""),
        "key_resources": bmc_data.get("key_resources", ""),
        "value_propositions": bmc_data.get("value_propositions", ""),
        "customer_relationships": bmc_data.get("customer_relationships", ""),
        "channels": bmc_data.get("channels", ""),
        "customer_segments": bmc_data.get("customer_segments", ""),
        "cost_structure": bmc_data.get("cost_structure", ""),
        "revenue_streams": bmc_data.get("revenue_streams", ""),
    }


def strategist_node(state: BMCState) -> dict:
    """
    策略师 - 分析弱点并提出改进建议

    输入：BMC九大板块 + 用户反馈（如果有）
    任务：识别各板块的弱点、遗漏和改进机会
    输出：改进建议报告
    """
    print("\n" + "=" * 60)
    print("💡 策略师正在分析改进方案...")
    print("=" * 60)

    iteration_info = f"\n当前是第 {state.iteration_count + 1} 轮迭代。" if state.iteration_count > 0 else ""
    feedback_info = f"\n\n用户反馈意见：{state.user_feedback}" if state.user_feedback else ""

    system_prompt = f"""你是一位战略咨询专家，擅长识别商业模式的弱点并提出改进建议。

你的任务是分析每个BMC板块，找出潜在的弱点、遗漏和改进机会。

分析框架：
1. 完整性检查：每个板块是否充分定义？
2. 竞争优势分析：差异化是否明显？
3. 可行性评估：资源与活动是否匹配？
4. 扩展建议：有哪些创新思路可以增强该板块？

输出要求：
- 对每个板块分别给出"现状分析"和"改进建议"
- 改进建议应具体、可操作
- 标注优先级（高/中/低）

输出格式示例：
## 关键合作伙伴
**现状分析**：...
**改进建议**：...
**优先级**：高/中/低

（对每个板块重复此格式）
{iteration_info}{feedback_info}"""

    bmc_summary = f"""
当前BMC分析：
- 关键合作伙伴：{state.key_partners}
- 关键活动：{state.key_activities}
- 关键资源：{state.key_resources}
- 价值主张：{state.value_propositions}
- 客户关系：{state.customer_relationships}
- 渠道通路：{state.channels}
- 客户细分：{state.customer_segments}
- 成本结构：{state.cost_structure}
- 收入来源：{state.revenue_streams}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"请分析以下BMC并提出改进建议：{bmc_summary}")
    ]

    response = llm.invoke(messages)
    proposals = response.content

    print(f"\n📝 改进建议：\n{proposals[:500]}...")

    return {
        "improvement_proposals": proposals,
        "iteration_count": state.iteration_count + 1
    }


def validator_node(state: BMCState) -> dict:
    """
    验证师 - 跨板块一致性检查

    输入：BMC九大板块 + 改进建议
    任务：检查各板块之间的逻辑一致性
    输出：一致性验证报告
    """
    print("\n" + "=" * 60)
    print("🔍 验证师正在进行一致性检查...")
    print("=" * 60)

    system_prompt = """你是一位严谨的商业模式验证专家，负责检查BMC各板块之间的逻辑一致性。

你的任务是识别以下类型的问题：

1. **渠道-客户匹配性**：
   渠道通路是否能有效触达目标客户细分？

2. **资源-活动支撑性**：
   关键资源是否足以支撑关键活动？

3. **价值主张-客户需求匹配**：
   价值主张是否解决了客户细分的真实痛点？

4. **成本-收入合理性**：
   成本结构与收入来源是否成比例？

5. **合作伙伴-活动一致性**：
   关键合作伙伴是否支持关键活动的执行？

输出要求：
- 列出所有发现的问题（冲突或空白）
- 每个问题需说明涉及的两个板块及具体不一致之处
- 给出修复建议

输出格式：
【一致性检查结果】：通过 / 存在问题

【发现的问题】
1. ...（说明问题类型、涉及板块、具体不一致处）
2. ...

【修复建议】
1. ...
2. ..."""

    bmc_summary = f"""
BMC内容：
- 关键合作伙伴：{state.key_partners}
- 关键活动：{state.key_activities}
- 关键资源：{state.key_resources}
- 价值主张：{state.value_propositions}
- 客户关系：{state.customer_relationships}
- 渠道通路：{state.channels}
- 客户细分：{state.customer_segments}
- 成本结构：{state.cost_structure}
- 收入来源：{state.revenue_streams}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"请验证以下BMC的一致性：{bmc_summary}")
    ]

    response = llm.invoke(messages)
    report = response.content

    # 判断是否通过验证
    is_consistent = "一致性检查结果】：通过" in report or "一致性检查结果:通过" in report

    print(f"\n📋 验证结果：{'✅ 通过' if is_consistent else '⚠️ 存在问题'}")
    print(f"\n{report[:500]}...")

    return {
        "validation_report": report,
        "is_consistent": is_consistent
    }


def write_review_file(state: BMCState) -> None:
    """
    将审核内容写入review.txt文件
    """
    review_content = f"""# 商业模式画布分析报告 - 人工审核

> 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
> 迭代次数：{state.iteration_count}/{state.max_iterations}
> 验证状态：{'✅ 通过' if state.is_consistent else '⚠️ 存在问题'}

---

## 📋 BMC九宫格

| 关键合作伙伴 | 关键活动 | 价值主张 |
|-------------|---------|---------|
| {state.key_partners} | {state.key_activities} | {state.value_propositions} |

| 关键资源 | 客户关系 | 渠道通路 |
|---------|---------|---------|
| {state.key_resources} | {state.customer_relationships} | {state.channels} |

| 成本结构 | 收入来源 | 客户细分 |
|---------|---------|---------|
| {state.cost_structure} | {state.revenue_streams} | {state.customer_segments} |

---

## 📝 改进建议

{state.improvement_proposals}

---

## 🔍 一致性验证报告

{state.validation_report}

---

## 审核说明

请在下方输入您的审核意见：

- 如果满意，请在"审核结果"处填写"通过"
- 如果需要修改，请在"修改意见"处填写具体建议

【审核结果】：（请填写"通过"或"修改"）

【修改意见】：
（如有修改需求，请在此处详细描述）

---
*保存此文件后，系统将自动读取您的审核意见*
"""
    with open(REVIEW_FILE, "w", encoding="utf-8") as f:
        f.write(review_content)


def read_review_feedback() -> tuple[bool, str]:
    """
    从review.txt读取用户反馈
    
    Returns:
        tuple[bool, str]: (是否通过, 修改意见)
    """
    try:
        with open(REVIEW_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 提取审核结果
        is_approved = False
        feedback = ""
        
        # 查找审核结果
        import re
        result_match = re.search(r'【审核结果】[：:]\s*(.+?)(?:\n|$)', content)
        if result_match:
            result = result_match.group(1).strip()
            is_approved = result in ["通过", "pass", "yes", "y", "✅"]
        
        # 查找修改意见
        feedback_match = re.search(r'【修改意见】[：:]\s*\n(.+?)(?:\n---|\Z)', content, re.DOTALL)
        if feedback_match:
            feedback = feedback_match.group(1).strip()
            # 移除占位符文本
            if "如有修改需求" in feedback or "请在此处" in feedback:
                feedback = ""
        
        return is_approved, feedback
        
    except Exception as e:
        print(f"⚠️ 读取审核文件失败: {e}")
        return False, ""


def human_review_node(state: BMCState) -> dict:
    """
    人工审核 - 将结果写入review.txt并等待用户审核
    """
    print("\n" + "=" * 60)
    print("📊 商业模式画布分析报告")
    print("=" * 60)
    print(f"迭代次数：{state.iteration_count}/{state.max_iterations}")

    # 打印BMC表格
    print("\n┌" + "─" * 28 + "┬" + "─" * 28 + "┬" + "─" * 28 + "┐")
    print(f"│ {'关键合作伙伴':^24} │ {'关键活动':^24} │ {'价值主张':^24} │")
    print("├" + "─" * 28 + "┼" + "─" * 28 + "┼" + "─" * 28 + "┤")
    print(f"│ {state.key_partners[:24]:^24} │ {state.key_activities[:24]:^24} │ {state.value_propositions[:24]:^24} │")
    print("├" + "─" * 28 + "┼" + "─" * 28 + "┼" + "─" * 28 + "┤")
    print(f"│ {'关键资源':^24} │ {'客户关系':^24} │ {'渠道通路':^24} │")
    print("├" + "─" * 28 + "┼" + "─" * 28 + "┼" + "─" * 28 + "┤")
    print(f"│ {state.key_resources[:24]:^24} │ {state.customer_relationships[:24]:^24} │ {state.channels[:24]:^24} │")
    print("├" + "─" * 28 + "┼" + "─" * 28 + "┼" + "─" * 28 + "┤")
    print(f"│ {'成本结构':^24} │ {'收入来源':^24} │ {'客户细分':^24} │")
    print("├" + "─" * 28 + "┼" + "─" * 28 + "┼" + "─" * 28 + "┤")
    print(f"│ {state.cost_structure[:24]:^24} │ {state.revenue_streams[:24]:^24} │ {state.customer_segments[:24]:^24} │")
    print("└" + "─" * 28 + "┴" + "─" * 28 + "┴" + "─" * 28 + "┘")

    # 打印改进建议摘要
    print("\n" + "-" * 60)
    print("📝 改进建议摘要：")
    print("-" * 60)
    print(state.improvement_proposals[:800] + "..." if len(state.improvement_proposals) > 800 else state.improvement_proposals)

    # 打印验证结果
    print("\n" + "-" * 60)
    print(f"🔍 一致性验证：{'✅ 通过' if state.is_consistent else '⚠️ 存在问题'}")
    print("-" * 60)

    # 写入审核文件
    write_review_file(state)
    print(f"\n📄 审核报告已写入：{REVIEW_FILE}")
    
    # 提供两种审核模式
    print("\n审核模式：")
    print("  [1] 文件审核 - 在 review.txt 中填写意见后继续")
    print("  [2] 控制台审核 - 直接在此输入")
    print("  [q] 退出系统")

    mode = input("\n请选择审核模式：").strip().lower()

    if mode == 'q':
        print("👋 退出系统，再见！")
        exit(0)
    elif mode == '2':
        # 控制台审核模式
        print("\n您的选择：")
        print("  [y] 满意，生成最终报告")
        print("  [r] 需要修改，请输入修改意见")

        decision = input("\n请输入选择：").strip().lower()

        if decision == 'y':
            return {"is_approved": True, "user_feedback": ""}
        else:
            feedback = input("请输入您的修改意见：").strip()
            return {"is_approved": False, "user_feedback": feedback}
    else:
        # 文件审核模式
        print("\n⏳ 请在 review.txt 中填写审核意见，保存后按回车键继续...")
        print(f"   文件路径：{REVIEW_FILE}")
        input("\n按回车键继续...")
        
        # 读取审核结果
        is_approved, feedback = read_review_feedback()
        
        print(f"\n📋 审核结果：{'✅ 通过' if is_approved else '⚠️ 需要修改'}")
        if feedback:
            print(f"📝 修改意见：{feedback}")
        
        return {"is_approved": is_approved, "user_feedback": feedback}


def synthesizer_node(state: BMCState) -> dict:
    """
    综合师 - 生成最终集成报告
    """
    print("\n" + "=" * 60)
    print("📝 综合师正在生成最终报告...")
    print("=" * 60)

    system_prompt = """你是一位专业的商业文档撰写专家。

你的任务是将分析师的BMC分解、策略师的改进建议、验证师的一致性报告整合成一份完整的商业模式画布改进报告。

报告必须包含以下部分：
1. 执行摘要（2-3段概述商业模式核心要点）
2. 原始BMC分析（9个板块的详细内容）
3. 改进建议汇总（按板块整理）
4. 一致性问题及修复方案
5. 最终优化后的BMC（整合改进后的版本）
6. 行动建议清单（短期、中期、长期）

格式要求：
- 使用Markdown格式
- 包含表格展示BMC
- 语言专业但易读
- 突出关键改进点"""

    bmc_content = f"""
原始用户输入：{state.user_input}

BMC九大板块：
- 关键合作伙伴：{state.key_partners}
- 关键活动：{state.key_activities}
- 关键资源：{state.key_resources}
- 价值主张：{state.value_propositions}
- 客户关系：{state.customer_relationships}
- 渠道通路：{state.channels}
- 客户细分：{state.customer_segments}
- 成本结构：{state.cost_structure}
- 收入来源：{state.revenue_streams}

改进建议：
{state.improvement_proposals}

一致性验证报告：
{state.validation_report}

迭代次数：{state.iteration_count}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"请生成完整的BMC改进报告：{bmc_content}")
    ]

    response = llm.invoke(messages)
    final_report = response.content

    print(f"\n✅ 报告生成完成（{len(final_report)} 字符）")

    return {"final_report": final_report}


def output_node(state: BMCState) -> dict:
    """
    输出节点 - 保存Markdown文件
    """
    print("\n" + "=" * 60)
    print("📄 正在保存报告...")
    print("=" * 60)

    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"bmc_report_{timestamp}.md"
    file_path = Path(__file__).resolve().parent / filename

    # 添加元信息
    full_report = f"""# 商业模式画布改进报告

> 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
> 迭代次数：{state.iteration_count}
> 验证状态：{'✅ 通过' if state.is_consistent else '⚠️ 存在问题'}

---

{state.final_report}

---

*本报告由 BMC 智能改进系统自动生成*
"""

    # 保存文件
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(full_report)

    print(f"✅ 报告已保存至：{file_path}")

    return {"output_file_path": str(file_path)}


# ============================================================
# 第 4 步：定义路由函数
# ============================================================
def route_after_review(state: BMCState) -> Literal["strategist", "synthesizer"]:
    """
    人工审核后的路由决策：
    - 用户满意 -> synthesizer（生成最终报告）
    - 用户不满意且未超过迭代限制 -> strategist（重新改进）
    - 用户不满意但已达到迭代限制 -> synthesizer（强制结束）
    """
    if state.is_approved:
        return "synthesizer"

    if state.iteration_count < state.max_iterations:
        print(f"\n🔄 用户要求修改，开始第 {state.iteration_count + 1} 轮迭代...")
        return "strategist"
    else:
        print(f"\n⚠️ 已达到最大迭代次数 ({state.max_iterations})，将基于当前状态生成最终报告")
        return "synthesizer"


# ============================================================
# 第 5 步：构建并编译图
# ============================================================
def build_graph() -> StateGraph:
    """构建BMC改进系统的图"""
    graph_builder = StateGraph(BMCState)

    # 添加节点
    graph_builder.add_node("analyst", analyst_node)
    graph_builder.add_node("strategist", strategist_node)
    graph_builder.add_node("validator", validator_node)
    graph_builder.add_node("human_review", human_review_node)
    graph_builder.add_node("synthesizer", synthesizer_node)
    graph_builder.add_node("output", output_node)

    # 添加边
    graph_builder.add_edge(START, "analyst")
    graph_builder.add_edge("analyst", "strategist")
    graph_builder.add_edge("strategist", "validator")
    graph_builder.add_edge("validator", "human_review")
    graph_builder.add_conditional_edges("human_review", route_after_review)
    graph_builder.add_edge("synthesizer", "output")
    graph_builder.add_edge("output", END)

    return graph_builder.compile()


# 编译图
graph = build_graph()


# ============================================================
# 第 6 步：运行入口
# ============================================================
def run():
    """运行BMC改进系统"""
    print("\n" + "=" * 60)
    print("📊 商业模式画布（BMC）智能改进系统")
    print("=" * 60)
    print("\n本系统采用四个专家代理协作：")
    print("  1. 📊 分析师：将您的描述分解为BMC九大板块")
    print("  2. 💡 策略师：分析弱点并提改进建议")
    print("  3. 🔍 验证师：检查各板块的逻辑一致性")
    print("  4. 📝 综合师：生成完整的改进报告")
    print("\n输入模式：")
    print(f"  [1] 文件输入 - 从 input.txt 读取")
    print("  [2] 控制台输入 - 直接输入商业想法")
    print("\n输入 'quit' 退出")
    print("-" * 60)

    while True:
        mode = input("\n请选择输入模式 (1/2)：").strip().lower()

        if mode in ("quit", "exit", "q"):
            print("👋 再见！")
            break

        user_input = ""

        if mode == "1":
            # 文件输入模式
            print(f"\n📄 从 input.txt 读取输入...")
            try:
                with open(INPUT_FILE, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # 提取实际输入内容（移除说明文字）
                # 查找用户实际输入的位置
                if "[在此处输入您的商业想法]" in content:
                    # 如果占位符还在，提示用户
                    print("⚠️ 请先在 input.txt 中输入您的商业想法，保存后重试")
                    print(f"   文件路径：{INPUT_FILE}")
                    continue
                
                # 移除说明部分，提取实际内容
                lines = content.split('\n')
                actual_input = []
                in_input = False
                for line in lines:
                    if line.strip() == "---":
                        in_input = True
                        continue
                    if in_input:
                        actual_input.append(line)
                
                if actual_input:
                    user_input = '\n'.join(actual_input).strip()
                else:
                    # 如果没有分隔符，使用全部内容
                    user_input = content.strip()
                
                if not user_input:
                    print("⚠️ input.txt 文件为空，请输入您的商业想法")
                    continue
                    
                print(f"\n📝 已读取内容：\n{user_input[:200]}..." if len(user_input) > 200 else f"\n📝 已读取内容：\n{user_input}")
                
            except FileNotFoundError:
                print(f"⚠️ 未找到 input.txt 文件：{INPUT_FILE}")
                print("   请确保文件存在后重试")
                continue
            except Exception as e:
                print(f"⚠️ 读取文件失败: {e}")
                continue
                
        elif mode == "2":
            # 控制台输入模式
            print("\n请描述您的商业想法：")
            user_input = input("👤 ").strip()
            
            if user_input.lower() in ("quit", "exit", "q"):
                print("👋 再见！")
                break
            
            if not user_input:
                print("⚠️ 请输入有效的商业想法描述")
                continue
        else:
            print("⚠️ 无效的选择，请输入 1 或 2")
            continue

        print("\n" + "-" * 60)
        print("开始分析...")

        # 初始化状态
        initial_state = BMCState(user_input=user_input)

        # 运行图
        final_state = graph.invoke(initial_state)

        # 输出最终结果
        print("\n" + "=" * 60)
        print("🎉 分析完成！")
        print("=" * 60)
        print(f"\n📄 报告已保存至：{final_state['output_file_path']}")
        print(f"迭代次数：{final_state['iteration_count']}")

        # 询问是否继续
        print("\n" + "-" * 60)
        user_choice = input("\n是否继续分析新的商业想法？(输入 'quit' 退出，其他任意键继续)：")
        if user_choice.lower() in ("quit", "exit", "q"):
            print("👋 再见！")
            break


if __name__ == "__main__":
    run()
