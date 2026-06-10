---
name: yours-auto-monitor
description: |
  通用信息监控编排器。根据用户需求，生成并托管周期性监控任务。
  负责吸收用户提供的 Markdown/目录资料、抓取网页、聚合信源、去重过滤、输出结构化摘要。
  若用户需求模糊，则逐条轮询澄清监控主题、信源、频率、交付渠道。
  支持检测缺失工具（firecrawl / Tavily / Brave Search）并引导用户配置 API key。
  触发词：监控任务、cron 监控、资料监控、Markdown 资料、信息跟踪、竞品追踪、舆情监控、periodic monitor、auto monitor、信息订阅。
---

# Cron Monitor Orchestrator

> **v2.0** — 通用信息监控编排器
> 跨 Agent 兼容：Claude Code、Codex、Kimi Code、Openclaw、Hermes 等
> 核心机制：Karpathy autoresearch（单一可编辑资产 + 双重评估 + 棘轮机制）
> + 本仓库 `search_runner.py` / `dedup_check.py` / `test_push.py` 的搜索矩阵、去重和推送验证策略

---

## 设计哲学

1. **需求澄清优先** — 用户意图模糊时，反复轮询直到监控目标、信源、频率、交付方式全部明确
2. **工具链自适应** — 检测到缺失 firecrawl / Tavily / Brave Search 等工具时，自动引导安装并配置 API key
3. **可复用基础设施** — 搜索矩阵、去重逻辑、输出格式、交付管道全部抽象为通用模板
4. **Agent 中立** — 不依赖任何特定 Agent 的专有 API 或文件路径，所有路径使用 `{agent}` 占位符
5. **人在回路** — 监控任务创建前必须经用户确认；每次运行结果可审阅后再决定是否保留

---

## 前提条件

运行本 skill 前，确保以下工具至少有一种可用。若缺失，Agent 须主动引导用户安装。

| 工具 | 用途 | 安装命令 | API Key 来源 |
|------|------|---------|-------------|
| **firecrawl** (Node CLI 或 Python) | 深度爬取网页内容 | `npm install -g @mendable/firecrawl-js` 或 `pip install firecrawl-py` | `{agent} 配置目录/.env` 中 `FIRECRAWL_API_KEY` 或 `FIRECRAWL_API_URL` |
| **Tavily API** (Python) | AI 搜索 + 内容提取 | `pip install tavily-python` | `{agent} 配置目录/.env` 中 `TAVILY_API_KEY` |
| **Brave Search** (`bx` CLI) | 快速网页/新闻搜索 | `npm install -g brave-search` | `{agent} 配置目录/.env` 中 `BRAVE_API_KEY` |
| **search_runner.py** | Brave + Tavily 聚合执行 | 已随本 skill 提供 | 复用上述 key |

### 检查脚本

```bash
# 从 skill 安装目录运行（不要硬编码路径）
cd {SKILL_DIR}
python3 scripts/env_probe.py
```

输出示例：
```
=== 工具链可用性检查 ===
firecrawl CLI: ✅ /opt/homebrew/bin/firecrawl
Tavily Python: ✅ tavily-python 0.7.23
Brave Search:  ✅ bx 1.2.3

=== API Key 状态 ===
FIRECRAWL_API_KEY: ✅ 已加载
TAVILY_API_KEY:    ✅ 已加载
BRAVE_API_KEY:     ❌ 未找到 → 请运行: bx config set-key YOUR_KEY
```

---

## IM 信道能力检测

本 skill 需要向用户推送监控结果。不同 Agent 的 IM 连接能力不同，按以下优先级检测：

### 检测流程

```
1. 检查 Agent 是否原生支持 send_message 或类似 IM 推送工具
   - Hermes: send_message 工具可用
   - Openclaw: send 命令
   - Claude Code: 需 cc-connect 插件
   - Kimi Code / Codex: 需 cc-connect 插件

2. 若原生不支持 IM 推送：
   a. 检查是否已安装 cc-connect: https://github.com/chenhg5/cc-connect
   b. 若未安装，引导用户安装 cc-connect
   c. 引导用户配置 cc-connect
   d. 配置后重新检测

3. 若 cc-connect 也不可用：
   a. 引导用户配置 Webhook 作为备选推送渠道
   b. 或选择仅本地输出（local file / email）
```

