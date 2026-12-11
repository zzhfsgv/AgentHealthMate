# AgentHealthMate — 自然语言驱动的个人健康数据分析 Agent

<p align="center">
  <strong>基于 LangGraph + FastAPI 的个人健康数据分析系统</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-green" />
  <img src="https://img.shields.io/badge/LangGraph-Agent-orange" />
  <img src="https://img.shields.io/badge/SQLAlchemy-Async-red" />
  <img src="https://img.shields.io/badge/Tests-71%20passed-success" />
</p>

## 1. 项目简介

AgentHealthMate 是一个基于大语言模型和 LangGraph 构建的个人健康数据分析 Agent。

用户可以通过自然语言提出健康数据查询需求，例如：

- 最近一个月的平均睡眠时长是多少？
- 最近一周的体重有什么变化？
- 帮我统计最近一个月的运动情况。
- 分析一下最近一段时间的心率记录。

系统通过大模型识别用户查询意图，提取结构化查询条件，再调用后端健康数据服务获取对应记录，最后结合实际查询结果生成自然语言分析回答。

项目重点探索 **如何将大模型的自然语言理解能力与确定性的后端数据查询服务结合**，构建可控、可验证的 Agent 工作流。

## 2. 核心功能

### 2.1 自然语言健康数据分析

目前支持以下健康数据类型：

| 数据类型 | 支持内容 |
|---|---|
| 睡眠数据 | 睡眠时长、睡眠质量 |
| 体重数据 | 体重记录、体重变化 |
| 运动数据 | 运动类型、运动时长、消耗热量 |
| 心率数据 | 心率记录 |
| 健康汇总 | 多维度健康数据统计 |

### 2.2 Agent 意图识别

通过大模型解析用户问题，提取结构化查询条件：

- 数据类型：识别需要查询的健康数据类别。
- `start_date`：查询开始日期。
- `end_date`：查询结束日期。
- `analysis_type`：汇总、趋势或明细分析。

使用 Pydantic 定义 `HealthQueryIntent`，对模型输出进行结构化校验，并结合规则处理显式数据类型和日期表达。

### 2.3 健康数据查询与统计

通过 `HealthService` 封装健康数据查询逻辑：

- 基于 SQLAlchemy AsyncSession 实现异步数据库查询。
- 根据当前登录用户 ID 隔离不同用户的健康记录。
- 支持指定日期范围查询。
- 对睡眠、体重、运动和心率数据进行统计。
- 将数据库记录转换为可序列化的数据结构，供 Agent 后续处理。

### 2.4 基于实际数据生成回答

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
   │     ├── Sessions
   │     └── Health Data
   │
   ├── Services
   │     ├── AuthService
   │     ├── SessionService
   │     ├── ChatService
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

## 6. 项目目录结构

```text
QueryChat/
├── architecture/                 # 架构与设计文档
├── backend/                      # FastAPI 后端
│   ├── app/
│   │   ├── adapters/             # 数据库适配器
│   │   ├── agent/                # SQL Agent 与健康数据 Agent
│   │   │   ├── graph.py          # SQL Agent 工作流
│   │   │   ├── nodes.py          # SQL Agent 节点
│   │   │   ├── health_graph.py   # 健康数据 Agent 工作流
│   │   │   ├── health_nodes.py   # 健康数据 Agent 节点
│   │   │   ├── health_llm.py     # 健康数据 Agent 模型配置
│   │   │   └── health_state.py   # 健康数据 Agent 状态定义
│   │   ├── core/                 # 配置、安全与日志
│   │   ├── db/                   # 数据库模型与迁移
│   │   ├── routers/              # API 路由
│   │   │   ├── auth.py           # 用户认证
│   │   │   ├── connections.py    # 数据库连接管理
│   │   │   ├── sessions.py       # 会话与聊天接口
│   │   │   └── health.py         # 健康数据接口
│   │   └── services/             # 业务服务
│   ├── scripts/                  # 辅助脚本
│   ├── tests/                    # 后端测试
│   ├── alembic/                  # 数据库迁移
│   ├── .env.example              # 环境变量示例
│   └── requirements.txt          # Python 依赖
├── frontend/                     # Next.js 前端
│   └── src/
│       ├── app/                  # 页面与路由
│       ├── components/           # UI 组件
│       ├── hooks/                # 自定义 Hooks
│       └── lib/                  # API、类型与图表工具
├── demo/                         # 项目演示材料
├── app.py                        # 原始 Streamlit 版本入口
├── graph.py                      # 原始工作流入口
├── .gitignore
├── LICENSE
└── README.md
```

## 7. 本地运行

### 环境要求

- Python 3.12
- Node.js 18+
- 可用的大模型 API Key

### 7.1 启动后端

进入后端目录：

```powershell
cd backend

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

复制环境变量模板：

```powershell
Copy-Item .env.example .env
```

生成密钥：

```powershell
python scripts/gen_keys.py
```

将脚本输出的 `SECRET_KEY` 和 `ENCRYPTION_KEY` 填入 `.env`，并配置大模型参数。

环境变量示例：

```env
SECRET_KEY=your_random_secret_key
ENCRYPTION_KEY=your_fernet_key

APP_DATABASE_URL=sqlite+aiosqlite:///./agent_healthmate.db
DB_BOOTSTRAP=migrate

OPENAI_API_KEY=your_api_key
LLM_BASE_URL=your_base_url
LLM_MODEL=your_model_name
LLM_FAST_MODEL=your_fast_model_name
```

注意：

- `SECRET_KEY` 应使用随机生成的强密钥。
- `ENCRYPTION_KEY` 应使用 Fernet 生成的合法密钥。
- `LLM_BASE_URL` 根据实际模型服务商配置。
- `LLM_MODEL` 和 `LLM_FAST_MODEL` 应填写模型服务商支持的模型名称。
- 不要将真实 `.env` 文件或密钥提交到 Git。

启动后端：

```powershell
uvicorn app.main:get_app --factory --host 127.0.0.1 --port 8001
```

访问 API 文档：

```text
http://127.0.0.1:8001/docs
```

### 7.2 启动前端

打开新的终端，在项目根目录执行：

```powershell
cd frontend

npm install
```

配置后端地址和 Node.js 内存：

```powershell
$env:BACKEND_URL="http://127.0.0.1:8001"
$env:NODE_OPTIONS="--max-old-space-size=4096"
```

启动前端开发服务器：

```powershell
npm run dev
```

访问：

```text
http://localhost:3000
```

注意：启动前请确保后端服务已经运行。后端默认地址为 `http://127.0.0.1:8001`。

## 8. 测试

运行后端自动化测试：

```powershell
cd backend
python -m pytest -q
```

当前后端测试结果：

```text
71 passed
```

前端类型检查与构建：

```powershell
cd frontend
npx tsc --noEmit
npm run build
```

以上前端检查命令需要在完成前端依赖安装后执行。

## 9. 后续规划

- 完善健康数据分析与多轮对话体验。
- 增加 Prompt Injection 等 Agent 安全测试场景。
- 增加用户越权访问、异常参数等边界测试。
- 完善 Agent 执行日志与结构化安全分析记录。
- 优化 Agent 异常处理与测试评估体系。

以上为后续规划，不代表相关功能已经全部实现。

## 10. 项目说明

本项目用于个人健康数据管理与分析，不构成医疗诊断、治疗建议或专业医疗服务。

## License

本项目采用 GNU General Public License v3.0，详见 [LICENSE](LICENSE)。
