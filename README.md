# Yours Auto Monitor

> 通用信息监控编排器 — 让任何 AI Agent 替你盯紧互联网。

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
|[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

跨 Agent 兼容的监控任务编排方案。Claude Code、Codex、Kimi Code、Openclaw、Hermes 均可用。支持搜索矩阵、多后端去重、两种下发方式、多渠道推送、Dry Run 验证、验收终点确认。

---

## 特性

- **跨 Agent 兼容** — 不绑定任何特定 AI Agent
- **原生定时任务优先** — Hermes / Openclaw / Claude Code Desktop / Codex App / Kimi Work 默认用 Agent 自身调度能力
- **搜索矩阵** — 每个实体配多语言、多引擎搜索 query
- **多后端去重** — local / hindsight / mem0 / agentmemory / lark-cli 五选一
- **两种下发方式** — `direct`（Agent IM / cc-connect / Webhook 直推）或 `doc_link`（lark-cli 存飞书文档后推摘要+URL）
- **多渠道推送** — 飞书 / 企业微信 / Telegram / QQ Bot / 个人微信 / Webhook / Email / 本地文件
- **客观 R&D 简报** — 纯客观学术中立格式，五分类法，每条带直接新闻链接
- **IM 能力自动探测** — 检测 Agent 推送能力，无则引导安装 cc-connect
- **Dry Run 验证** — 任务创建前强制预跑
- **验收终点** — 试跑成功 + 用户确认收到 + 用户确认满意

---

## 快速开始

### 1. 安装

```bash
# 自动：
## 告诉你的Agent：
帮我安装这个skill：https://github.com/yourname/yours-auto-monitor.git

# 手动：克隆到 Agent skill 目录
git clone https://github.com/yourname/yours-auto-monitor.git ~/{.agent}/skills/yours-auto-monitor
```

### 2. 安装依赖（非必要，Agent 自主执行）

英文互联网搜索三选一：

```bash
# Brave Search CLI（推荐）
npm install -g brave-search
bx config set-key YOUR_BRAVE_API_KEY

# 或 Tavily
pip install tavily-python

# 或 firecrawl
npm install -g @mendable/firecrawl-js
```

中文互联网内容搜索优先用 Agent Reach。Agent 会自主请求安装，拒绝时 fallback 到原生 `web_search`。

可选：飞书文档下发方式需要 [lark-cli](https://github.com/larksuite/cli/blob/main/README.zh.md)：

```bash
npm install -g @larksuite/cli
lark-cli auth login
```

### 3. 配置 API Key（非必要，Agent 自主执行）

```bash
# 英文搜索 provider（三选一）
BRAVE_API_KEY=your_brave_key
TAVILY_API_KEY=your_tavily_key
FIRECRAWL_API_KEY=your_firecrawl_key

# 推送渠道（按需配置）
WEBHOOK_URL=https://your-webhook.com/push

# 去重后端（默认 local）
DEDUP_BACKEND=local
```

API Key 获取：

- [Brave](https://api-dashboard.search.brave.com/app/keys)（每月 1000 次免费）
- [Tavily](https://app.tavily.com/home)（每月 1000 免费 credits）
- [firecrawl](https://www.firecrawl.dev/app/api-keys)（每月 1000 免费 credits）

### 4. 运行探测脚本（非必要，Agent 自主执行）

```bash
cd yours-auto-monitor
python3 scripts/env_probe.py
python3 scripts/channel_probe.py
python3 scripts/task_runtime_probe.py
```

### 5. 创建监控任务

告诉你的 Agent：

> "帮我监控全球肿瘤新药研发动态，重点关注罗氏、默沙东、BMS，每周一推送飞书。"

Agent 按 Phase 0→5 完整流程走：需求澄清 → 信源映射 → 工具检查 → 渠道+下发方式配置 → Dry Run → 创建任务 → 验收。

---

## 下发方式

任务执行后怎么把结果送到用户面前，二选一：

| 方式 | 说明 | 何时用 |
|------|------|--------|
| `direct` | Agent 原生 IM / cc-connect / Webhook 直接推送消息 | 短摘要、一行式输出 |
| `doc_link` | lark-cli 创建飞书云文档（公开读）→ 推送摘要+文档链接 | 报告 > 4KB 或客观 R&D 简报格式 |

`doc_link` 下发方式与 `direct` 并列可选。Agent 在 Phase 2.5 询问用户选择，长报告时主动推荐 `doc_link`。

**doc_link 链路**：搜索 → 去重 → 生成简报 → `lark-cli docs +create`（markdown）→ `lark-cli drive permission.public patch`（设公开读）→ 提取摘要 → 向指定信道推送「摘要 + 文档链接」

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
├── references/
│   └── path-pitfalls.md          # 路径中立性陷阱速查
└── results.tsv                   # Darwin Skill 优化历史
```

---

## 配置详解

### 搜索工具

英文互联网搜索三选一：

| 工具 | 安装 | API Key | 适用 |
|------|------|---------|------|
| Brave Search (`bx`) | `npm install -g brave-search` | `BRAVE_API_KEY` | 快速网页/新闻搜索 |
| Tavily | `pip install tavily-python` | `TAVILY_API_KEY` | AI 搜索 + 内容提取 |
| firecrawl | `npm install -g @mendable/firecrawl-js` | `FIRECRAWL_API_KEY` | 深度爬取单页全文 |

中文搜索优先让 Agent 安装 Agent Reach；拒绝时 fallback 到原生 `web_search`。

### 推送渠道

| 渠道 | 环境变量 | 备注 |
|------|---------|------|
| Webhook | `WEBHOOK_URL` | 通用 HTTP POST |
| Telegram | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | |
| 飞书 | `LARK_APP_ID`, `LARK_APP_SECRET` 或 `FEISHU_WEBHOOK` | |
| 企业微信 | `WECOM_BOT_ID`, `WECOM_SECRET` 或 `WECOM_WEBHOOK` | |
| Email | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_TO` | |
| 本地文件 | 无需配置 | 写入 cron output 目录 |

### 去重后端

| 后端 | 安装 | 特点 |
|------|------|------|
| `local`（默认） | 无需安装 | 本地文件 |
| `hindsight` | Agent 内置 | 同会话短期记忆 |
| `mem0` | `pip install mem0ai` | 跨会话长期记忆 |
| `agentmemory` | `pip install agentmemory` | SQLite 本地存储 |
| `lark` | `npm install -g @larksuite/cli` | 飞书文档，团队协作 |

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

```bash
# 探测工具链
python3 scripts/env_probe.py [--env-file /path/to/.env]

# 探测推送渠道
python3 scripts/channel_probe.py [--env-file /path/to/.env]

# 探测定时任务运行时
python3 scripts/task_runtime_probe.py [--agent codex-cli]

# 去重检查
python3 scripts/dedup_check.py --job-id pharma --urls "url1,url2" --backend local [--save]

# 测试推送
python3 scripts/test_push.py --channel webhook --message "测试消息"
```

---

## 典型场景

### 场景 A：药企管线监控

- 实体：罗氏、默沙东、BMS 等 10+ 药企
- 维度：临床进展、交易动态、监管审批、财报
- 频率：每周一/四 9:00
- 交付渠道：飞书 / 企业微信
- 下发方式：direct
- 信源：Brave/Tavily/firecrawl 三选一 + 公司官网

### 场景 B：技术领域舆情监控

- 实体："LLM reasoning", "agent framework", "MCP protocol"
- 维度：论文发表、开源项目更新、融资新闻
- 频率：每日
- 交付渠道：Telegram
- 下发方式：direct
- 信源：arXiv + GitHub Trending + Hacker News

### 场景 C：竞品价格/产品监控

- 实体：竞品官网定价页
- 维度：页面内容变化
- 频率：每小时
- 交付渠道：本地文件 + Email
- 下发方式：direct
- 信源：firecrawl + diff

### 场景 D：竞品动态周报（文档链接下发）

- 实体：国内外竞品公司
- 维度：产品发布 / 临床数据 / 融资合作 / 监管获批 / 学术发表
- 频率：每周一
- 交付渠道：企业微信
- 下发方式：doc_link
- 输出格式：客观 R&D 简报
- 链路：搜索 → 去重 → 生成简报 → lark-cli 创建飞书文档（公开读）→ 提取摘要 → 企微推送「摘要 + 文档链接」

---

## 跨 Agent 兼容性

| Agent | 原生定时任务 | 原生 IM | 推荐方案 |
|-------|-------------|---------|---------|
| Openclaw | ✅ | ✅ send | 原生调度 + send 推送 |
| Hermes | ✅ | ✅ send_message | Hermes cronjob + send_message |
| Claude Code Desktop | ✅ | ❌ | Desktop Routines + cc-connect/Webhook |
| Codex App | ✅ | ❌ | Scheduled Automations + cc-connect/Webhook |
| Kimi Work | ✅ | ✅ | 原生能力 |
| Claude Code CLI | ❌ | ❌ | launchd / Task Scheduler / systemd + cc-connect |
| Kimi Code CLI | ❌ | ❌ | 同上 |
| Codex CLI | ❌ | ❌ | 同上 |

无原生 IM 能力时，安装 [cc-connect](https://github.com/chenhg5/cc-connect)：

```text
Follow https://raw.githubusercontent.com/chenhg5/cc-connect/refs/heads/main/INSTALL.md to install and configure cc-connect.
```

---

## 贡献

欢迎 Issue 和 PR。请确保：

1. 不引入 Agent 特定的硬编码路径（用 `{agent}` 占位符）
2. 文档不引用已删除的搜索聚合脚本
3. 更新 SKILL.md 和 README.md
4. 异常表保持三段式（触发 → 一线修复 → 仍失败兜底）

---

## License

MIT License — 详见 [LICENSE](LICENSE) 文件。
