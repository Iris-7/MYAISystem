# 会话语义记忆与数据库操作审批

## 会话语义记忆

每轮完整对话会同时保存到 MySQL，并作为一个“用户问题 + 助手回答”的文档写入
ChromaDB。新问题进入 Agent 前，会按 `user_id` 过滤并检索最相关的历史对话，作为
长期记忆注入系统上下文。删除会话时，对应向量记忆也会删除。

首次启用会加载 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`。
向量服务初始化或写入失败时，聊天仍可继续，MySQL 中的原始消息不受影响。

可在 `.env` 中覆盖以下配置：

```env
MEMORY_ENABLED=true
MEMORY_COLLECTION=conversation_memory
MEMORY_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
MEMORY_TOP_K=5
MEMORY_MIN_SIMILARITY=0.35
CHROMA_DB_PATH=./chroma_db
```

## 数据库操作人工审批

审批位于 Agent 工具执行边界。LLM 可以提出业务数据库工具调用，但中间件会先创建
审批记录并通过 SSE 发出 `approval_required` 事件，未批准前不会调用工具。

默认需要审批的工具：

```env
DB_APPROVAL_REQUIRED_TOOLS=search_news,search_knowledge_base,analyze_data
DB_APPROVAL_EXPIRE_MINUTES=15
```

系统内部的用户登录、会话保存和向量记忆读写不弹出审批；它们是应用自身正常运行所需
的持久化。新增业务数据库 MCP 工具时，应把工具名加入上述配置。

### SSE 审批事件

```json
{
  "type": "approval_required",
  "approval_id": "uuid",
  "tool_name": "search_news",
  "operation_type": "read",
  "operation_args": {"keywords": ["AI"]},
  "description": "将要查询资讯数据库……",
  "status": "pending",
  "expires_at": "2026-08-20T12:00:00"
}
```

### 审批接口

```http
GET /api/database-approvals?user_id=1&conversation_id=10

POST /api/database-approvals/{approval_id}/decision
Content-Type: application/json

{"user_id": 1, "approved": true, "note": "同意本次查询"}
```

批准后，前端重新提交原 `/api/chat` 请求。只有用户、会话、工具名和参数完全匹配且审批
未过期时才会执行；成功执行后记录状态变为 `executed`，不能重复消费。

## 初始化

安装新增依赖并创建审批表：

```powershell
pip install -r requirements.txt
python init_db.py
```
