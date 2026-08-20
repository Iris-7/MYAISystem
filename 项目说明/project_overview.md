# MYAI Hub 项目说明

> 基于 LangGraph 多 Agent 架构的跨境电商 AI 助手，提供数据分析、资讯查询、知识问答、联网搜索等功能。

---

## 一、技术栈

| 层面 | 技术选型 |
|------|---------|
| Web 框架 | FastAPI + Uvicorn（端口 8889，开发模式热重载） |
| Agent 编排 | LangGraph StateGraph |
| LLM | DeepSeek（OpenAI 兼容 API） |
| 数据分析 | Dify Chat Messages API |
| 数据库 | MySQL + SQLAlchemy 异步引擎 + aiomysql |
| 认证 | JWT（python-jose）+ bcrypt |
| 日志 | loguru（控制台 + app.log + error.log） |
| RAG | 独立微服务：PyMuPDF + bge-base-zh-v1.5 + ChromaDB |
| 联网搜索 | SerpAPI（google-search-results） |

---

## 二、项目目录结构

```
Backend_v2/                         # 主系统（FastAPI + LangGraph）
├── .env                            # 环境变量（API Key、数据库、JWT 等）
├── requirements.txt                # Python 依赖清单
├── main.py                         # FastAPI 主入口，注册路由与聊天端点
├── run.py                          # Uvicorn 启动脚本（端口 8889）
├── init_db.py                      # 数据库初始化脚本（建库 + 建表）
│
├── agents/                         # 多 Agent 工作流层
│   ├── workflow.py                 # LangGraph 状态图编排
│   ├── router.py                   # Router Agent — 意图识别与路由
│   ├── data_agent.py               # Data Agent — 数据分析（调用 Dify）
│   ├── news_agent.py               # News Agent — 资讯查询（查 new_policy 表）
│   ├── knowledge_agent.py          # Knowledge Agent — 知识问答（调用 RAG 服务）
│   ├── web_search_agent.py         # Web Search Agent — 联网搜索（SerpAPI）
│   └── general_agent.py            # General Agent — 兜底对话
│
├── api/                            # REST API 路由层
│   └── auth.py                     # 注册/登录/获取用户接口
│
├── core/                           # 核心基础设施层
│   ├── config.py                   # 全局配置（pydantic-settings，从 .env 加载）
│   ├── database.py                 # 异步数据库引擎、会话工厂、Base
│   ├── llm_client.py               # DeepSeek 全局共享客户端（单例）
│   ├── logger.py                   # loguru 统一日志系统
│   ├── middleware.py               # HTTP 请求日志中间件
│   ├── security.py                 # JWT 令牌生成与认证依赖
│   └── hashing.py                  # bcrypt 密码哈希与校验
│
├── models/                         # SQLAlchemy ORM 模型层
│   ├── user.py                     # users 表
│   ├── conversation.py             # conversations 表（含 DialogueType 枚举）
│   ├── message.py                  # messages 表
│   └── new_policy.py               # new_policy 表（每日资讯数据）
│
├── schemas/                        # Pydantic 请求/响应 Schema
│   ├── chat.py                     # ChatRequest, ConversationCreateRequest
│   └── user.py                     # UserCreate, UserLogin, UserResponse, Token
│
├── services/                       # 业务服务层
│   ├── user_service.py             # 用户 CRUD + 认证
│   └── conversation_service.py     # 会话创建/消息持久化/查询/删除
│
├── skills/                         # 技能包层（Tool + Prompt）
│   ├── base.py                     # BaseSkill 抽象基类
│   ├── __init__.py                 # SkillRegistry 注册中心
│   ├── data_analysis/
│   │   ├── tool.py                 # 调用 Dify Chat Messages API
│   │   └── prompts.py              # DATA_ANALYSIS_SYSTEM 提示词
│   ├── news_digest/
│   │   ├── tool.py                 # 查询 new_policy 表（参数化 SQL）
│   │   └── prompts.py              # NEWS_QUERY_EXTRACTION + NEWS_SUMMARIZE_SYSTEM
│   ├── knowledge_qa/
│   │   ├── tool.py                 # HTTP 调用 RAG 微服务 /api/search
│   │   └── prompts.py              # KNOWLEDGE_QA_SYSTEM + KNOWLEDGE_QA_NO_RESULTS
│   └── web_search/
│       ├── tool.py                 # SerpAPI Google 搜索
│       └── prompts.py              # WEB_SEARCH_SYSTEM 提示词
│
└── logs/                           # 日志输出目录
    ├── app.log                     # 全量日志（INFO+，500MB 轮转）
    └── error.log                   # 错误日志（ERROR+，100MB 轮转）


rag-service/                        # RAG 微服务（独立 FastAPI，端口 8090）
├── .venv/                          # conda 虚拟环境（Python 3.11）
├── src/
│   ├── main.py                     # FastAPI 入口
│   ├── api.py                      # 上传/检索/删除/列表接口
│   ├── config.py                   # 配置（pydantic-settings）
│   ├── embedder.py                 # bge-base-zh-v1.5 Embedding + ChromaDB
│   └── pdf_parser.py               # PyMuPDF 文本提取 + 水印清洗 + 按页分块
├── data/
│   ├── uploads/                    # PDF 文件存储
│   └── chroma_db/                  # ChromaDB 向量持久化
└── requirements.txt
```

