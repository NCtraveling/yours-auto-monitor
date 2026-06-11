#!/usr/bin/env python3
"""
检测可用的推送渠道并引导用户配置
用法: python3 channel_probe.py [--env-file PATH]

检测逻辑：
  1. 检查 Agent 是否原生支持 IM 推送（通过环境变量或工具检测）
  2. 检查 cc-connect 是否安装（用于 Claude Code / Kimi Code / Codex）
  3. 检查各渠道的环境变量配置
  4. 检查 webhook 配置

不硬编码任何 Agent 特定路径。
"""
import os, subprocess, json, sys, argparse
from pathlib import Path


def find_env_file(cli_path=None):
    if cli_path and os.path.exists(cli_path):
        return cli_path
    candidates = [Path(".env"), Path("../.env"), Path.home() / ".env"]
    for c in candidates:
        if c.exists():
            return str(c.resolve())
    return None


def load_env(env_file):
    loaded = {}
    if env_file and os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k not in os.environ:
                    os.environ[k] = v
                loaded[k] = v
    return loaded


def check_cmd(cmd, version_flag="--version"):
    try:
        r = subprocess.run([cmd, version_flag], capture_output=True, text=True, timeout=10)
        ok = r.returncode == 0 and (r.stdout or r.stderr)
        return ok
    except:
        return False


def detect_agent_type():
    """尝试检测当前 Agent 类型"""
    if os.environ.get("OPENCLAW") or os.environ.get("OPENCLAW_HOME") or check_cmd("openclaw"):
        return "openclaw"
    if os.environ.get("HERMES_PROFILE") or check_cmd("hermes"):
        return "hermes"
    if os.environ.get("KIMI_WORK"):
        return "kimi-work"
    if os.environ.get("CLAUDE_CODE") or check_cmd("claude"):
        return "claude-code"
    if os.environ.get("KIMI_CODE") or check_cmd("kimi"):
        return "kimi-code"
    if os.environ.get("CODEX") or check_cmd("codex"):
        return "codex"
    return "unknown"


def detect_native_im_capability():
    """检测 Agent 是否有原生 IM 推送能力"""
    agent = detect_agent_type()
    if agent == "hermes":
        # Hermes 有 send_message 工具
        return True, "Hermes send_message 工具可用"
    if agent == "openclaw":
        return True, "Openclaw send 命令可用"
    if agent == "kimi-work":
        return True, "Kimi Work 原生消息能力可用"
    # Claude Code / Kimi Code / Codex 等没有原生 IM，需要 cc-connect
    return False, f"{agent} 无原生 IM 能力，需安装 cc-connect"


def probe_channels():
    channels = {
        "feishu": {
            "name": "飞书 (Lark)",
            "env_keys": ["LARK_APP_ID", "LARK_APP_SECRET", "FEISHU_WEBHOOK"],
            "hint": "运行 lark-cli auth login 完成绑定，或配置 FEISHU_WEBHOOK",
            "detected": False,
        },
        "wecom": {
            "name": "企业微信 (WeCom)",
            "env_keys": ["WECOM_BOT_ID", "WECOM_SECRET", "WECOM_WEBHOOK"],
            "hint": "配置 WECOM_BOT_ID 和 WECOM_SECRET，或 WECOM_WEBHOOK",
            "detected": False,
        },
        "weixin": {
            "name": "个人微信 (Weixin)",
            "env_keys": ["WEIXIN_ACCOUNT_ID", "WEIXIN_TOKEN", "WEIXIN_WEBHOOK"],
            "hint": "配置 WEIXIN_ACCOUNT_ID 和 WEIXIN_TOKEN，或 WEIXIN_WEBHOOK",
            "detected": False,
        },
        "telegram": {
            "name": "Telegram",
            "env_keys": ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_WEBHOOK"],
            "hint": "配置 TELEGRAM_BOT_TOKEN 和 TELEGRAM_CHAT_ID，或 TELEGRAM_WEBHOOK",
            "detected": False,
        },
        "qqbot": {
            "name": "QQ Bot",
            "env_keys": ["QQ_BOT_APPID", "QQ_BOT_TOKEN", "QQ_WEBHOOK"],
            "hint": "配置 QQ_BOT_APPID 和 QQ_BOT_TOKEN，或 QQ_WEBHOOK",
            "detected": False,
        },
        "email": {
            "name": "Email (SMTP)",
            "env_keys": ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASS", "SMTP_TO"],
            "hint": "配置 SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_TO",
            "detected": False,
        },
    }

    env_vars = dict(os.environ)

    available = []
    need_config = []

    for key, cfg in channels.items():
        has_any = any(env_vars.get(k) for k in cfg["env_keys"])
        if has_any:
            cfg["detected"] = True
            available.append(cfg["name"])
        else:
            need_config.append(f"  {cfg['name']}: {cfg['hint']}")

    # webhook 独立检查
    webhook_url = env_vars.get("WEBHOOK_URL", "")
    if webhook_url:
        available.append(f"Webhook ({webhook_url[:40]}...)")
    else:
        need_config.append("  Webhook: 配置 WEBHOOK_URL 到 .env")

    # cc-connect 检查
    cc_ok = check_cmd("cc-connect")

    # 原生 IM 能力
    native_im, native_im_note = detect_native_im_capability()

    return {
        "available": available,
        "need_config": need_config,
        "channels": channels,
        "webhook_url": webhook_url,
        "cc_connect_installed": cc_ok,
        "native_im_capable": native_im,
        "native_im_note": native_im_note,
        "agent_type": detect_agent_type(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", help="Path to .env file")
    args = parser.parse_args()

    env_file = find_env_file(args.env_file)
    load_env(env_file)

    result = probe_channels()

    print(f"=== Agent 类型: {result['agent_type']} ===")
    print(f"=== 原生 IM 能力: {'✅ ' + result['native_im_note'] if result['native_im_capable'] else '❌ ' + result['native_im_note']} ===")
    print(f"=== cc-connect: {'✅ 已安装' if result['cc_connect_installed'] else '❌ 未安装 → npm install -g cc-connect'} ===")

    print("\n=== 已检测的推送渠道 ===")
    if result["available"]:
        for ch in result["available"]:
            print(f"  ✅ {ch}")
    else:
        print("  ❌ 暂无已配置的推送渠道")

    if result["need_config"]:
        print("\n=== 待配置的渠道 ===")
        for line in result["need_config"]:
            print(line)

    # 输出 JSON 供脚本调用
    print("\n=== JSON 输出 ===")
    print(json.dumps({
        "agent_type": result["agent_type"],
        "native_im_capable": result["native_im_capable"],
        "cc_connect_installed": result["cc_connect_installed"],
        "available_count": len(result["available"]),
        "available_names": result["available"],
        "need_config_count": len(result["need_config"]),
        "webhook_url": result["webhook_url"],
    }, ensure_ascii=False, indent=2))

    return 0 if result["available"] else 1


if __name__ == "__main__":
    sys.exit(main())
