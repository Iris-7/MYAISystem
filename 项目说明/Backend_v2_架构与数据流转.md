# Backend_v2 架构与数据流转说明

## 一、整体架构概览

MYAI Hub 是一个基于 **LangGraph 多 Agent 工作流** 的 AI 效率工作台后端。

```
用户请求
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI 应用层                          │
│  ┌──────────┐  ┌────────────┐  ┌──────────────────────┐    │
│  │ /health  │  │ /api/auth  │  │ /api/chat (SSE流式)  │    │
│  └──────────┘  └────────────┘  └──────────┬───────────┘    │
│                                            │                │
│  ┌─────────────────────────────────────────▼────────────┐  │
│  │              LangGraph 状态图工作流                    │  │
│  │                                                      │  │
│  │   ┌────────┐                                         │  │
│  │   │ Router │ ◄── 入口节点（意图识别）                  │  │
│  │   └───┬────┘                                         │  │
│  │       │ 条件边（route_intent）                        │  │
│  │  ┌────┼────┬──────────┬──────────┐                   │  │
│  │  ▼    ▼    ▼          ▼          ▼                   │  │
│  │ data news knowledge web_search general                │  │
│  │  │    │      │         │        │                    │  │
│  │  └────┴──────┴─────────┴────────┘                    │  │
│  │              │ 全部汇聚到 END                         │  │
│  └──────────────▼───────────────────────────────────────┘  │
│                │                                           │
│  ┌─────────────▼───────────────────────────────────────┐  │
│  │          ConversationService（持久化）                │  │
│  │          保存用户消息 + 助手回复到 MySQL               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、LangGraph 状态图拓扑

```
                  ┌──────────┐
                  │  START   │
                  └────┬─────┘
                       │
                       ▼
                  ┌──────────┐
                  │  router   │   ← DeepSeek 意图分类
                  └────┬─────┘
                       │ route_intent()
            ┌──────┬───┼───┬────────────┐
            │      │   │   │            │
            ▼      ▼   ▼   ▼            ▼
        ┌──────┐┌────┐┌──────┐┌───────┐┌───────┐
        │ data ││news││know- ││web_   ││general│
        │      ││    ││ledge ││search ││       │
        └──┬───┘└─┬──┘└──┬───┘└──┬────┘└──┬────┘
           │      │      │      │        │
           └──────┴──┬───┴──────┘        │
                     ▼                   │
                   ┌─────┐               │
                   │ END │◄──────────────┘
                   └─────┘
```

**边定义（workflow.py）：**

| 边类型 | 起点 | 终点 | 说明 |
|--------|------|------|------|
| 入口边 | START | router | `set_entry_point("router")` |
| 条件边 | router | data/news/knowledge/web_search/general | `add_conditional_edges("router", route_intent)` |
| 终止边 | data | END | `add_edge("data", END)` |
| 终止边 | news | END | `add_edge("news", END)` |
| 终止边 | knowledge | END | `add_edge("knowledge", END)` |
| 终止边 | web_search | END | `add_edge("web_search", END)` |
| 终止边 | general | END | `add_edge("general", END)` |

---

## 三、全局状态 AgentState

所有节点共享同一份 TypedDict 状态，通过 key 约定读写数据结构：

```python
class AgentState(TypedDict):
    messages: List[Dict[str, str]]   # 对话历史 [{"role": "user"/"assistant", "content": "..."}]
    user_id: int                     # 当前用户 ID
    intent: str                      # Router 识别的意图标签（5选1）
    response: str                    # 子 Agent 生成的最终回复文本
    tool_calls: List[Dict]           # 工具调用追踪列表 [{"tool": "xxx", "status": "running/done/error"}]
```

**状态生命周期：**

```
chat_endpoint 构建初始状态
  ↓
messages = 请求中的消息列表
user_id  = 请求中的用户 ID
intent   = ""（空）
response = ""（空）
tool_calls = []（空）
  ↓
router_node 写入 intent 和初始化 tool_calls
  ↓
子 Agent 写入 response 和更新 tool_calls
  ↓
chat_endpoint 从 result 中读取 response/intent/tool_calls
  ↓