### cc-connect 安装指引

```bash
# 适用于 Claude Code、Kimi Code、Codex 等
npm install -g cc-connect
# 或
pip install cc-connect

# 配置 IM 连接（以飞书为例）
cc-connect config --provider feishu --app-id YOUR_APP_ID --app-secret YOUR_APP_SECRET
```

### 检测脚本

```bash
cd {SKILL_DIR}
python3 scripts/channel_probe.py
```

---

## 去重后端选择

本 skill 支持多种去重记录存储方式。Agent 须引导用户选择其中一种：

| 后端 | 类型 | 安装方式 | 适用场景 |
|------|------|---------|---------|
| **hindsight** | Agent 内置记忆 | 随 Agent 自带 | 同一会话内短期去重 |
| **mem0** | 开源记忆层 | `pip install mem0ai` | 跨会话长期记忆 |
| **agentmemory** | 开源记忆层 | `pip install agentmemory` | 跨会话长期记忆，SQLite 存储 |
| **lark-cli** | 飞书文档 | `npm install -g @larksuite/cli` | 团队协作，文档化记录 |
| **local** | 本地文件 | 无需安装 | 单机使用，简单可靠 |

### 选择流程

```
1. 向用户展示上表，询问偏好
2. 若用户选择 hindsight/mem0/agentmemory：
   a. 检查是否已安装
   b. 若未安装，引导安装并配置
   c. 测试读写是否正常

3. 若用户选择 lark-cli：
   a. 检查 lark-cli 是否已安装并登录
   b. 引导用户创建或指定一个飞书文档作为去重记录存储
   c. 记录文档 URL 或 token 到配置

4. 若用户选择 local（默认）：
   a. 确认本地存储路径（默认: {agent}/cron/output/{task_name}/processed_urls.txt）
   b. 确保目录可写
```

### 配置格式

去重后端配置写入 `{agent}/.env`：

```bash
# 选择一种后端
DEDUP_BACKEND=local          # 可选: hindsight, mem0, agentmemory, lark, local

# local 后端路径（可选，默认见上）
DEDUP_LOCAL_PATH={agent}/cron/output/{task_name}/processed_urls.txt

# mem0 / agentmemory 配置
MEM0_API_KEY=your_key        # 若使用 mem0 云服务
AGENTMEMORY_DB_PATH={agent}/data/agentmemory.db

# lark 后端配置
LARK_DEDUP_DOC_TOKEN=doc_token_here
LARK_DEDUP_TABLE_ID=table_id_here
```

---

## 工作流程

### Phase 0A: 用户资料吸收（用户给出文件或目录时先执行）

输入：用户引用的 `.md` / `.txt` / `.csv` / `.json` 文件，或包含这些文件的目录。

输出：一份归一化的监控需求摘要，必须使用固定字段：`task_name`、`topic`、`entities`、`columns`、`direct_urls`、`wechat_sources`、`platform_sources`、`cross_queries`、`known_frequency`、`known_delivery`、`known_output_format`、`dedup_backend`、`missing_fields`、`conflicts`。

```
1. 列出用户给出的所有文件；目录输入按文件名排序读取，忽略隐藏文件和备份文件。
2. 从资料中提取并合并四类信息：
   a. 实体清单：公司、产品、公众号、关键词；保留中英文别名和优先级。
   b. 栏目/维度：临床进展、交易动态、监管审批、学术突破、早筛/诊断等。
   c. 信源清单：URL、数据库、监管机构、交易所、会议、公众号、行业媒体。
   d. 运行约束：频率、交付渠道、输出格式、排除规则、语言。
3. 将文件名作为语义线索：
   - `栏目说明.md` → `columns` 和输出栏目模板
   - `信源清单.md` → `direct_urls` / `wechat_sources` / `platform_sources`，按下方分类表拆分
   - `重点关注*名单.md` / `药企名单*.md` → `entities` 和 priority
   - 单文件中出现的“网页抓取关键词” → `cross_queries`
   - 单文件中出现的“公众号名称” → `wechat_sources`，不得伪造 URL
4. 对照 Phase 0 九项清单，只追问 `missing_fields`；资料中已经明确的信息不得重复询问。
5. 若资料冲突，列出冲突字段、冲突来源文件和候选值，让用户选择；不得自行吞掉冲突。
6. 若用户明确要求“搜索矩阵设计/预览”，在 Phase 0A 输出 `matrix_preview`，只包含 query 模板、信源分组和示例条目；不得写文件、不得运行工具、不得创建任务。
7. 若用户允许落盘且当前环境可写，将确认后的摘要保存为 `{agent}/scripts/{task_name}_brief.md`；用户要求只预览或不改文件时，不写任何文件。
```

