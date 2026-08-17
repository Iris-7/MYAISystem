"""
@Description: LangGraph 多 Agent 工作流编排
Router Agent 根据意图路由到对应子 Agent（DataAgent/NewsAgent/KnowledgeAgent/ImageAgent/GeneralAgent）
"""

from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Dict, Optional
from agents.router import router_node, route_intent
from agents.data_agent import data_agent_node
from agents.news_agent import news_agent_node
from agents.knowledge_agent import knowledge_agent_node
from agents.image_agent import image_agent_node
from agents.general_agent import general_agent_node


class AgentState(TypedDict):
    messages: List[Dict[str, str]]
    user_id: int
    intent: str
    response: str
    tool_calls: List[Dict]


def build_agent_workflow() -> StateGraph:
    """构建并编译 LangGraph 状态图"""
    workflow = StateGraph(AgentState)

    workflow.add_node("router", router_node)
    workflow.add_node("data", data_agent_node)
    workflow.add_node("news", news_agent_node)
    workflow.add_node("knowledge", knowledge_agent_node)
    workflow.add_node("image", image_agent_node)
    workflow.add_node("general", general_agent_node)

    workflow.set_entry_point("router")
    workflow.add_conditional_edges("router", route_intent)
    workflow.add_edge("data", END)
    workflow.add_edge("news", END)
    workflow.add_edge("knowledge", END)
    workflow.add_edge("image", END)
    workflow.add_edge("general", END)

    return workflow.compile()