---

## 三、LangGraph 工作流架构

### 状态定义（AgentState）

```python
class AgentState(TypedDict):
    messages: List[Dict[str, str]]   # 完整对话历史
    user_id: int                     # 当前用户 ID
    intent: str                      # Router 识别后的意图标签
    response: str                    # 子 Agent 生成的最终回复
    tool_calls: List[Dict]           # 工具调用追踪列表
```

### 拓扑结构

```
用户请求 → POST /api/chat (SSE 流式)
         ↓
    agent_workflow.ainvoke(initial_state)
         ↓
    ┌─────────────────────────────────────────┐
    │           LangGraph StateGraph           │
    │                                          │
    │  [router] ──route_intent()──→ 条件分发    │
    │     │                                    │
    │     ├─ data_analysis → [data]       → END│
    │     ├─ news_query    → [news]       → END│
    │     ├─ knowledge_qa  → [knowledge]  → END│
    │     ├─ web_search    → [web_search] → END│
    │     └─ general_chat  → [general]    → END│
    └─────────────────────────────────────────┘
         ↓
    SSE 推送: tool_call → text → intent → done
         ↓
    异步持久化到数据库（ConversationService.save_message）
```

### 意图路由映射

| 意图标签 | 路由目标 | Agent 节点 |
|---------|---------|-----------|
| data_analysis | data | Data Agent |
| news_query | news | News Agent |
| knowledge_qa | knowledge | Knowledge Agent |
| web_search | web_search | Web Search Agent |
| general_chat（兜底） | general | General Agent |

---

## 四、各 Agent 实现详情

### 4.1 Router Agent（router.py）

- 调用 DeepSeek LLM 做五分类意图识别（temperature=0, max_tokens=20）
- LLM 调用失败或返回非法标签时，降级为 general_chat
- `route_intent()` 条件边函数返回下游节点名称

### 4.2 Data Agent（data_agent.py）

- 两步流程：
  1. 调用 `skills/data_analysis/tool.py` 的 `call_dify_workflow()` 获取 Dify 分析结果
  2. 将 Dify 结果 + 用户问题交给 DeepSeek 做二次解读（temperature=0.3）

### 4.3 News Agent（news_agent.py）

- 四步流程：
  1. LLM 从用户消息提取关键词和分类（temperature=0），不处理日期
  2. 程序通过正则解析相对日期（今天/昨天/近N天/本周/上周），计算 date_from/date_to
  3. `skills/news_digest/tool.py` 的 `query_news()` 执行参数化 SQL 查询 new_policy 表
  4. 查询结果交给 DeepSeek 生成简报（temperature=0.3）