信源分类规则：

| 输入形态 | 归一化字段 | 处理规则 |
|---|---|---|
| `http://` / `https://` URL | `direct_urls` | 保留 URL、名称、类型、更新频率；后续用 `firecrawl` / `curl` / 数据库页面监控 |
| `微信公众号搜索：X`、`公众号名称`、无 URL 的公众号 | `wechat_sources` | 只保留账号名和栏目角色；生成“账号名 + 关键词 + 时间限定词”query；不得写入 `direct_urls` |
| 微博号、交易平台内账号、数据库入口但无具体 URL | `platform_sources` | 保留平台名、账号/入口名、检索方式；后续用平台搜索或用户提供的 URL 补全 |
| “网页抓取关键词”、疾病/技术/产品关键词 | `cross_queries` | 按主题分组，不作为实体；用于全局 query 和实体 query 模板 |
| 公司/产品/药物/靶点名单 | `entities` | 保留原名、英文别名、类别、priority、来源文件 |

资料吸收摘要模板：
```markdown
# {task_name} 监控需求摘要

- 主题：{topic}
- 重点实体：{entities_count} 个，按 priority 分组
- 栏目：{columns}
- 直接 URL：{direct_urls_count} 个
- 公众号：{wechat_sources_count} 个
- 平台内信源：{platform_sources_count} 个
- 全局关键词：{cross_queries_count} 组
- 已明确：频率={known_frequency}；交付={known_delivery}；输出={known_output_format}；去重={dedup_backend}
- 待确认：{missing_fields}
- 冲突：{conflicts}
```

🔴 **CHECKPOINT · 🛑 STOP**：资料吸收完成后，展示摘要和待确认项；用户确认或补齐缺口后再进入 Phase 1。

### Phase 0: 需求澄清（必须完成，不可跳过）

若用户没有提供可解析资料，或 Phase 0A 后仍存在缺口，按以下清单逐条确认。资料中已经明确的字段直接填入，不重复追问：

| # | 确认项 | 示例回答 |
|---|--------|---------|
| 1 | **监控主题**是什么？ | "全球肿瘤新药研发动态"、"AI 芯片行业融资" |
| 2 | **目标实体**清单？ | 药企名单、创业公司列表、关键词集合 |
| 3 | **监控维度**？ | 临床进展、交易动态、监管审批、财报、技术突破 |
| 4 | **信源偏好**？ | 学术期刊、监管机构、行业媒体、公司公告、社交媒体 |
| 5 | **更新频率**？ | 实时、每日、每周一/四、每月 |
| 6 | **交付渠道**？ | 飞书、企业微信、Telegram、邮件、本地文件、Webhook |
| 7 | **输出格式**？ | 一行一条摘要、Markdown 报告、结构化表格 |
| 8 | **排除规则**？ | 旧闻重发、股价波动、纯广告 |
| 9 | **语言**？ | 中文为主、英文为主、双语 |

🔴 **CHECKPOINT · 🛑 STOP**：Phase 0 完成后，向用户复述完整监控方案，确认无误再进入 Phase 1。

### Phase 1: 信源映射

根据用户确认的信源偏好，将抽象需求映射到具体 URL / API / 搜索 query：

```
1. 列出所有候选信源
2. 为每个实体（公司/关键词）设计搜索矩阵：
   - 中文搜索 query（用于 Brave bx web/news）
   - 英文搜索 query（用于 Tavily / firecrawl）
   - 直接监控 URL（官网新闻页、投资者关系页）
   - 公众号或无 URL 信源：生成“公众号名 + 关键词 + 时间限定词”的搜索 query，不写入 direct_urls
3. 将搜索矩阵保存到 {agent}/scripts/{task_name}_matrix.json
```

