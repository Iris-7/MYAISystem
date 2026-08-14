"""
@description: 主程序入口
"""
from typing import List, Dict, Optional
from pydantic import BaseModel

from core.logger import get_logger
from fastapi import FastAPI, HTTPException, UploadFile, File, Query, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from core.middleware import LoggingMiddleware
from models.conversation import Conversation, DialogueType
from models.user import User
from models.message import Message
from api import api_router
from services.conversation_service import ConversationService
from services.llm_factory import LLMFactory

# logger 变量就被初始化为一个日志记录器实例。
# 之后，便可以在当前文件中直接使用 logger.info()、logger.error() 等方法来记录日志，而不需要进行其他操作。
logger = get_logger(service="main")

# 注册所有工具（联网搜索等）到全局工具注册中心
from tools import register_all_tools
register_all_tools()

# 创建 FastAPI 应用实例
app = FastAPI(title="AssistGen REST API")

# 添加日志中间件， 使用 LoggingMiddleware 来统一处理日志记录，从而替代 FastAPI 的原生打印日志。
app.add_middleware(LoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中要设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    print("=== 我正在运行 health_check 函数 ===")  # 加这一行
    return {"status": "ok"}

# 1. 用户注册、登录路由通过 api_router 路由挂载到 /api 前缀
app.include_router(api_router, prefix="/api")

class ReasonRequest(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int

class ChatMessage(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int
    conversation_id: int
    tool_approved: Optional[bool] = None  # 用户对工具调用的审批结果：True=同意，False=拒绝，None=首次请求

class RAGChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    index_id: str
    user_id: int

class CreateConversationRequest(BaseModel):
    user_id: int

class UpdateConversationNameRequest(BaseModel):
    name: str

class LangGraphRequest(BaseModel):
    query: str
    user_id: int
    conversation_id: Optional[str] = None
    image: Optional[UploadFile] = None

class LangGraphResumeRequest(BaseModel):
    query: str
    user_id: int
    conversation_id: str

@app.post("/api/conversations")
async def create_conversation(request: CreateConversationRequest):
    """创建新会话"""
    try:
        conversation_id = await ConversationService.create_conversation(request.user_id)
        return {"conversation_id": conversation_id}
    except Exception as e:
        logger.error(f"Error creating conversation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))



@app.post("/api/chat")
async def chat_endpoint(
        request: ChatMessage):  # request：是在函数内部使用的变量名，可以自定义，通过 request.xxx 来获取前端传过来的具体字段，ChatMessage：是一个Pydantic 模型（继承自 BaseModel）。它的作用是提前定义好前端传过来的 JSON 数据应该长什么样、有哪些字段、以及每个字段的类型。在 FastAPI 中，如果一个参数是自定义的 Pydantic 模型，且没有加任何修饰符，FastAPI 会默认把它当作请求体（Body）来处理，并自动解析前端传来的 JSON。

    """聊天接口"""
    try:
        logger.info(f"Processing chat request for user {request.user_id} in conversation {request.conversation_id}")
        chat_service = LLMFactory.create_chat_service()
        """
        调用聊天服务生成响应流:
        LLM 的 stream=True ：返回的是一个AsyncGenerator（异步生成器）只能在 Python 代码内部迭代，无法直接传递给前端；让 LLM 逐 Token 返回，可省略（但失去流式效果）
        StreamingResponse：是FastAPI的响应类，将LLM返回的异步生成器转为 HTTP 流，不可省略（否则前端无法实时接收）
        """
        return StreamingResponse(
            chat_service.generate_stream(
                messages=request.messages,
                user_id=request.user_id,
                conversation_id=request.conversation_id,
                tool_approved=request.tool_approved,
                on_complete=ConversationService.save_message  # 传递函数引用（稍后再执行) 保存消息到数据库
            ),
            media_type="text/event-stream"
        )
    except Exception as e:
        logger.error(f"Chat error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))