### 4.4 Knowledge Agent（knowledge_agent.py）

- 三步流程：
  1. HTTP 调用 RAG 微服务检索知识库（POST /api/search，Top-5）
  2. 格式化参考资料（带来源文档名、页码、相关度）
  3. 将参考资料 + 用户问题交给 DeepSeek 生成回答（temperature=0.3，max_tokens=1500）
- 无结果时返回友好提示 + 操作建议

### 4.5 Web Search Agent（web_search_agent.py）

- 三步流程：
  1. 调用 SerpAPI Google 搜索，获取搜索结果
  2. LLM 从搜索结果中提取和总结关键信息
  3. 生成带来源链接的结构化回答

### 4.6 General Agent（general_agent.py）

- 兜底对话，在对话历史前拼接系统人设提示词
- 使用 DeepSeek 生成回复（temperature=0.7）

---

## 五、PDF 知识库 RAG 方案

### 5.1 架构设计

采用**独立微服务**架构，与主系统通过 HTTP 通信：

```
主系统 (Backend_v2 :8889)
    │
    │  HTTP POST /api/search
    ▼
RAG 服务 (rag-service :8090)
    ├── PyMuPDF       — PDF 文本提取
    ├── bge-base-zh   — 向量嵌入
    └── ChromaDB      — 向量存储与检索
```

**为什么独立部署而非嵌入主系统：**

| 原因 | 说明 |
|------|------|
| 资源隔离 | Embedding 模型吃 CPU/GPU，不应影响主系统的 LLM 推理 |
| 技术栈不同 | RAG 需要 PyTorch + sentence-transformers，主系统不需要 |
| 可独立扩展 | 知识文档量大时，只需扩容 RAG 服务 |
| 运维解耦 | RAG 可独立更新、重启，不影响对话功能 |
| 多系统集成 | 其他系统也能调用同一个 Knowledge API |

### 5.2 PDF 解析方案

针对 PPT 风格 PDF（有水印、深色背景、排版复杂）：

```
PDF 文件 → PyMuPDF 按页提取文本层
              ↓
         水印清洗（正则去除 MyLevis/知无不言/同城会）
              ↓
         空页过滤（文本 < 30 字符视为空页）
              ↓
         每页作为一个 chunk（保留语义完整性）
              ↓
         存入 ChromaDB（带 source/page/doc_title 元数据）
```

**为什么按页分块而非按字符数切分：**

PPT 每页是一个完整的知识单元（一个观点、一条政策、一个案例），强行按 500 字切分会破坏上下文。按页分块保留了语义完整性，且天然带有页码元数据方便溯源。

**为什么用 PyMuPDF 而非 OCR：**

PPT 转 PDF 通常保留了文本层，PyMuPDF 直接提取比 OCR 更快、更准确。仅当文本层缺失时（扫描件 PDF）才需要 OCR fallback（paddleocr）。

### 5.3 技术选型与原因

| 环节 | 选择 | 原因 |
|------|------|------|
| PDF 解析 | PyMuPDF (fitz) | 轻量（~5MB）、中文支持好、自带分页 |
| Embedding | bge-base-zh-v1.5 | 中文语义理解优秀，768 维，~200MB，本地部署无网络延迟 |
| 向量库 | ChromaDB | 嵌入式零运维、cosine 相似度、支持元数据过滤 |
| API 框架 | FastAPI | 与主系统技术栈一致，异步性能好 |

**为什么不选某些方案：**

| 方案 | 不选原因 |
|------|---------|
| LangChain DocumentLoader | 封装过度，对 PPT 类型 PDF 的水印无能为力 |
| Unstructured.io | 太重，依赖多，对 PPT 风格 PDF 没有优势 |
| Milvus | 10 万条以内数据杀鸡用牛刀 |
| LlamaIndex | 好用但不必要，RAG 逻辑简单时引入会增加复杂度 |
| OpenAI Embedding | 中文效果不如 bge，且有网络延迟和费用 |
| bge-large-zh-v1.5 | 1024 维精度提升有限，base 版本性价比更高 |