SSE 推送给前端 + 持久化到数据库
```

---

## 四、各节点详细说明

### 4.1 Router 节点

**文件**：`agents/router.py`

**职责**：调用 DeepSeek LLM 对用户消息进行五分类意图识别

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 取最后一条用户消息 `state["messages"][-1]["content"]` |
| intent | 写入 | 识别结果，5选1 |
| tool_calls | 写入 | 初始化为空列表 `[]` |

**意图分类**：

| 标签 | 触发场景 | 路由目标 |
|------|---------|---------|
| `data_analysis` | 数据分析、报表、图表 | → data 节点 |
| `news_query` | 今日资讯、新闻动态 | → news 节点 |
| `knowledge_qa` | 技术问题、知识查询 | → knowledge 节点 |
| `web_search` | 联网搜索、实时信息、最新事件 | → web_search 节点 |
| `general_chat` | 闲聊、问候、其他 | → general 节点 |

**降级策略**：
- LLM 调用失败 → `general_chat`
- LLM 返回非法标签 → `general_chat`

**LLM 参数**：
- `temperature=0`：保证分类确定性
- `max_tokens=20`：标签长度足够

---

### 4.2 Data Agent 节点

**文件**：`agents/data_agent.py`

**职责**：调用 Dify 数据分析平台，将结果用 LLM 二次解读后返回

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 取最后一条消息作为分析查询 |
| user_id | 读取 | 传递给 Dify 作为用户标识 |
| response | 写入 | LLM 解读后的最终回复 |
| tool_calls | 写入 | 追加 `{"tool": "dify_analyze", "status": "running/done/error"}` |

**执行流程**：

```
用户消息
  │
  ├─①→ Dify Chat Messages API（HTTP POST）
  │    请求: /chat-messages
  │    参数: inputs={}, query=用户消息, response_mode=blocking
  │    返回: {"answer": "分析结果文本"}
  │
  ├─②→ DeepSeek LLM 二次解读
  │    System Prompt: DATA_ANALYSIS_SYSTEM（先结论后分析）
  │    User Prompt: 用户请求 + Dify 分析结果
  │    temperature: 0.3（忠于数据）
  │
  └─→ 写入 state["response"]
```

---

### 4.3 News Agent 节点

**文件**：`agents/news_agent.py`

**职责**：查询 RPA 采集的资讯数据并生成摘要简报

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 取最后一条消息 |
| response | 写入 | LLM 生成的资讯简报 |
| tool_calls | 写入 | 追加 `{"tool": "news_query", "status": "running/done"}` |

**执行流程**：

```
用户消息（如"昨天的物流资讯"）
  │
  ├─①→ DeepSeek LLM 提取关键词
  │    输出: {"keywords": ["物流"], "policy": null}
  │    temperature: 0（保证确定性）
  │
  ├─②→ 程序解析相对日期
  │    正则匹配: 今天/昨天/近N天/本周/上周
  │    输出: date_from="2026-08-18", date_to="2026-08-18"
  │
  ├─③→ 参数化 SQL 查询 new_policy 表
  │    WHERE (title/content LIKE '%物流%') AND date >= ... AND date <= ...
  │
  ├─④→ DeepSeek LLM 生成简报
  │    temperature: 0.3（忠于数据）
  │
  └─→ 写入 state["response"]
```

**日期解析策略**：
- LLM 不负责计算日期（容易算错），由程序用 `datetime` 精确计算
- LLM 只提取业务关键词，程序用正则匹配时间表达

---

### 4.4 Knowledge Agent 节点

**文件**：`agents/knowledge_agent.py`

**职责**：调用 RAG 微服务检索知识库，基于检索结果生成回答

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 取最后一条消息作为检索 query |
| response | 写入 | LLM 基于参考资料生成的回答 |
| tool_calls | 写入 | 追加 `{"tool": "rag_search", "status": "running/done", "references": N}` |

**执行流程**：

```
用户问题（如"跨境电商退货政策是什么？"）
  │
  ├─①→ HTTP POST RAG服务 /api/search
  │    参数: query=用户问题, top_k=5
  │    返回: [{"text": "...", "score": 0.85, "metadata": {...}}, ...]
  │
  ├─②→ 格式化参考资料
  │    [1] 来源: 跨境电商运营指南 (第12页) | 相关度: 0.85
  │    正文内容...
  │
  ├─③→ DeepSeek LLM 基于参考资料生成回答
  │    System Prompt: KNOWLEDGE_QA_SYSTEM（严格基于资料回答）
  │    temperature: 0.3, max_tokens: 1500
  │
  └─→ 写入 state["response"]