搜索矩阵示例：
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

### Phase 2: 工具链检查与补齐

```
1. 运行 env_probe.py 扫描现有工具
2. 若缺失工具：
   a. 向用户说明缺失什么、为什么需要、如何安装
   b. 提供一键安装命令（见「前提条件」表格）
   c. 引导用户获取 API key 并写入 {agent}/.env
3. 按任务类型判断是否通过：
   - 搜索型监控：`bx` 可用，或 `tavily-python` + `TAVILY_API_KEY` 可用
   - 固定 URL / 单页深抓：`search_runner.py` 路径要求 `firecrawl` CLI + `FIRECRAWL_API_KEY` 或 `FIRECRAWL_API_URL` 可用
   - 以上均不可用 → 不通过，继续补齐工具
4. 安装或配置完成后重新探测，确认至少一个采集路径通过
```

🔴 **CHECKPOINT · 🛑 STOP**：工具链齐全后，告知用户当前可用工具清单，确认无误再进入 Phase 2.5。

### Phase 2.5: 推送渠道配置（不可跳过）

```
1. 运行 channel_probe.py 扫描已连接的 IM 频道
2. 向用户展示可用渠道清单，让其选择（可多选）：
   - 飞书 / 企业微信 / 个人微信 / Telegram / QQ Bot
   - Webhook（自定义 HTTP POST）
   - 本地文件 / Email
3. 对未配置的渠道：
   a. 展示配置指引（环境变量名、获取方式）
   b. 引导用户写入 {agent}/.env
   c. 重新探测确认
4. 若用户选择 Webhook：
   a. 收集 webhook URL
   b. 写入 {agent}/.env 作为 WEBHOOK_URL
   c. 询问推送格式（JSON / form-data / 纯文本）
5. 若 Agent 无原生 IM 能力且未安装 cc-connect：
   a. 引导用户安装 cc-connect: https://github.com/chenhg5/cc-connect
   b. 或选择 Webhook / 本地输出作为备选
6. 生成交付字符串（deliver）：
   - 单渠道: "wecom:channel_name"
   - 多渠道: "wecom:channel_name,telegram,feishu"
   - Webhook: "webhook"
   - 本地: "local"
```

🔴 **CHECKPOINT · 🛑 STOP**：渠道配置完成后，展示用户选择的交付方案，确认无误再进入 Phase 3。

### Phase 3: 预跑验证（Dry Run）

在创建监控任务前，先手动执行一轮完整搜索，**并实际测试推送渠道**：

```
1. 使用 search_runner.py 执行搜索矩阵的前 3 个 query
2. 检查输出质量：
   - 结果是否相关？
   - 时间戳是否在预期范围内？
   - 是否有大量死链或重复？
3. 对每个选定的推送渠道发送测试消息：
   - IM 频道：用 Agent 原生推送工具或 cc-connect 发送测试消息
   - Webhook：用 test_push.py --channel webhook 发送测试 POST
   - 本地：检查文件是否正确写入
4. 待用户回复是否收到测试消息：
   - 收到 → 继续
   - 未收到 → 排查渠道配置，重发测试，或更换渠道
5. 若质量不达标：
   - 调整 query 关键词
   - 更换搜索工具（Brave → Tavily → firecrawl）
   - 补充直接 URL 监控
6. 将调整后矩阵写回 JSON
```

🔴 **CHECKPOINT · 🛑 STOP**：Dry run 结果和测试推送展示给用户，确认搜索质量满意**且**推送测试通过后再创建监控任务。

### Phase 4: 监控任务创建

🔴 **CHECKPOINT · 🛑 STOP**：生成的监控配置（任务名、schedule、交付渠道、工具集）必须展示给用户，确认 OK 后才创建。

根据 Agent 类型选择创建方式：

**Hermes 用户**：
```bash
hermes cronjob create \
  --name "{task_name}" \
  --schedule "{cron_expr}" \
  --prompt "$(cat {agent}/scripts/{task_name}_prompt.md)" \
  --script "{task_name}_env.py" \
  --deliver "{deliver_string}" \
  --toolsets "web,search,terminal"
```

