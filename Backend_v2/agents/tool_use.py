"""
Tool Use Agent — 基于 LangChain MCP Adapter + LangGraph ReAct 循环
LLM 通过 MCP 协议自主选择工具并执行，支持多步推理和意图模糊处理
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, Any

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langgraph.prebuilt import create_react_agent

from core.config import settings
from core.logger import get_logger

logger = get_logger(service="tool_use")

# 最大工具调用轮数，防止 LLM 无限循环
MAX_TOOL_ITERATIONS = 5

# ── 系统提示词模板 ────────────────────────────────────────────────────

SYSTEM_PROMPT_TEMPLATE = """你是 MYAI Hub 智能助手，一个多功能的 AI 效率工作台。
今天的日期是：{current_date}（{weekday}）

你拥有以下工具，可以根据用户问题灵活组合使用：

- search_news：查询每日资讯数据库，适合查询行业动态、物流政策、市场资讯等。需要提供 keywords 和日期范围（YYYY-MM-DD 格式）。
- search_knowledge_base：向量检索知识库文档，适合技术问题、专业知识、政策文档查找。
- google_search：联网搜索 Google，获取实时互联网信息。适合查询最新新闻、实时动态、网上资料。
- analyze_data：调用数据分析平台，适合查询销售数据、商品分析、业务报表等。