```

**RAG 微服务架构**（独立项目 `rag-service`）：
- PDF 解析：PyMuPDF 按页提取 + 水印清洗
- 向量嵌入：bge-base-zh-v1.5（本地模型）
- 向量存储：ChromaDB（cosine 相似度）
- API：上传/检索/删除/列表

**为什么独立部署**：Embedding 模型吃 CPU/GPU，独立部署避免影响主系统。

---

### 4.5 Web Search Agent 节点

**文件**：`agents/web_search_agent.py`

**职责**：通过 SerpAPI 联网搜索实时信息，LLM 总结后返回

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 取最后一条消息作为搜索查询 |
| response | 写入 | LLM 总结后的搜索结果 |
| tool_calls | 写入 | 追加 `{"tool": "serpapi_search", "status": "running/done", "sources": N}` |

**执行流程**：

```
用户问题（如"2026年亚马逊最新政策变化"）
  │
  ├─①→ SerpAPI Google 搜索
  │    参数: q=用户问题, num=SEARCH_RESULT_COUNT
  │    返回: 搜索结果列表（标题、链接、摘要）
  │
  ├─②→ 格式化搜索结果
  │    [1] 标题 (链接)
  │    摘要内容...
  │
  ├─③→ DeepSeek LLM 总结搜索结果
  │    System Prompt: WEB_SEARCH_SYSTEM（基于搜索结果回答，标注来源）
  │    temperature: 0.3
  │
  └─→ 写入 state["response"]
```

---

### 4.6 General Agent 节点

**文件**：`agents/general_agent.py`

**职责**：兜底对话处理，当 Router 无法识别专项意图时接管

**状态读写**：
| 字段 | 操作 | 说明 |
|------|------|------|
| messages | 读取 | 完整对话历史 |
| response | 写入 | LLM 生成的回复 |

**执行流程**：

```
system_prompt + messages  →  DeepSeek LLM  →  response
```

**LLM 参数**：
- `temperature=0.7`：较高温度，提升回复多样性

---

## 五、SSE 流式推送协议

`/api/chat` 接口通过 SSE（Server-Sent Events）流式推送结果：

```
SSE 事件序列：
  │
  ├─ data: {"type": "tool_call", "tool": "dify_analyze", "status": "done"}
  │         ↑ 推送工具调用状态（0~N条，取决于子 Agent 是否使用了工具）
  │
  ├─ data: {"type": "text", "content": "最终回复文本..."}
  │         ↑ 推送 Agent 生成的回复（仅1条）
  │
  ├─ data: {"type": "intent", "intent": "data_analysis"}
  │         ↑ 推送识别到的意图类型（仅1条）
  │
  └─ data: {"type": "done"}
            ↑ 结束标记，通知前端流式传输完成（仅1条）
```

**异常时**：

```
data: {"type": "error", "content": "错误描述信息"}
```

---

## 六、数据持久化流程

聊天完成后，`chat_endpoint` 调用 `ConversationService.save_message` 将对话保存到 MySQL：

```
chat_endpoint
  │
  ▼
ConversationService.save_message()
  │
  ├─ 查询 Conversation 是否存在
  │
  ├─ 统计当前会话已有消息数量
  │    └─ messages_count == 0 ?
  │         └─ 是 → 用用户消息自动生成会话标题（前20字）
  │
  ├─ 插入 user 消息记录
  │    sender="user", content=用户消息
  │
  ├─ 插入 assistant 消息记录
  │    sender="assistant", content=Agent回复
  │
  └─ commit
```

---

## 七、数据库表结构

```
┌──────────────────┐     ┌───────────────────────┐     ┌───────────────────┐
│     users        │     │    conversations      │     │     messages      │
├──────────────────┤     ├───────────────────────┤     ├───────────────────┤
│ id (PK)          │────→│ id (PK)               │────→│ id (PK)           │
│ username         │     │ user_id (FK→users.id) │     │ conversation_id   │
│ email (UNIQUE)   │     │ title                 │     │ (FK→conversations │
│ password_hash    │     │ created_at            │     │   .id)            │
│ created_at       │     │ updated_at            │     │ sender            │
│ updated_at       │     │ status                │     │ content (TEXT)    │
│ last_login       │     │ dialogue_type (ENUM)  │     │ created_at        │
│ status           │     └───────────────────────┘     │ message_type      │
└──────────────────┘                                   └───────────────────┘