### 5.4 RAG 服务 API

| 方法 | 路径 | 功能 |
|------|------|------|
| POST | /api/upload | 上传 PDF，解析并入库 |
| POST | /api/search?query=xxx&top_k=5 | 向量检索知识库 |
| GET | /api/documents | 列出所有文档 |
| DELETE | /api/document/{doc_title} | 删除指定文档 |
| GET | /api/health | 健康检查 |

---

## 六、数据库设计

### 6.1 业务表

#### users 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK | 主键 |
| username | String(50) | 唯一 |
| email | String(100) | 唯一 |
| password_hash | String(255) | bcrypt 哈希 |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间（自动刷新） |
| last_login | DateTime | 最后登录 |
| status | String(20) | active/disabled |

#### conversations 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK | 主键 |
| user_id | Integer FK | 外键到 users.id（级联删除） |
| title | String(100) | 会话标题 |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |
| status | String(20) | ongoing/closed |
| dialogue_type | Enum(DialogueType) | NORMAL/DATA_ANALYSIS/NEWS_QUERY/KNOWLEDGE_QA/WEB_SEARCH |

#### messages 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK | 主键 |
| conversation_id | Integer FK | 外键到 conversations.id（级联删除） |
| sender | String(50) | user/assistant |
| content | Text | 消息内容 |
| created_at | DateTime | 发送时间 |
| message_type | String(20) | text/image 等 |

#### new_policy 表（每日资讯）

| 字段 | 类型 | 说明 |
|------|------|------|
| policy | String(50) | 资讯分类（联合主键之一） |
| link | String(500) | 原文链接 |
| date | Date | 发布日期（联合主键之一） |
| title | String(500) | 资讯标题 |
| content | Text | 资讯正文 |
| impact | Text | 影响分析 |
| suggestions | Text | 应对建议 |

### 6.2 数据库连接

- **数据库**: MySQL（库名 `myai_hub`）
- **驱动**: aiomysql（异步）
- **连接串**: `mysql+aiomysql://root:root@localhost:3306/myai_hub`
- **连接池**: pool_size=5, max_overflow=10
- **ORM 基类**: `Base = declarative_base()`
- **会话工厂**: `AsyncSessionLocal`，`expire_on_commit=False`

---

## 七、API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /health | 健康检查 |
| POST | /api/register | 用户注册 |
| POST | /api/token | 用户登录，返回 JWT |
| GET | /api/users/me | 获取当前用户信息（需 JWT） |
| POST | /api/conversations | 创建新会话 |
| POST | /api/chat | 聊天接口（SSE 流式推送） |

### /api/chat SSE 推送格式

```
data: {"type": "tool_call", "tool": "...", "status": "running/done/error"}
data: {"type": "text", "content": "..."}
data: {"type": "intent", "intent": "..."}
data: {"type": "done"}
```

---

## 八、Skills 技能包架构

### 设计模式

- `BaseSkill` 抽象基类：定义 `name`、`get_tools()`、`get_system_prompt()` 接口
- `SkillRegistry` 单例注册中心：管理所有技能包的注册与检索
- 每个技能包由 `tool.py`（工具函数）和 `prompts.py`（提示词模板）组成

### 技能包状态

| 技能包 | 状态 | 说明 |
|--------|------|------|
| data_analysis | 已实现 | 通过 httpx 调用 Dify Chat Messages API |
| news_digest | 已实现 | 参数化 SQL 查询 new_policy 表 |
| knowledge_qa | 已实现 | HTTP 调用 RAG 微服务向量检索 |
| web_search | 已实现 | SerpAPI Google 搜索 + LLM 总结 |