**Claude Code / Kimi Code / Codex 用户**：
```bash
# 使用 cc-connect 创建周期性任务
cc-connect cron create \
  --name "{task_name}" \
  --schedule "{cron_expr}" \
  --command "python3 {agent}/scripts/search_runner.py {agent}/scripts/{task_name}_matrix.json" \
  --notify "{deliver_string}"
```

**通用方式（任何 Agent）**：
```bash
# 使用系统 crontab
crontab -e
# 添加：
# {cron_expr} cd {SKILL_DIR} && python3 scripts/search_runner.py {agent}/scripts/{task_name}_matrix.json >> {agent}/cron/logs/{task_name}.log 2>&1
```

**`deliver` 字段规范**：
- `"wecom:channel_name"` — 单一企业微信频道
- `"telegram"` — Telegram 频道
- `"feishu"` — 飞书频道
- `"weixin"` — 个人微信频道
- `"qqbot"` — QQ Bot 频道
- `"wecom:channel_name,telegram,feishu"` — 多渠道同时推送
- `"webhook"` — POST 到配置的 WEBHOOK_URL
- `"local"` — 仅保存本地文件
- `"email"` — 发送邮件（需配置 SMTP）

创建后展示给用户：
- 任务名称 / ID
- 下次执行时间
- **交付渠道清单**（刚创建时选定的所有渠道）
- 测试运行命令

---

## 搜索执行规范

### 工具选择优先级

| 场景 | 首选工具 | 备选工具 |
|------|---------|---------|
| 快速获取多个网页摘要 | `bx web/news` (Brave) | Tavily API |
| 深度爬取单页全文 | `firecrawl` | `tavily.extract` |
| 聚合搜索（多源合并） | `search_runner.py` | 手动拼接 |
| 监控固定 URL 更新 | `firecrawl` + diff | `curl + grep` |

### 搜索矩阵执行顺序

```
for each entity in matrix:
  1. bx web "zh_query" --count 5
  2. bx news "zh_query" --count 5
  3. bx web "en_query" --count 5
  4. 对高价值 URL 用 firecrawl 抓取全文
  5. 汇总去重
```

### 去重机制

```
1. 规范化 URL（去除查询参数、锚点，统一小写）
2. 检查已处理记录（根据用户选择的 DEDUP_BACKEND）：
   - hindsight: 调用 hindsight_recall "{task_name} dedup"
   - mem0: 查询 mem0 API
   - agentmemory: 查询 agentmemory
   - lark: 读取飞书文档/表格
   - local: 读取 {agent}/cron/output/{job_id}/processed_urls.txt
3. 仅处理未出现过的条目
4. 新条目写入去重记录
```

---

## 输出格式模板

### 单条摘要（默认）
```
【实体名】|【类型：研发/财报/战略/监管/学术】|【一句话总结】|【信源URL】|【发布时间】
```

### Markdown 报告（可选）
```markdown
# {task_name} 监控周报（截至 {date}）

## {实体A}
- 【类型】| {摘要} | [来源](URL) | {日期}

## {实体B}
- 本周暂无新动态。

## 备注
- 去重：已排除 X 条重复/旧闻
- 数据落库：{成功/失败说明}
```

---

## 异常与边界条件

