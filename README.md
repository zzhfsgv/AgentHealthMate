# AgentHealthMate — 自然语言驱动的个人健康数据分析 Agent

<p align="center">
  <strong>基于 LangGraph + FastAPI 的个人健康数据分析系统</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-green" />
  <img src="https://img.shields.io/badge/LangGraph-Agent-orange" />
  <img src="https://img.shields.io/badge/SQLAlchemy-Async-red" />
  <img src="https://img.shields.io/badge/Status-Developing-yellow" />
</p>

## 1. 项目简介

AgentHealthMate 是一个基于大语言模型和 LangGraph 构建的个人健康数据分析 Agent。

用户可以通过自然语言提出健康数据查询需求，例如：

- 最近一个月的平均睡眠时长是多少？
- 最近一周的体重有什么变化？
- 帮我统计最近一个月的运动情况。
- 分析一下最近一段时间的心率记录。

系统通过大模型识别用户查询意图，提取数据类型和时间范围，再调用后端健康数据服务获取对应记录，最后结合实际查询结果生成自然语言分析回答。

项目重点探索 **如何将大模型的自然语言理解能力与确定性的后端数据查询服务结合**，构建可控、可验证的 Agent 工作流。

## 2. 核心功能

### 自然语言健康数据分析

支持以下健康数据类型：

| 数据类型 | 支持内容 |
|---|---|
| 睡眠数据 | 睡眠时长、睡眠质量 |
| 体重数据 | 体重记录、体重变化 |
| 运动数据 | 运动类型、运动时长、消耗热量 |
| 心率数据 | 心率记录 |
| 健康汇总 | 多维度健康数据统计 |

### Agent 意图识别

通过大模型解析用户问题，提取结构化查询条件：

- `data_types`：需要查询的数据类型
- `start_date`：查询开始日期
- `end_date`：查询结束日期
- `analysis_type`：汇总、趋势或明细分析

使用 Pydantic 定义 `HealthQueryIntent`，对模型输出进行结构化校验，并对显式数据类型和日期表达进行规则修正。

### 健康数据查询与统计

通过 `HealthService` 封装健康数据查询逻辑：

- 基于 SQLAlchemy AsyncSession 实现异步数据库查询。
- 根据用户 ID 隔离不同用户的健康记录。
- 支持指定日期范围查询。
- 对睡眠、体重、运动和心率数据进行汇总统计。
- 将数据库记录转换为可序列化的数据结构，供 Agent 后续处理。

### 基于实际数据生成回答

将用户问题、查询意图和数据库结果传递给大模型，生成自然语言分析结果。

回答过程遵循以下约束：

- 仅依据实际查询到的数据回答。
- 没有数据时明确告知用户。
- 数据不足时不强行推断。
- 不将相关性描述为因果关系。
- 不提供疾病诊断或治疗方案。

## 3. Agent 工作流

项目使用 LangGraph 的 `StateGraph` 构建健康数据分析工作流。

```mermaid
flowchart TD
    A([用户输入自然语言问题]) --> B[Analyze：意图识别]
    B --> C{意图识别成功？}
    C -->|否| E([返回错误信息])
    C -->|是| D[Fetch：查询健康数据]
    D --> F{数据查询成功？}
    F -->|否| E
    F -->|是| G[Answer：生成分析回答]
    G --> H([返回自然语言结果])
```

### 节点职责

| 节点 | 主要职责 |
|---|---|
| `analyze` | 调用大模型识别查询意图，提取数据类型和时间范围 |
| `fetch` | 根据结构化意图调用 HealthService 查询数据库 |
| `answer` | 将查询结果交给大模型，生成自然语言回答 |

### 状态流转

通过 `HealthAgentState` 在节点之间传递上下文：

```python
class HealthAgentState(TypedDict, total=False):
    user_id: str
    question: str
    history: list[tuple[str, str]]

    intent: HealthQueryIntent
    health_data: dict[str, Any]

    answer: str
    status: HealthAgentStatus
    error: str
```

通过条件边根据节点执行状态决定后续流程，避免意图识别或数据查询失败后继续执行无效节点。

