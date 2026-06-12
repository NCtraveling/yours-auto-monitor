# Yours Auto Monitor

> 通用信息监控编排器 — 让任何 AI Agent 替你盯紧互联网。

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Yours Auto Monitor** 是一套跨 Agent 兼容的监控任务编排方案。无论你用的是 Claude Code、Codex、Kimi Code、Openclaw 还是 Hermes，都可以用它创建周期性信息监控任务：抓取网页、聚合多源信源、去重过滤、输出结构化摘要，并推送到你指定的渠道。

---

## 特性

- **跨 Agent 兼容** — 不绑定任何特定 AI Agent，Claude Code / Codex / Kimi Code / Openclaw / Hermes 均可使用
- **原生定时任务优先** — Openclaw / Hermes / Claude Code Desktop / Codex App / Kimi Work 默认使用 Agent 自身 scheduled tasks/cron tasks，让任务在管理列表可见
- **搜索矩阵** — 为每个监控实体配置多语言、多引擎搜索 query
- **多后端去重** — 支持 hindsight、mem0、agentmemory、飞书文档、本地文件五种去重方式
- **多渠道推送** — 飞书、企业微信、Telegram、QQ Bot、Webhook、Email、本地文件
- **IM 能力自动探测** — 检测 Agent 是否具备原生推送能力，无则引导安装 [cc-connect](https://github.com/chenhg5/cc-connect)
- **Dry Run 验证** — 任务创建前强制预跑，确保搜索质量和推送可用性
- **验收终点明确** — 试跑成功、用户确认 IM 收到、用户确认消息效果满意后才算完成

---

## 快速开始

### 1. 安装

将本仓库克隆或复制到你的 Agent skill 目录：

```bash
# 以 Hermes 为例（其他 Agent 请放入对应 skill 目录）
git clone https://github.com/yourname/yours-auto-monitor.git ~/.hermes/skills/yours-auto-monitor

# 或直接复制到项目 skill 目录
cp -r yours-auto-monitor ./skills/
```

### 2. 安装依赖工具（非必要，Agent会自主执行）

英文互联网搜索在三种工具里选一种即可：

```bash
# Brave Search CLI（推荐）
npm install -g brave-search
bx config set-key YOUR_BRAVE_API_KEY

# 或 Tavily
pip install tavily-python

# 或 firecrawl
npm install -g @mendable/firecrawl-js
# 或
pip install firecrawl-py
```

中文互联网内容搜索优先使用 Agent Reach。你的 Agent 会尝试自主安装，如同你发了下面的指令：

```text
帮我安装 Agent Reach：https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/install.md
```

如果你拒绝安装，skill 会 fallback 到当前 Agent 原生 `web_search`。

### 3. 配置 API Key（非必要，Agent会自主执行）

在项目根目录或 Agent 配置目录创建 `.env`：

```bash
# 英文搜索 provider（三选一）
BRAVE_API_KEY=your_brave_key
TAVILY_API_KEY=your_tavily_key
FIRECRAWL_API_KEY=your_firecrawl_key

# 推送渠道（按需配置）
WEBHOOK_URL=https://your-webhook.com/push
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_CHAT_ID=your_chat_id

# 去重后端（默认 local，可选 local / lark-cli / agentmemory / mem0 / hindsight）
DEDUP_BACKEND=local
```

获取 API Key：

- Brave: [获取 API Key（每月 1000 次查询免费）](https://api-dashboard.search.brave.com/app/keys)
- Tavily: [获取 API Key（每月 1000 免费 credits）](https://app.tavily.com/home)
- firecrawl: [获取 API Key（每月 1000 免费 credits）](https://www.firecrawl.dev/app/api-keys)

去重后端可选：

- `local` — 本地文件（默认，无需额外配置）
- `lark-cli` — 飞书文档/多维表格
- `agentmemory` — Agent 记忆层社区爆品（MCP 生态明星项目）[(本地部署)](https://www.agent-memory.dev/)
- `mem0` — AI记忆层顶流开源基础设施，[自主部署](https://github.com/mem0ai/mem0)或[云平台注册](https://app.mem0.ai/login)
- `hindsight` — Agent事后反思学习范式，[docker部署](https://github.com/vectorize-io/hindsight)或[注册](https://ui.hindsight.vectorize.io/signup)

### 4. 运行探测脚本（非必要，Agent会自主执行）

```bash
cd yours-auto-monitor
python3 scripts/env_probe.py
python3 scripts/channel_probe.py
python3 scripts/task_runtime_probe.py
```

### 5. 创建监控任务

告诉你的 Agent：

> "帮我监控全球肿瘤新药研发动态，重点关注罗氏、默沙东、BMS 三家药企，每周一和周四推送汇总到飞书。"

Openclaw 极简示例：

> "使用 yours-auto-monitor：基于 ./xxxx.md  ./xxxx.docx (需求文档) 创建每周监控任务，输出 Markdown，先发到本地文件；如果可用，再用 send 推送摘要。"

Agent 会按以下流程执行：

1. **Phase 0** — 澄清需求（主题、实体、维度、频率、渠道）
2. **Phase 1** — 映射信源，生成搜索矩阵 JSON
3. **Phase 2** — 检查工具链，补齐缺失依赖
4. **Phase 2.5** — 配置推送渠道，测试可用性
5. **Phase 3** — Dry Run 预跑，验证搜索质量和推送
6. **Phase 4** — 声明 Agent 调度能力：原生 scheduled tasks 优先；CLI 环境展示平台方案并等用户同意
7. **Phase 5** — 试跑任务，确认 IM 收到且消息效果满意

---

## 目录结构

```
yours-auto-monitor/
├── SKILL.md                      # Skill 定义文件（Agent 读取）
├── README.md                     # 本文档
├── scripts/
│   ├── env_probe.py              # 工具链 + API key 探测
│   ├── channel_probe.py          # IM 渠道能力探测
│   ├── task_runtime_probe.py     # Agent/平台定时任务能力探测
│   ├── dedup_check.py            # URL 去重（多后端）
│   └── test_push.py              # 推送渠道测试
├── templates/
│   └── result-card.html          # 任务创建成功可视化卡片
└── test_data/                    # 示例数据
```

---

## 配置详解

### 搜索工具

英文互联网搜索三选一，不需要全部安装：

| 工具 | 安装 | API Key | 适用场景 |
|------|------|---------|---------|
| Brave Search (`bx`) | `npm install -g brave-search` | `BRAVE_API_KEY` 或 `bx` 自身配置 | 快速网页/新闻搜索 |
| Tavily | `pip install tavily-python` | `TAVILY_API_KEY` | AI 搜索 + 内容提取 |
| firecrawl | `npm install -g @mendable/firecrawl-js` 或 `pip install firecrawl-py` | `FIRECRAWL_API_KEY` | 深度爬取单页全文 |

中文互联网内容搜索优先让用户批准安装 [Agent Reach](https://github.com/Panniantong/Agent-Reach)（聚合式 Agent 访问互联网方案），

用户拒绝时，fallback 到 Agent 原生 `web_search`。

### 推送渠道

| 渠道 | 环境变量 | 备注 |
|------|---------|------|
| Webhook | `WEBHOOK_URL` | 通用 HTTP POST |
| Telegram | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | |
| 飞书 | `LARK_APP_ID`, `LARK_APP_SECRET` 或 `FEISHU_WEBHOOK` | |
| 企业微信 | `WECOM_BOT_ID`, `WECOM_SECRET` 或 `WECOM_WEBHOOK` | |
| Email | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_TO` | |
| 本地文件 | 无需配置 | 写入 `./data/cron/output/` |

### 去重后端

| 后端 | 环境变量 | 安装 | 特点 |
|------|---------|------|------|
| `local` | `DEDUP_LOCAL_PATH` | 无需安装 | 默认，本地文件 |
| `hindsight` | — | Agent 内置 | 同会话短期记忆 |
| `mem0` | `MEM0_API_KEY` | `pip install mem0ai` | 跨会话长期记忆 |
| `agentmemory` | `AGENTMEMORY_DB_PATH` | `pip install agentmemory` | SQLite 本地存储 |
| `lark` | `LARK_DEDUP_DOC_TOKEN` | `npm install -g @larksuite/cli` | 飞书文档，团队协作 |

在 `.env` 中设置：

```bash
DEDUP_BACKEND=agentmemory
AGENTMEMORY_DB_PATH=./data/agentmemory.db
```

---

## 搜索矩阵格式

```json
{
  "task_name": "pharma-pipeline-tracker",
  "entities": [
    {
      "name": "罗氏制药",
      "name_en": "Roche",
      "queries": {
        "zh": ["罗氏制药 新药临床", "Roche 中国 获批"],
        "en": ["Roche oncology pipeline update", "Roche FDA approval"]
      },
      "direct_urls": ["https://www.roche.com/media/releases.htm"]
    }
  ],
  "cross_queries": {
    "zh": "肿瘤新药 本周 动态",
    "en": "oncology drug development this week"
  }
}
```

---

## 脚本使用

### env_probe.py — 探测工具链

```bash
python3 scripts/env_probe.py
python3 scripts/env_probe.py --env-file /path/to/.env
```

### channel_probe.py — 探测推送渠道

```bash
python3 scripts/channel_probe.py
python3 scripts/channel_probe.py --env-file /path/to/.env
```

### task_runtime_probe.py — 探测定时任务运行时

```bash
python3 scripts/task_runtime_probe.py
python3 scripts/task_runtime_probe.py --agent codex-cli
```

### dedup_check.py — 去重检查

```bash
python3 scripts/dedup_check.py --job-id pharma --urls "url1,url2,url3" --backend local
python3 scripts/dedup_check.py --job-id pharma --urls "url1,url2" --backend agentmemory --save
```

### test_push.py — 测试推送

```bash
python3 scripts/test_push.py --channel webhook --message "测试消息"
python3 scripts/test_push.py --channel email
python3 scripts/test_push.py --channel local
```

---

## 典型场景

### 场景 A：药企管线监控

- **实体**：罗氏、默沙东、BMS、阿斯利康等 10+ 药企
- **维度**：临床进展、交易动态、监管审批、财报
- **频率**：每周一、四 9:00
- **交付**：飞书 / 企业微信
- **信源**：Brave/Tavily/firecrawl 三选一 + 公司官网 + Agent Reach（如需公众号/微博）

### 场景 B：技术领域舆情监控

- **实体**："LLM reasoning", "agent framework", "MCP protocol"
- **维度**：论文发表、开源项目更新、融资新闻
- **频率**：每日
- **交付**：Telegram
- **信源**：arXiv + GitHub Trending + Hacker News + Brave/Tavily/firecrawl 三选一

### 场景 C：竞品价格/产品监控

- **实体**：竞品官网定价页、功能列表页
- **维度**：页面内容变化
- **频率**：每小时
- **交付**：本地文件 + Email
- **信源**：firecrawl + diff

---

## 跨 Agent 兼容性

| Agent | 原生定时任务 | 原生 IM | 推荐方案 |
|-------|-------------|---------|---------|
| Openclaw | ✅ | ✅ send | 定时任务用 Openclaw 原生列表；推送用 send |
| Hermes | ✅ | ✅ send_message | 定时任务用 Hermes cronjob；推送用 send_message |
| Claude Code Desktop | ✅ | ❌ | 定时任务用 Desktop Routines；推送用 cc-connect/Webhook |
| Codex App | ✅ | ❌ | 定时任务用 Scheduled Automations；推送用 cc-connect/Webhook |
| Kimi Work | ✅ | ✅ | 使用 Kimi Work 原生能力 |
| Claude Code CLI | ❌ 本地持久化 | ❌ | macOS launchd / Windows Task Scheduler / Linux systemd；推送用 cc-connect/Webhook |
| Kimi Code CLI | ❌ | ❌ | macOS launchd / Windows Task Scheduler / Linux systemd；推送用 cc-connect/Webhook |
| Codex CLI | ❌ | ❌ | macOS launchd / Windows Task Scheduler / Linux systemd；推送用 cc-connect/Webhook |
| 其他 | — | — | 先运行探测脚本；无原生能力时走平台原生调度 + Webhook/本地文件 |

安装配置 [cc-connect](https://github.com/chenhg5/cc-connect)（AI编程助手多平台远程桥接工具）：

🤖让你的 Agent：

```text
Follow https://raw.githubusercontent.com/chenhg5/cc-connect/refs/heads/main/INSTALL.md to install and configure cc-connect.
```

---

## 贡献

欢迎 Issue 和 PR。请确保：

1. 不引入 Agent 特定的硬编码路径
2. 文档不得指向已删除的搜索聚合脚本用法
3. 更新 SKILL.md 和 README.md 文档

---

## License

MIT License — 详见 [LICENSE](LICENSE) 文件。