---

## 九、配置项（.env）

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| DEEPSEEK_API_KEY | DeepSeek API 密钥 | 必填 |
| DEEPSEEK_BASE_URL | DeepSeek API 地址 | 必填 |
| DEEPSEEK_MODEL | DeepSeek 模型名 | 必填 |
| DIFY_BASE_URL | Dify 平台地址 | 必填 |
| DIFY_API_KEY | Dify API 密钥 | 必填 |
| SERPAPI_KEY | SerpAPI 密钥 | 必填 |
| SEARCH_RESULT_COUNT | 搜索结果数量 | 10 |
| DB_HOST | MySQL 主机 | localhost |
| DB_PORT | MySQL 端口 | 3306 |
| DB_USER | MySQL 用户 | root |
| DB_PASSWORD | MySQL 密码 | root |
| DB_NAME | 数据库名 | myai_hub |
| REDIS_HOST | Redis 主机 | localhost |
| REDIS_PORT | Redis 端口 | 6379 |
| REDIS_DB | Redis 数据库编号 | 0 |
| REDIS_PASSWORD | Redis 密码 | "" |
| SECRET_KEY | JWT 密钥 | your-secret-key |
| ALGORITHM | JWT 算法 | HS256 |
| ACCESS_TOKEN_EXPIRE_MINUTES | JWT 过期时间（分钟） | 30 |
| RAG_SERVICE_URL | RAG 微服务地址 | http://localhost:8090 |

---

## 十、关键设计决策

### 10.1 资讯查询：Function Calling 而非 Text2SQL

- 单表查询场景，LLM 提取参数 + 程序计算日期 → 后端拼 SQL 更精准安全
- 参数化查询防 SQL 注入，关键词走 LIKE 模糊匹配
- 日期由程序解析（今天/昨天/本周/上周），不依赖 LLM 计算，避免日期计算错误

### 10.2 News Agent 四步流程

1. LLM 提取关键词和分类（temperature=0，保证确定性）
2. 程序解析相对日期（正则匹配，不依赖 LLM）
3. 参数化 SQL 查询数据库
4. LLM 总结查询结果（temperature=0.3，忠于数据）

### 10.3 RAG 独立微服务

- 资源隔离：Embedding 模型（PyTorch）吃 CPU/GPU，不拖慢主系统
- 技术栈解耦：主系统不需要装 torch/sentence-transformers
- 可独立部署到 GPU 机器，主系统只需 httpx 调 HTTP 接口

### 10.4 统一 LLM 客户端

所有 Agent 共享 `core/llm_client.py` 中的 AsyncOpenAI 单例：
- AsyncOpenAI 内部维护 httpx 连接池，单例复用 TCP 连接
- 异步客户端天然支持并发，每个请求是独立 coroutine，数据不串
- 多人同时对话不受影响，瓶颈在 DeepSeek API rate limit 而非客户端数量

### 10.5 SSL 修复

Windows 下 SSL 证书信任链缺失，`run.py` 和 `init_db.py` 中均 patch 了 `ssl.create_default_context`，使用 certifi 证书。

---

## 十一、关于 Redis 缓存层

**当前状态**：Redis 已配置但尚未使用。

**是否有必要加入：**

| 场景 | 是否需要 Redis | 原因 |
|------|---------------|------|
| LLM 调用结果缓存 | 当前不需要 | 用户对话是开放式的，相同 query 复现率极低，缓存命中率差 |
| SerpAPI 搜索结果缓存 | 有价值 | 短时间内相同关键词搜索结果相同，缓存可节省 API 费用 |
| RAG 检索结果缓存 | 有价值 | 相同问题检索结果不变，缓存可跳过 Embedding 计算 |
| 会话上下文缓存 | 当前不需要 | 对话历史已在 MySQL 中，单用户并发低 |

