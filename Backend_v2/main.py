"""
@Description: MYAI Hub 主程序入口
"""

import asyncio
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from core.middleware import LoggingMiddleware
from core.logger import get_logger
from api import api_router
from agents.workflow import build_agent_workflow
from schemas.chat import ChatRequest, ConversationCreateRequest
from services.conversation_service import ConversationService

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

agent_workflow = build_agent_workflow()
logger.info("LangGraph agent workflow compiled successfully")


@app.get("/health")
async def health_check():
    """健康检查端点。"""
    return {"status": "ok", "project": "MYAI Hub"}


@app.post("/api/conversations")
async def create_conversation(request: ConversationCreateRequest):
    """创建新会话，返回会话 ID 供后续聊天使用。"""
    try:
        conversation_id = await ConversationService.create_conversation(request.user_id)
        return {"conversation_id": conversation_id}
    except Exception as e:
        logger.error(f"Error creating conversation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """
    聊天接口：通过 SSE 流式推送结果。
    使用 asyncio.Queue 实现工具调用过程的实时展示。

    SSE 事件序列：
      data: {"type": "tool_call", "round": 1, "tool": "...", "status": "running/done", ...}
      data: {"type": "text", "content": "最终回复文本..."}
      data: {"type": "intent", "intent": "tool_use"}
      data: {"type": "done"}
    """

    async def event_stream():
        event_queue: asyncio.Queue = asyncio.Queue()
        wf_task: asyncio.Task | None = None

        async def run_workflow():
            try:
                initial_state = {
                    "messages": request.messages,
                    "user_id": request.user_id,
                    "intent": "",
                    "response": "",
                    "tool_calls": [],
                    "event_queue": event_queue,
                }
                return await agent_workflow.ainvoke(initial_state)
            except asyncio.CancelledError:
                logger.warning("Workflow cancelled by client disconnect")
                return None
            except Exception as e:
                logger.error(f"Chat workflow error: {str(e)}", exc_info=True)
                return {"_error": str(e)}
            finally:
                await event_queue.put(None)  # 哨兵值，通知消费者结束

        wf_task = asyncio.create_task(run_workflow())

        try:
            while True:
                event = await event_queue.get()
                if event is None:  # 哨兵值，工作流已结束
                    break
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            await wf_task
            result = wf_task.result()

            if result is None:
                return

            if "_error" in result:
                yield f"data: {json.dumps({'type': 'error', 'content': result['_error']}, ensure_ascii=False)}\n\n"
                return

            response = result.get("response", "抱歉，未能生成回复。")
            yield f"data: {json.dumps({'type': 'text', 'content': response}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'intent', 'intent': result.get('intent', 'unknown')}, ensure_ascii=False)}\n\n"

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

        except asyncio.CancelledError:
            logger.warning("Client disconnected, cleaning up workflow task")
            if wf_task and not wf_task.done():
                wf_task.cancel()
                try:
                    await wf_task
                except asyncio.CancelledError:
                    pass
        except Exception as e:
            logger.error(f"Chat error: {str(e)}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