| 场景 | 触发条件 | 处理动作 |
|---|---|---|
| 工具缺失 | env_probe.py 检测失败 | 展示安装命令，引导用户执行 |
| API key 缺失 | `.env` 中对应 key 为空 | 提示用户获取 key 并写入 `.env` |
| 安装命令失败 | npm/pip 返回非零退出码 | 切换备选安装方式：npm → npx；pip → pip3 / python3 -m pip；仍失败则展示手动安装步骤 |
| 搜索返回空 | 所有 query 均无结果 | 扩大关键词范围，或降低过滤严格度 |
| 结果全为旧闻 | 发布时间均超阈值 | 检查 query 是否含时间限定词，或切换信源 |
| 用户资料路径不存在 | Phase 0A 中任一文件或目录无法读取 | 列出不可读路径，继续处理其余可读资料；若全部不可读，则要求用户重新提供路径 |
| 资料字段冲突 | 多个文件给出不同频率、栏目或重点名单 | 展示冲突表，要求用户选择一个版本；确认前不得进入 Phase 1 |
| 资料过大 | 实体超过 80 个或信源超过 120 个 | 按用户标注的“重点/优先”分组，先生成 priority=high 的矩阵，并询问是否分批监控 |
| 公众号无 URL | 信源为微信公众号、微博账号或平台内账号 | 归入 `wechat_sources` / `platform_sources`，用搜索 query 监控；不得伪造网页 URL |
| 单文件混合多种角色 | 同一 Markdown 同时包含公司、公众号、关键词、栏目 | 按标题层级拆成实体、信源、关键词、栏目四类；无法分类的条目放入待确认 |
| 去重记录损坏 | processed_urls.txt 无法读取 | 重建空文件，下一周期自然恢复 |
| 任务创建失败 | CLI 报错 | 检查 schedule 格式、prompt 文件路径、脚本权限 |
| 交付失败 | 推送返回错误 | 重试一次；仍失败则写本地文件并告警 |
| 推送渠道未配置 | channel_probe.py 检测到 0 个可用渠道 | 强制进入 Phase 2.5，引导用户至少配置一个渠道或 webhook |
| 测试推送失败 | 用户回复未收到测试消息 | 排查渠道配置、重发测试、或更换备选渠道 |
| 多渠道部分失败 | 多选渠道中某个失败 | 记录失败渠道，其余渠道继续推送，任务不中断 |
| webhook 返回非 2xx | POST 后 HTTP 状态码 ≥ 400 | 记录状态码和响应体，告诉用户检查接收端，任务继续 |
| 用户拒绝测试推送 | 用户表示"不想测试"或"直接创建吧" | 显示风险警告：未验证推送可用性，可能导致任务运行后无法收到结果 |
| 推送频道空 | 任务未设置 deliver 字段 | 拒绝创建，要求至少指定一个推送渠道或选择 "local" + webhook |
| Agent 无 IM 能力 | channel_probe.py 检测到无原生 IM 且未安装 cc-connect | 引导安装 cc-connect，或选择 webhook / local |
| 去重后端未配置 | `.env` 中 DEDUP_BACKEND 未设置 | 默认使用 local，并提示用户可选择其他后端 |

---

## 约束规则

1. **不改变用户监控目标** — 只优化"怎么抓"和"怎么输出"，不改"监控什么"
2. **不引入用户未要求的交付渠道** — 默认用用户指定的渠道，不私自添加
3. **每轮只改一个维度** — 避免多个变更导致无法归因
4. **保持文件大小合理** — 生成的 prompt/script 不超过原始需求的 150%
5. **可回滚** — 所有任务通过标准 cron 或 Agent 原生机制管理，可删除
6. **评分独立性** — dry run 结果须展示给用户确认，不能在同一上下文里「改完直接评」
7. **Runtime 中立性** — 本 skill 生成的脚本和 prompt 须能在任何兼容 Agent 运行
8. **路径中立性** — 所有路径使用 `{agent}` 占位符，不在脚本中硬编码任何 Agent 特定路径

---

## 反例与黑名单

本 skill 自身的反模式（不要做的事）：