**结论：当前阶段不急于加入 Redis 缓存。** 原因：
1. 系统刚起步，用户量小，不存在性能瓶颈
2. LLM 调用是主要耗时（1-3秒），缓存 LLM 结果的命中率极低
3. SerpAPI 和 RAG 的缓存可以在后续遇到性能问题时再加，改动量小
4. 引入缓存会增加系统复杂度（缓存失效、一致性等问题）

**如果后续要加，优先缓存 SerpAPI 搜索结果：**
- key: `serp:{hash(query)}`
- TTL: 1 小时（资讯类信息时效性强）
- 命中时直接返回，节省 SerpAPI 调用费用

---

## 十二、关于 MCP 服务集成

**当前状态**：mcp 包已引入依赖，尚未实现。

**MCP（Model Context Protocol）是什么：**

Anthropic 提出的标准协议，让 LLM 以统一接口发现和调用外部工具。类似于给 AI 定义了一套"USB 接口标准"——任何符合 MCP 规范的工具都可以被 LLM 自动发现和调用。

**如果实现，架构如下：**

```
用户提问
    ↓
Router Agent（意图识别）
    ↓
Tool-Using Agent（带 MCP 工具调用能力）
    ├── MCP Tool: search_news      → 资讯查询
    ├── MCP Tool: search_knowledge → 知识库检索
    ├── MCP Tool: web_search       → 联网搜索
    ├── MCP Tool: analyze_data     → 数据分析
    └── MCP Tool: ...（未来可扩展）
    ↓
LLM 根据问题自动选择工具 → 调用 → 整合结果 → 回答
```

**与当前 LangGraph 硬编码路由的区别：**

| 维度 | 当前方案（LangGraph 条件边） | MCP 方案 |
|------|---------------------------|---------|
| 路由方式 | Router 先分类，再硬编码路由 | LLM 直接选择工具，动态决策 |
| 扩展性 | 新增 Agent 需改 router + workflow | 注册新 MCP Tool 即可，不改主逻辑 |
| 多工具组合 | 不支持（只能走一条路径） | 支持（LLM 可连续调用多个工具） |
| 复杂度 | 简单可控 | 较复杂，LLM 可能选错工具 |
| 适用场景 | 意图明确、路径单一 | 意图模糊、需要多步推理 |

**建议：**

当前阶段用 LangGraph 硬编码路由足够了——意图分类明确，每条路径独立。等以下情况出现时再考虑 MCP：
1. 需要多工具组合（如"查一下最近的物流政策，结合网上最新报道分析一下"）
2. 工具数量超过 10 个，硬编码路由维护困难
3. 需要外部系统动态注册工具

---

## 十三、已实现功能清单

| 功能 | 状态 | 说明 |
|------|------|------|
| Router 意图识别 | 已实现 | DeepSeek 五分类 |
| Data Agent | 已实现 | Dify + LLM 二次解读 |
| News Agent | 已实现 | LLM 提参 + 程序算日期 + SQL 查询 + LLM 简报 |
| Knowledge Agent | 已实现 | 调用 RAG 微服务 + LLM 基于参考资料回答 |
| Web Search Agent | 已实现 | SerpAPI 搜索 + LLM 总结 |
| General Agent | 已实现 | DeepSeek 直接对话 |
| SSE 流式推送 | 已实现 | tool_call / text / intent / done 四种事件 |
| 消息持久化 | 已实现 | MySQL 自动保存 + 标题自动生成 |
| 用户认证 | 已实现 | JWT 注册/登录/鉴权 |
| RAG 微服务 | 已实现 | PyMuPDF + bge + ChromaDB，独立部署 |
| 统一 LLM 客户端 | 已实现 | AsyncOpenAI 单例，全局共享 |

### 不接入的功能

| 功能 | 不接入原因 |
|------|-----------|
| AI 选图（Image Agent） | 业务优先级低，暂不实现 |
| 多表数据分析（Text2SQL） | 当前单表 Function Calling 已满足需求，多表复杂度高且表结构未确定 |
