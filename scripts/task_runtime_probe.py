#!/usr/bin/env python3
"""
定时任务运行时能力探测
用法: python3 task_runtime_probe.py [--agent AGENT_NAME]

输出当前 Agent 是否应优先使用原生 scheduled tasks/cron tasks 能力；
若没有，则给出当前操作系统的推荐注册方案。
"""
import argparse
import json
import os
import platform
import shutil
import sys


NATIVE_SCHEDULERS = {
    "openclaw": "Openclaw scheduled tasks / cron tasks 管理列表",
    "hermes": "Hermes cronjob 管理列表",
    "claude-code-desktop": "Claude Code Desktop Routines / Scheduled Tasks",
    "codex-app": "Codex App Scheduled Automations",
    "kimi-work": "Kimi Work scheduled tasks",
}


CLI_ONLY_AGENTS = {
    "claude-code-cli",
    "kimi-code-cli",
    "codex-cli",
}


def has_cmd(name):
    return shutil.which(name) is not None


def env_truthy(*names):
    return any(os.environ.get(name) for name in names)


def detect_agent(cli_agent=None):
    if cli_agent:
        return cli_agent.strip().lower()

    if env_truthy("OPENCLAW", "OPENCLAW_HOME", "OPENCLAW_APP") or has_cmd("openclaw"):
        return "openclaw"
    if env_truthy("HERMES_PROFILE", "HERMES_HOME", "HERMES_APP") or has_cmd("hermes"):
        return "hermes"
    if env_truthy("CLAUDE_DESKTOP", "CLAUDE_CODE_DESKTOP"):
        return "claude-code-desktop"
    if env_truthy("CODEX_APP", "CODEX_DESKTOP"):
        return "codex-app"
    if env_truthy("KIMI_WORK", "KIMI_WORKSPACE"):
        return "kimi-work"
    if env_truthy("CLAUDE_CODE") or has_cmd("claude"):
        return "claude-code-cli"
    if env_truthy("KIMI_CODE") or has_cmd("kimi"):
        return "kimi-code-cli"
    if env_truthy("CODEX") or has_cmd("codex"):
        return "codex-cli"
    return "unknown"


def platform_plan():
    system = platform.system()
    if system == "Darwin":
        return {
            "platform": "macOS",
            "recommended": "launchd User Agent",
            "why": "支持登录自启、系统唤醒后补跑错过的 StartCalendarInterval、日志重定向",
            "checkpoint": "展示 plist 路径、Label、StartCalendarInterval、日志路径，等用户同意后再 launchctl bootstrap/load",
        }
    if system == "Windows":
        return {
            "platform": "Windows",
            "recommended": "Windows Task Scheduler",
            "why": "支持 WakeToRun、StartWhenAvailable、RestartCount，任务在系统任务计划程序可见",
            "checkpoint": "展示 Register-ScheduledTask 命令、TaskName、Trigger、Action，等用户同意后再注册",
        }
    if system == "Linux":
        return {
            "platform": "Linux",
            "recommended": "systemd user service + timer",
            "why": "支持 enable --user、Persistent=true 补跑、journal 日志；服务器和桌面都稳定",
            "checkpoint": "展示 .service/.timer 文件、OnCalendar、ExecStart，等用户同意后再 systemctl --user enable/start",
        }
    return {
        "platform": system or "unknown",
        "recommended": "POSIX cron fallback",
        "why": "仅作为未知平台退路；不保证休眠后补跑",
        "checkpoint": "说明风险并展示 crontab 行，等用户同意后再写入",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", help="Override detected agent name")
    args = parser.parse_args()

    agent = detect_agent(args.agent)
    native = agent in NATIVE_SCHEDULERS
    cli_only = agent in CLI_ONLY_AGENTS
    plan = platform_plan()

    result = {
        "agent": agent,
        "has_native_scheduler": native,
        "native_scheduler": NATIVE_SCHEDULERS.get(agent, ""),
        "cli_only": cli_only,
        "platform_plan": plan,
        "requires_user_approval_before_creation": not native,
    }

    print("=== 定时任务运行时能力 ===")
    print(f"Agent: {agent}")
    if native:
        print(f"✅ 默认使用 Agent 原生能力：{result['native_scheduler']}")
        print("   创建后任务必须在 Agent 自身定时任务管理列表中可见。")
    else:
        print("⚠️ 未检测到 Agent 原生 scheduled tasks/cron tasks 管理能力。")
        print(f"   推荐平台方案：{plan['platform']} / {plan['recommended']}")
        print(f"   理由：{plan['why']}")
        print(f"   检查点：{plan['checkpoint']}")

    print("\n=== JSON 输出 ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
