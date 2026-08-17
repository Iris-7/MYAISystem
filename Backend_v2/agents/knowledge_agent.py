"""
@Description: Knowledge Agent — 知识问答 Agent
基于 LlamaIndex RAG 检索知识库文档，本地知识不足时联网补充
"""

from core.logger import get_logger
from typing import Dict

logger = get_logger(service="knowledge_agent")


async def knowledge_agent_node(state: Dict) -> Dict:
    """Knowledge Agent 节点：RAG 知识检索 + 回答生成"""
    state["tool_calls"].append({"tool": "rag_search", "status": "running"})

    try:
        # TODO: Phase 3 接入 LlamaIndex RAG
        # relevant_docs = await rag_service.query(query)
        query = state["messages"][-1]["content"]
        state["response"] = f"知识库问答模块尚未构建。请先准备知识文档并运行索引构建脚本。\n\n你的问题是：{query}"
        state["tool_calls"][-1]["status"] = "done"

    except Exception as e:
        logger.error(f"Knowledge agent error: {e}")
        state["response"] = f"知识检索时出错：{str(e)}"
        state["tool_calls"][-1]["status"] = "error"

    return state
