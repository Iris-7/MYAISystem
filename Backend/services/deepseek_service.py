"""
@Description:
Deepseek服务类，与Deepseek API交互，处理聊天请求；
返回流式响应，加入redis缓存命中功能，支持工具调用（Function Calling）。

工具调用流程：
1. 首次非流式调用（携带 tools 参数），让 LLM 判断是否需要调用工具
2. 若 LLM 返回 tool_calls → 执行工具 → 将结果追加到消息 → 二次流式调用生成最终回答
3. 若 LLM 未调用工具 → 直接流式调用生成回答
"""

from typing import List, Dict, AsyncGenerator, Callable, Optional
from openai import AsyncOpenAI
from core.config import settings
import json
from core.logger import get_logger
from core.database import AsyncSessionLocal
from models.conversation import Conversation, DialogueType
from models.message import Message
from services.redis_semantic_cache import RedisSemanticCache
import time
import asyncio

logger = get_logger(service="deepseek")


class DeepseekService:
    def __init__(self, model: str = "deepseek-chat"):
        logger.info("Initializing Deepseek Service")
        self.client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL
        )
        # 优先使用配置中的 DEEPSEEK_MODEL，其次使用传入的 model
        self.model = settings.DEEPSEEK_MODEL or model

    async def _stream_cached_response(self, response: str, delay: float = 0.05) -> AsyncGenerator[str, None]:
        """模拟流式返回缓存的响应"""
        # 缓存命中时的响应,yield模拟流式返回缓存  每次返回4个字符（_ 表示这是一个类内部使用的方法）
        chunks = [response[i:i + 4] for i in range(0, len(response), 4)]
        for chunk in chunks:
            await asyncio.sleep(delay)  # 50ms延迟
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"

    def _get_tools(self) -> Optional[List[Dict]]:
        """
        获取已注册的工具定义列表（OpenAI function calling 格式）。
        如果没有注册任何工具，返回 None（避免向 API 传空的 tools 参数）。
        """
        try:
            from tools import registry
            tool_defs = registry.get_tool_definitions()
            return tool_defs if tool_defs else None
        except Exception as e:
            logger.warning(f"Failed to load tools: {e}")
            return None

    async def _execute_tool_calls(self, tool_calls: list) -> List[Dict]:
        """
        执行 LLM 返回的工具调用列表。
        Args:
            tool_calls: OpenAI API 返回的 tool_calls 列表，
                        每个元素包含 id、function.name、function.arguments
        Returns:
            工具执行结果的消息列表（role=tool），用于追加到对话历史
        """
        from tools import registry
        tool_messages = []

        for tool_call in tool_calls:
            func_name = tool_call.function.name
            # arguments 是 JSON 字符串，需要解析为字典
            try:
                arguments = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                arguments = {}

            try:
                result = await registry.execute_tool(func_name, arguments)
            except Exception as e:
                result = f"工具 {func_name} 执行失败: {str(e)}"
                logger.error(f"Tool execution error: {func_name} - {e}")

            tool_messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

        return tool_messages

    async def _stream_final_response(
        self,
        messages: List[Dict],
    ) -> AsyncGenerator[str, None]:
        """
        流式生成最终回复（工具执行后或普通对话）。
        此方法只负责流式输出，不携带 tools 参数（避免递归工具调用）。
        Yields:
            SSE 格式的数据块
        """
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
        )

        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content = json.dumps(chunk.choices[0].delta.content, ensure_ascii=False)
                yield f"data: {content}\n\n"

    async def generate_stream(
        self, 
        messages: List[Dict],
        user_id: Optional[int] = None,
        conversation_id: Optional[int] = None,
        tool_approved: Optional[bool] = None,
        on_complete: Optional[Callable[[int, int, List[Dict], str], None]] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式生成回复（支持工具调用 + 人工确认）。

        流程：
        1. 检查 Redis 语义缓存
        2. 非流式调用检测工具需求
           - tool_approved=None: 发 tool_confirm SSE 事件，等待前端确认
           - tool_approved=True: 执行工具 → 二次流式生成
           - tool_approved=False: 跳过工具 → 流式生成替代回复
        3. 更新缓存 & 执行回调

        Args:
            messages: 对话消息列表
            user_id: 用户ID
            conversation_id: 会话ID
            tool_approved: 用户对工具调用的审批结果（None=首次请求，True=同意，False=拒绝）
            on_complete: 完成回调
        """
        try:
            cache = RedisSemanticCache(prefix="deepseek", user_id=user_id)
            start_time = time.time()

            # ========== 1. 缓存查找 ==========
            cached_response = await cache.lookup(messages)
            if cached_response:
                response_time = time.time() - start_time
                logger.info(f"Cache hit! Response time: {response_time:.4f} seconds")
                async for chunk in self._stream_cached_response(cached_response):
                    yield chunk
                if on_complete and user_id is not None and conversation_id is not None:
                    await on_complete(user_id, conversation_id, messages, cached_response)
                return

            # ========== 2. 工具调用检测（非流式） ==========
            tools = self._get_tools()
            complete_response = ""

            # 用户拒绝使用工具时，跳过工具检测，直接无工具流式生成
            use_tools = tools is not None and tool_approved is not False

            if use_tools:
                first_response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    stream=False,
                )
                first_choice = first_response.choices[0]

                if first_choice.message.tool_calls:
                    tool_names = [tc.function.name for tc in first_choice.message.tool_calls]
                    logger.info(f"Tool calls detected: {tool_names}")

                    # --- 首次请求：发送确认事件，等待用户审批 ---
                    if tool_approved is None:
                        tool_info = []
                        for tc in first_choice.message.tool_calls:
                            try:
                                args = json.loads(tc.function.arguments)
                            except json.JSONDecodeError:
                                args = {}
                            tool_info.append({"name": tc.function.name, "arguments": args})

                        confirm_event = json.dumps({
                            "type": "tool_confirm",
                            "tools": tool_info,
                        }, ensure_ascii=False)
                        yield f"data: {confirm_event}\n\n"
                        return

                    # --- 用户同意：执行工具 ---
                    if tool_approved:
                        assistant_msg = first_choice.message.model_dump()
                        messages.append(assistant_msg)

                        tool_messages = await self._execute_tool_calls(
                            first_choice.message.tool_calls
                        )
                        messages.extend(tool_messages)

                        full_response = []
                        async for chunk in self._stream_final_response(messages):
                            chunk_str = chunk.strip()
                            if chunk_str.startswith("data: "):
                                try:
                                    text = json.loads(chunk_str[6:])
                                    full_response.append(text)
                                except json.JSONDecodeError:
                                    pass
                            yield chunk
                        complete_response = "".join(full_response)

                else:
                    # LLM 不需要工具，直接流式生成
                    full_response = []
                    async for chunk in self._stream_final_response(messages):
                        chunk_str = chunk.strip()
                        if chunk_str.startswith("data: "):
                            try:
                                text = json.loads(chunk_str[6:])
                                full_response.append(text)
                            except json.JSONDecodeError:
                                pass
                        yield chunk
                    complete_response = "".join(full_response)
            else:
                # 没有注册工具，或用户拒绝使用工具，直接流式生成
                full_response = []
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    stream=True,
                )
                async for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        content = json.dumps(
                            chunk.choices[0].delta.content, ensure_ascii=False
                        )
                        full_response.append(content)
                        yield f"data: {content}\n\n"
                complete_response = "".join(full_response)

            # ========== 3. 更新缓存 & 执行回调 ==========
            await cache.update(messages, complete_response)
            response_time = time.time() - start_time
            logger.info(f"Response time: {response_time:.4f} seconds")
            if on_complete and user_id is not None and conversation_id is not None:
                await on_complete(user_id, conversation_id, messages, complete_response)

        except Exception as e:
            logger.error(f"Error in generate_stream: {str(e)}", exc_info=True)
            error_msg = json.dumps(f"生成回复时出错: {str(e)}", ensure_ascii=False)
            yield f"data: {error_msg}\n\n"

    async def generate(self, messages: List[Dict]) -> str:
        """非流式生成回复"""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=False
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Generation error: {str(e)}")
            raise
