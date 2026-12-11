"""
@Description: LangGraph 工作流编排
统一的 Tool Use 节点，LLM 自主选择工具并完成多步推理
"""

from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Dict, Any
from agents.tool_use import tool_use_node


class AgentState(TypedDict):
    """
    LangGraph 全局状态定义。

    - messages:      完整对话历史
    - user_id:       当前用户标识
    - intent:        意图标签（tool_use / error）
    - response:      Agent 生成的最终回复文本
    - tool_calls:    工具调用追踪列表（扁平结构，每条记录一个工具调用）
    - event_queue:   实时事件队列，用于 SSE 推送工具调用过程
    """
    messages: List[Dict[str, str]]
    user_id: int
    conversation_id: int
    recalled_memories: List[Dict]
    pending_approvals: List[Dict]
    intent: str
    response: str
    tool_calls: List[Dict]
    event_queue: Any


def build_agent_workflow() -> StateGraph:
    """
    构建并编译 LangGraph 状态图。

    拓扑结构：tool_use → END
    LLM 在 tool_use 节点内自主选择工具、执行、循环，直到生成最终回答。

    返回:
        编译后的 StateGraph 实例
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("tools", tool_use_node)
    workflow.set_entry_point("tools")
    workflow.add_edge("tools", END)

    return workflow.compile()