使用原则：
1. 根据用户问题自主选择最合适的工具，可以组合多个工具获取更全面的信息
2. 如果某个工具返回的信息不够完整，可以尝试用其他工具补充，但不要重复调用相同的工具
3. 综合所有收集到的信息，给出结构清晰、有理有据的回答
4. 用简洁专业的中文回答
5. 对于简单闲聊或问候，不需要调用工具，直接回答即可"""

WEEKDAY_MAP = {0: "周一", 1: "周二", 2: "周三", 3: "周四", 4: "周五", 5: "周六", 6: "周日"}


def _get_system_prompt() -> str:
    """生成包含当前日期的系统提示词。"""
    now = datetime.now()
    return SYSTEM_PROMPT_TEMPLATE.format(
        current_date=now.strftime("%Y-%m-%d"),
        weekday=WEEKDAY_MAP[now.weekday()],
    )


# ── MCP Client / LLM / Agent 单例 ────────────────────────────────────

_mcp_client: MultiServerMCPClient | None = None
_mcp_tools: list | None = None
_llm: ChatOpenAI | None = None
_agent = None
_agent_date: str = ""  # 记录 agent 创建时的日期，过期重建


def _get_llm() -> ChatOpenAI:
    """获取 DeepSeek LLM 实例（单例）。"""
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            base_url=settings.DEEPSEEK_BASE_URL,
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.DEEPSEEK_MODEL,
            temperature=0.3,
        )
    return _llm


async def _get_mcp_tools() -> list:
    """获取 MCP 工具列表（单例，首次调用时连接 MCP Server）。"""
    global _mcp_client, _mcp_tools
    if _mcp_tools is not None:
        return _mcp_tools

    try:
        _mcp_client = MultiServerMCPClient({
            "myai": {
                "transport": "sse",
                "url": f"{settings.MCP_SERVER_URL}/sse",
            }
        })
        _mcp_tools = await _mcp_client.get_tools()
        logger.info(f"MCP connected, discovered {len(_mcp_tools)} tools")
    except Exception as e:
        logger.error(f"MCP connection failed: {e}")
        _mcp_tools = []

    return _mcp_tools


def _build_agent(tools: list):
    """构建 ReAct Agent。每次日期变更时重建（避免缓存过期日期的 prompt）。"""
    global _agent, _agent_date
    today = datetime.now().strftime("%Y-%m-%d")
    if _agent is None or _agent_date != today:
        _agent = create_react_agent(
            model=_get_llm(),
            tools=tools,
            prompt=_get_system_prompt(),
        )
        _agent_date = today
    return _agent


# ── 事件推送辅助 ───────────────────────────────────────────────────────

async def _emit(queue: asyncio.Queue | None, event: dict):
    """向事件队列推送事件，队列不存在时静默跳过。"""
    if queue is not None:
        await queue.put(event)


def _parse_mcp_content(content) -> str:
    """解析 MCP 工具返回的内容格式。
    
    MCP 返回格式可能是：
    - 字符串: "直接文本"
    - JSON 字符串: '[{"type": "text", "text": "..."}]'
    - 列表: [{"type": "text", "text": "..."}]
    """
    if not content:
        return ""

    text = content if isinstance(content, str) else str(content)
    text = text.strip()

    # 尝试解析 JSON 数组格式 [{"type": "text", "text": "..."}]
    if text.startswith("["):
        try:
            blocks = json.loads(text)
            if isinstance(blocks, list):
                parts = []
                for block in blocks:
                    if isinstance(block, dict) and "text" in block:
                        parts.append(block["text"])
                    else:
                        parts.append(str(block))
                return "\n".join(parts)
        except (json.JSONDecodeError, TypeError):
            pass

    return text


def _summarize_result(result_text: str, max_len: int = 120) -> str:
    """解析 MCP 返回格式并截取摘要。"""
    text = _parse_mcp_content(result_text)
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


# ── 核心节点 ───────────────────────────────────────────────────────────

async def tool_use_node(state: Dict) -> Dict:
    """
    Tool Use 节点：LLM 通过 MCP 协议自主选择工具 → 执行 → 循环直到给出最终答案。

    使用 LangGraph 的 create_react_agent 实现 ReAct 循环，
    通过 astream_events 实时推送工具调用事件到 SSE。

    参数:
        state: 当前全局状态字典
    返回:
        更新后的状态字典
    """
    queue: asyncio.Queue | None = state.get("event_queue")

    # 获取 MCP 工具
    tools = await _get_mcp_tools()

    # 工具追踪列表
    tool_calls: list[dict] = []

    # 构建用户消息
    user_messages = []
    for msg in state["messages"]:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            user_messages.append(HumanMessage(content=content))
        elif role == "assistant":
            user_messages.append(AIMessage(content=content))

    if not user_messages:
        state["response"] = "抱歉，未收到有效消息。"
        state["intent"] = "error"
        state["tool_calls"] = tool_calls
        await _emit(queue, {"type": "done"})
        return state

    # 无工具可用 → 直接 LLM 回答
    if not tools:
        logger.warning("No MCP tools available, falling back to direct LLM response")
        try:
            llm = _get_llm()
            response = await llm.ainvoke(
                [SystemMessage(content=_get_system_prompt())] + user_messages
            )
            state["response"] = response.content or "抱歉，未能生成回复。"
        except Exception as e:
            logger.error(f"LLM fallback error: {e}")
            state["response"] = f"AI 调用出错：{str(e)}"
        state["intent"] = "tool_use"
        state["tool_calls"] = tool_calls
        await _emit(queue, {"type": "done"})
        return state

    # 构建 ReAct Agent 并执行，通过 astream 实时获取状态快照
    agent = _build_agent(tools)
    round_num = 0
    last_state = None
    processed_index = 0  # 已处理到第几条消息，避免重复处理累积消息

    # recursion_limit: 每轮工具调用 = LLM调用 + 工具执行 = 2步
    # MAX_TOOL_ITERATIONS 轮 + 最终回复 = MAX * 2 + 1，加 buffer 到 +5
    recursion_limit = MAX_TOOL_ITERATIONS * 2 + 5

    try:
        async for chunk in agent.astream(
            {"messages": user_messages},
            stream_mode="values",
            config={"recursion_limit": recursion_limit},
        ):
            last_state = chunk
            all_messages = chunk.get("messages", []) if isinstance(chunk, dict) else []

            # 只处理新增的消息（跳过已处理的累积部分）
            new_messages = all_messages[processed_index:]
            processed_index = len(all_messages)

            for msg in new_messages:
                # AIMessage 带 tool_calls → 工具调用开始
                if isinstance(msg, AIMessage) and msg.tool_calls:
                    for tc in msg.tool_calls:
                        round_num += 1
                        tool_name = tc["name"]
                        tool_args = tc["args"] if isinstance(tc["args"], dict) else {}
                        logger.info(f"[Round {round_num}] Tool call: {tool_name}({tool_args})")

                        tool_calls.append({
                            "round": round_num,
                            "tool": tool_name,
                            "args": tool_args,
                            "status": "running",
                        })

                        await _emit(queue, {
                            "type": "tool_call",
                            "round": round_num,
                            "tool": tool_name,
                            "args": tool_args,
                            "status": "running",
                        })

                # ToolMessage → 工具执行完成
                elif isinstance(msg, ToolMessage):
                    for t in reversed(tool_calls):
                        if t["status"] == "running":
                            # msg.content 可能是字符串或列表，统一转为字符串
                            content_str = msg.content if isinstance(msg.content, str) else str(msg.content)
                            t["status"] = "done"
                            t["result_summary"] = _summarize_result(content_str)
                            await _emit(queue, {
                                "type": "tool_call",
                                "round": t["round"],
                                "tool": t["tool"],
                                "args": t["args"],
                                "status": "done",
                                "result_summary": t["result_summary"],
                            })
                            break

    except Exception as e:
        logger.error(f"ReAct agent error: {e}", exc_info=True)
        state["response"] = f"AI 调用出错：{str(e)}"
        state["intent"] = "error"
        state["tool_calls"] = tool_calls
        await _emit(queue, {"type": "done"})
        return state

    # 从最终状态提取回复
    try:
        if last_state and isinstance(last_state, dict):
            messages = last_state.get("messages", [])
        else:
            messages = []

        response_text = ""
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and not msg.tool_calls:
                # msg.content 可能是字符串或列表，统一转为字符串
                content = msg.content
                response_text = content if isinstance(content, str) else str(content)
                break

        if not response_text:
            for msg in reversed(messages):
                if isinstance(msg, AIMessage):
                    content = msg.content
                    response_text = (content if isinstance(content, str) else str(content)) or ""
                    break

        state["response"] = response_text or "抱歉，未能生成最终回复。"
    except Exception as e:
        logger.error(f"Failed to extract final response: {e}")
        state["response"] = "信息已收集完毕，但生成总结时出错。"

    state["intent"] = "tool_use"
    state["tool_calls"] = tool_calls
    await _emit(queue, {"type": "done"})
    return state