| # | 反模式 | 为什么不要做 | 正确做法 |
|---|---|---|---|
| 1 | **模糊需求直接创建** | 监控主题/实体/频率未明确时创建任务，运行时输出无关内容、浪费 API 调用 | 必须完成 Phase 0 九项确认，用户确认后才进 Phase 1 |
| 2 | **缺少工具时默认绕过** | 不检查就开始搜索，结果命令报错、空返回、用户体验破坏 | 必须先运行 env_probe.py，缺失工具时主动引导安装 |
| 3 | **跳过 dry run 直接创建** | 搜索矩阵质量未验证，创建后运行结果不达预期，用户失望 | Phase 3 必须手动执行搜索并展示结果，用户确认 OK 才创建 |
| 4 | **在 skill 上下文里自评自改** | 改完 SKILL.md 后直接自己打分，会有「我刚改的肯定更好」乐观偏差 | 评分须由独立子 agent 或用户来做 |
| 5 | **改变用户监控目标** | 将"监控药企管线"改成"监控企业微信公众号"，越界行为 | 只优化"怎么抓"和"怎么输出"，不改"监控什么" |
| 6 | **向用户隐瞒任务执行详情** | 创建后不告诉用户任务名称、schedule、交付渠道，用户无法管理或停用 | 创建后必须展示任务名称、下次执行时间、交付渠道、测试命令 |
| 7 | **未配置推送渠道就创建** | 任务运行后用户收不到结果，以为任务没跑或出了问题 | 必须完成 Phase 2.5 推送渠道配置 + Phase 3 测试推送，用户确认收到才创建 |
| 8 | **测试推送失败后继续创建** | 用户明确表示未收到测试消息，仍然创建，后续每次运行都无效推送 | 测试失败必须排查原因、重发测试或更换渠道，直到通过 |
| 9 | **私自添加用户未选择的渠道** | 用户只选了企业微信，但私自加上 Telegram，干扰用户其他频道 | 严格使用用户确认的渠道清单，不增不减 |
| 10 | **忽视 webhook 格式配置** | 未询问接收端期望的 POST 格式（JSON / form-data / 纯文本），发送后对方解析失败 | 创建前必须确认 webhook 接收端的格式要求和验证方式 |
| 11 | **硬编码 Agent 特定路径** | 脚本中出现 `~/.hermes/skills` 或 `~/.claude` 等路径 | 使用 `{agent}` 占位符或运行时检测 |
| 12 | **假设 Agent 有 Hermes 工具** | 在无 Hermes CLI 的运行时调用 `hermes cronjob create` | 检测 Agent 类型，使用对应的原生机制或 cc-connect |
| 13 | **无视用户资料重新追问** | 用户已给出栏目、信源、名单时仍逐条问九项，浪费上下文并可能覆盖原需求 | 先执行 Phase 0A，只询问 `missing_fields` |
| 14 | **把平台内账号当网页 URL** | 公众号、微博号没有稳定公开 URL，写入 `direct_urls` 后搜索脚本会失败 | 归入 `wechat_sources` / `platform_sources` 并生成平台名 + 关键词 query |

---

## 资源文件速查

| 路径 | 用途 |
|---|---|
| `scripts/env_probe.py` | 工具链 + API key 可用性探测 |
| `scripts/search_runner.py` | 执行搜索矩阵并输出结构化结果 |
| `scripts/dedup_check.py` | URL 去重检查（多后端支持） |
| `scripts/channel_probe.py` | 检测可用推送渠道（IM + webhook + cc-connect）并引导配置 |
| `scripts/test_push.py` | 测试推送渠道是否可用 |
| `templates/result-card.html` | 任务创建成功后的可视化成果卡片 |

---

## 典型场景模板

### 场景 A：药企管线监控
- 实体：多家药企
- 维度：临床进展、交易动态、监管审批、财报
- 频率：每周一/四 9:00
- 交付：企业微信 / 飞书
- 信源：Brave + Tavily + 公司官网

### 场景 B：技术领域舆情监控
- 实体：技术关键词（如 "LLM reasoning", "agent framework"）
- 维度：论文发表、开源项目更新、融资新闻
- 频率：每日
- 交付：Telegram
- 信源：arXiv + GitHub Trending + Hacker News + Brave

### 场景 C：竞品价格/产品监控
- 实体：竞品官网特定页面
- 维度：页面内容变化（定价、功能列表、发布日志）
- 频率：每小时
- 交付：本地文件 + 邮件
- 信源：firecrawl + diff

---

## 成果卡片生成

任务创建成功后，自动生成可视化成果卡片：

```bash
# 方法 A：用浏览器直接打开 HTML
open templates/result-card.html

# 方法 B：用 Python + playwright 截图（需先安装 playwright）
python3 -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={'width':960,'height':1280})
    page.goto('file://{SKILL_DIR}/templates/result-card.html')
    page.wait_for_timeout(2000)
    page.screenshot(path='/tmp/{task_name}-card.png', full_page=False)
    b.close()
"
```

卡片展示：任务名称、监控实体数、搜索矩阵规模、频率、交付渠道、下次执行时间。
