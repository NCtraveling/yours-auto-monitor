# Agent Notes

Me agent. Me remember pits. Me not bonk repo.

- First look `git status`. Dirty tracked file means user hand there.
- Ignore ignored things: `test_data/`, `test-*.json*`, `results/`, `data/`.
- Darwin tests live in ignored files. Clean checkout not have them. Say so.
- Do not self-score skill and call it truth. Use subagent judge, or mark `dry_run`.
- Runtime red scan before skill commit. No "在 Claude Code" trap text.
- Phase 0A must output fixed fields, not soup prose.
- Use `direct_urls`, `wechat_sources`, `platform_sources`, `cross_queries`.
- WeChat account not URL. Never fake URL.
- `信源清单.md` can mix URL and platform text. Split it.
- `药企名单 copy.md` may be duplicate, not conflict.
- If user asks matrix preview, preview only. Do not write files, do not run tools.
- `env_probe.py` pass means one real collection path, not every tool.
- No `search_runner.py` now. Do not bring it back.
- English search pick one: firecrawl, Tavily, or Brave.
- Chinese search ask install Agent Reach first. If no, use native `web_search`.
- Direct URLs must not vanish. Runner should print/fetch them.
- Cross queries may be grouped list/dict. Flatten before run.
- Run `task_runtime_probe.py` before creating task. Native scheduler first.
- `py_compile` makes `scripts/__pycache__`. Clean before status.
- Keep paths neutral. No hardcoded agent home path.
- Openclaw has `send`; if no send, use webhook or local.
- GitLab push option may not make MR. Browser page works.
- Kimi WebBridge local curl may need escalation. Ask tool, then use page.
- Commit small. Caveman commit ok when user asks.
- Push after commit when user asks. Confirm branch tracks remote.
