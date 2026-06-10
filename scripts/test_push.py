#!/usr/bin/env python3
"""
测试推送渠道是否可用
用法: python3 test_push.py --channel CHANNEL [--message TEXT] [--webhook-url URL]

支持渠道:
  - webhook: 直接 POST 到 WEBHOOK_URL
  - wecom/weixin/telegram/feishu/qqbot: 返回配置指引（需 Agent 原生工具或 cc-connect 发送）
  - email: 测试 SMTP 配置
  - local: 测试本地文件写入

不硬编码任何 Agent 特定路径。
"""
import os, sys, argparse, json, subprocess, smtplib
from email.mime.text import MIMEText


def send_webhook(url, message):
    try:
        import requests
        # 尝试 JSON 格式
        resp = requests.post(url, json={"text": message, "content": message}, timeout=15)
        if resp.status_code >= 400:
            # 回退到 form-data
            resp = requests.post(url, data={"text": message, "content": message}, timeout=15)
        return {
            "ok": resp.status_code < 400,
            "status": resp.status_code,
            "response": resp.text[:200]
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def send_email(message):
    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASS", "")
    smtp_to = os.environ.get("SMTP_TO", "")

    if not all([smtp_host, smtp_user, smtp_pass, smtp_to]):
        return {"ok": False, "error": "SMTP 配置不完整，请配置 SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_TO"}

    try:
        msg = MIMEText(message, "plain", "utf-8")
        msg["Subject"] = "监控任务测试推送"
        msg["From"] = smtp_user
        msg["To"] = smtp_to

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [smtp_to], msg.as_string())
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def test_local(message):
    """测试本地文件写入"""
    data_dir = os.environ.get("MONITOR_DATA_DIR", "./data")
    test_path = os.path.join(data_dir, "test_push.txt")
    try:
        os.makedirs(os.path.dirname(test_path), exist_ok=True)
        with open(test_path, "w") as f:
            f.write(message + "\n")
        return {"ok": True, "path": test_path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", required=True,
                        help="webhook/wecom/weixin/telegram/feishu/qqbot/email/local")
    parser.add_argument("--message", default="🔔 这是一条监控任务测试推送消息，请确认是否收到。")
    parser.add_argument("--webhook-url", help="Webhook URL（仅 webhook 渠道需要）")
    args = parser.parse_args()

    print(f"=== 测试推送: {args.channel} ===")

    if args.channel == "webhook":
        url = args.webhook_url or os.environ.get("WEBHOOK_URL", "")
        if not url:
            print("❌ 未提供 WEBHOOK_URL，请配置后重试")
            return 1
        result = send_webhook(url, args.message)

    elif args.channel == "email":
        result = send_email(args.message)

    elif args.channel == "local":
        result = test_local(args.message)

    else:
        # IM 渠道需要通过 Agent 原生工具或 cc-connect 发送
        # 这里返回指引给 Agent
        cc_installed = False
        try:
            r = subprocess.run(["cc-connect", "--version"], capture_output=True, text=True, timeout=5)
            cc_installed = r.returncode == 0
        except:
            pass

        result = {
            "ok": None,
            "note": f"IM 渠道 '{args.channel}' 需要通过 Agent 原生推送工具或 cc-connect 发送",
            "target": args.channel,
            "message": args.message,
            "cc_connect_installed": cc_installed,
            "action_required": "请使用 Agent 的 send_message 工具，或安装 cc-connect: npm install -g cc-connect",
        }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") != False else 1


if __name__ == "__main__":
    sys.exit(main())
