"""
@Description: MYAI Hub 主程序入口
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from core.middleware import LoggingMiddleware
from core.logger import get_logger
from api import api_router
from agents.workflow import build_agent_workflow
from schemas.chat import ChatRequest, ConversationCreateRequest
from services.conversation_service import ConversationService
import json

logger = get_logger(service="main")

app = FastAPI(title="MYAI Hub REST API")

app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")

# 构建 LangGraph 工作流
agent_workflow = build_agent_workflow()
logger.info("LangGraph agent workflow compiled successfully")


@app.get("/health")
async def health_check():
    return {"status": "ok", "project": "MYAI Hub"}


@app.post("/api/conversations")
async def create_conversation(request: ConversationCreateRequest):
    """创建新会话"""
    try:
        conversation_id = await ConversationService.create_conversation(request.user_id)
        return {"conversation_id": conversation_id}
    except Exception as e:
        logger.error(f"Error creating conversation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """聊天接口：通过 LangGraph 工作流路由到对应 Agent"""

    async def event_stream():
        try:
            # 构建初始状态
            initial_state = {
                "messages": request.messages,
                "user_id": request.user_id,
                "intent": "",
                "response": "",
                "tool_calls": [],
            }

            # 执行 LangGraph 工作流
            result = await agent_workflow.ainvoke(initial_state)

            # 发送工具调用状态
            for tc in result.get("tool_calls", []):
                yield f"data: {json.dumps({'type': 'tool_call', **tc}, ensure_ascii=False)}\n\n"

            # 发送最终响应
            response = result.get("response", "抱歉，未能生成回复。")
            yield f"data: {json.dumps({'type': 'text', 'content': response}, ensure_ascii=False)}\n\n"

            # 发送意图信息
            yield f"data: {json.dumps({'type': 'intent', 'intent': result.get('intent', 'unknown')}, ensure_ascii=False)}\n\n"

            # 保存消息到数据库
            try:
                await ConversationService.save_message(
                    user_id=request.user_id,
                    conversation_id=request.conversation_id,
                    messages=request.messages,
                    response=response,
                )
            except Exception as e:
                logger.error(f"Error saving message: {e}")

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            logger.error(f"Chat error: {str(e)}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