对话类型枚举 (DialogueType):
  NORMAL        — 普通对话
  DATA_ANALYSIS — 数据分析
  NEWS_QUERY    — 资讯查询
  KNOWLEDGE_QA  — 知识问答
  WEB_SEARCH    — 联网搜索
```

---

## 八、技术栈与依赖关系

```
┌─────────────────────────────────────────────────────┐
│                    应用层                            │
│  FastAPI + Uvicorn (HTTP/SSE)                       │
├─────────────────────────────────────────────────────┤
│                    编排层                            │
│  LangGraph (StateGraph 状态图)                       │
├─────────────────────────────────────────────────────┤
│                    Agent 层                          │
│  Router: DeepSeek (意图分类)                         │
│  Data:   Dify API + DeepSeek (二次解读)              │
│  News:   MySQL + DeepSeek (简报生成)                 │
│  Knowledge: RAG 微服务 + DeepSeek (RAG 回答)         │
│  WebSearch: SerpAPI + DeepSeek (搜索总结)            │
│  General: DeepSeek (直接对话)                        │
├─────────────────────────────────────────────────────┤
│                    数据层                            │
│  MySQL (aiomysql) — 用户/会话/消息/资讯              │
│  ChromaDB (RAG服务) — 向量知识库                     │
├─────────────────────────────────────────────────────┤
│                    基础设施                          │
│  SQLAlchemy (异步 ORM)                               │
│  Pydantic + pydantic-settings (配置/校验)            │
│  loguru (日志)                                       │
│  python-jose + bcrypt (JWT 认证)                    │
│  httpx (HTTP 客户端)                                 │
└─────────────────────────────────────────────────────┘
```

---

## 九、当前实现状态

| 节点 | 状态 | 说明 |
|------|------|------|
| **Router** | ✅ 已实现 | DeepSeek 五分类意图识别 |
| **Data Agent** | ✅ 已实现 | Dify Chat Messages API + LLM 二次解读 |
| **General Agent** | ✅ 已实现 | DeepSeek 直接对话 |
| **News Agent** | ✅ 已实现 | LLM 提参 + 程序算日期 + SQL 查询 + LLM 简报 |
| **Knowledge Agent** | ✅ 已实现 | 调用 RAG 微服务 + LLM 基于资料回答 |
| **Web Search Agent** | ✅ 已实现 | SerpAPI 搜索 + LLM 总结 |
| **SSE 流式推送** | ✅ 已实现 | tool_call / text / intent / done 四种事件 |
| **消息持久化** | ✅ 已实现 | MySQL 自动保存 + 标题自动生成 |
| **用户认证** | ✅ 已实现 | JWT 注册/登录/鉴权 |
| **RAG 知识库** | ✅ 已实现 | 独立微服务 PyMuPDF + bge + ChromaDB |
| **统一 LLM 客户端** | ✅ 已实现 | AsyncOpenAI 单例 |
| **MCP 工具** | ❌ 未实现 | 当前 LangGraph 硬编码路由已满足需求 |

### 不接入的功能

| 功能 | 原因 |
|------|------|
| AI 选图（Image Agent） | 业务优先级低 |
| 多表数据分析（Text2SQL） | 当前单表查询已满足需求 |

---

## 十、关于 Redis 缓存

**当前状态**：Redis 已配置但尚未使用。

**当前不需要 Redis 的原因**：
1. 系统刚起步，用户量小，无性能瓶颈
2. LLM 调用是主要耗时（1-3秒），但对话式查询命中率极低
3. SerpAPI/RAG 缓存可在后续按需加入，改动量小

**如果后续要加**：优先缓存 SerpAPI 搜索结果（`serp:{hash(query)}`, TTL 1小时），可节省 API 费用。

---

## 十一、关于 MCP

**当前状态**：未实现。当前用 LangGraph 硬编码路由，意图分类明确、路径单一，足够使用。

**MCP 适用场景**（未来可考虑）：
1. 需要多工具组合（如"查物流政策 + 联网搜索最新报道 + 综合分析"）
2. 工具数量超过 10 个，硬编码路由维护困难
3. 需要外部系统动态注册工具

**如果实现**：将现有 `search_news`、`search_knowledge`、`web_search`、`analyze_data` 等封装为 MCP Tool，LLM 直接选择工具而非先分类再路由。