## 4. 技术架构

```text
Frontend
   │
   │ HTTP / SSE
   ▼
FastAPI Backend
   │
   ├── Routers
   │     ├── Authentication
   │     ├── Connections
   │     └── Sessions
   │
   ├── Services
   │     ├── AuthService
   │     ├── SessionService
   │     └── HealthService
   │
   ├── Agent
   │     ├── HealthAgentGraph
   │     ├── HealthAgentNodes
   │     ├── HealthAgentLLM
   │     └── HealthAgentState
   │
   └── Database
         ├── User
         ├── SleepRecord
         ├── WeightRecord
         ├── ExerciseRecord
         └── HeartRateRecord
```

## 5. 技术栈

| 模块 | 技术 |
|---|---|
| 后端框架 | Python、FastAPI |
| Agent 工作流 | LangGraph |
| 大模型调用 | LangChain、ChatOpenAI 兼容接口 |
| 数据校验 | Pydantic |
| ORM | SQLAlchemy 2.x |
| 数据库迁移 | Alembic |
| 数据库 | SQLite |
| 前端 | Next.js、React、TypeScript |
| 异步处理 | asyncio、AsyncSession |
| 测试 | pytest、pytest-asyncio |

## 6. 项目结构

```text
AgentHealthMate/
├── backend/
│   ├── app/
│   │   ├── adapters/       # 数据库适配器
│   │   ├── agent/          # Agent 工作流与节点
│   │   │   ├── health_graph.py
│   │   │   ├── health_nodes.py
│   │   │   ├── health_llm.py
│   │   │   └── health_state.py
│   │   ├── core/           # 配置、安全、日志与异常处理
│   │   ├── db/             # 数据库模型与连接
│   │   ├── routers/        # API 路由
│   │   └── services/       # 业务服务
│   │       └── health_service.py
│   ├── alembic/            # 数据库迁移
│   ├── scripts/            # 数据生成与辅助脚本
│   ├── tests/              # 自动化测试
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/               # Next.js 前端
├── architecture/           # 架构与设计文档
├── demo/                   # 项目演示视频
├── app.py                  # 原始 Streamlit 版本
├── graph.py                # 原始工作流
└── README.md
```

## 7. 本地运行

### 环境要求

- Python 3.12
- Node.js 18+
- 可用的大模型 API Key

### 7.1 启动后端

```powershell
cd backend

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

Copy-Item .env.example .env

python scripts/gen_keys.py
```

将密钥生成脚本输出的 `SECRET_KEY` 和 `ENCRYPTION_KEY` 填入 `.env`，并配置大模型参数。

后端配置项以 `app/core/config.py` 为准，包括：

```env
SECRET_KEY=your_secret_key
ENCRYPTION_KEY=your_fernet_key

APP_DATABASE_URL=sqlite+aiosqlite:///./querychat.db

OPENAI_API_KEY=your_api_key
LLM_BASE_URL=your_base_url
LLM_MODEL=deepseek-chat
```

启动服务：

```powershell
uvicorn app.main:get_app --factory --reload --port 8000
```

### 7.2 启动前端

打开新的终端：

```powershell
cd frontend

npm install
npm run dev
```

访问：

```text
http://localhost:3000
```

## 8. 测试

后端测试：

```powershell
cd backend
python -m pytest -q
```

前端类型检查与构建：

```powershell
cd frontend
npx tsc --noEmit
npm run build
```

## 9. 后续规划

- 完善健康数据分析与多轮对话体验。
- 增加 Prompt Injection 等 Agent 安全测试场景。
- 增加用户越权访问、异常参数等边界测试。
- 完善 Agent 执行日志与结构化安全分析记录。
- 优化 Agent 异常处理与测试评估体系。

> 以上为后续规划，不代表相关功能已经全部实现。

## 10. 项目说明

本项目用于个人健康数据管理与分析，不构成医疗诊断、治疗建议或专业医疗服务。

## License

本项目采用 GNU General Public License v3.0，详见 [LICENSE](LICENSE)。
