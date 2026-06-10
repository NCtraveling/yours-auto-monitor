#!/usr/bin/env python3
"""
工具链 + API key 可用性探测
用法: python3 env_probe.py [--env-file PATH]

此脚本不硬编码任何 Agent 特定路径。默认从以下位置加载 .env（按优先级）：
  1. --env-file 参数指定
  2. 当前目录下的 .env
  3. 上级目录下的 .env
  4. 环境变量已加载的值
"""
import os, subprocess, json, sys, argparse
from pathlib import Path


def find_env_file(cli_path=None):
    """按优先级查找 .env 文件"""
    if cli_path and os.path.exists(cli_path):
        return cli_path
    candidates = [
        Path(".env"),
        Path("../.env"),
        Path.home() / ".env",
    ]
    for c in candidates:
        if c.exists():
            return str(c.resolve())
    return None


def load_env(env_file):
    """从文件加载环境变量，不覆盖已存在的"""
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


def check_cmd(cmd, version_flag="--version", via_npx=False):
    try:
        if via_npx:
            r = subprocess.run(["npx", "-y", cmd, version_flag], capture_output=True, text=True, timeout=30)
        else:
            r = subprocess.run([cmd, version_flag], capture_output=True, text=True, timeout=10)
        ok = r.returncode == 0 and (r.stdout or r.stderr)
        detail = (r.stdout + r.stderr).strip().splitlines()[0] if ok else str(r.stderr or "not found")
        return (ok, detail)
    except Exception as e:
        return (False, str(e))


def check_python_pkg(name):
    for exe in ("python3.12", "python3.11", "python3"):
        try:
            r = subprocess.run([exe, "-c", f"import {name}; print('OK')"],
                               capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                return True
        except:
            continue
    return False


def check_cc_connect():
    """检测 cc-connect 是否安装"""
    ok, detail = check_cmd("cc-connect")
    return ok


def main():
    parser = argparse.ArgumentParser(description="Probe tool chain and API keys")
    parser.add_argument("--env-file", help="Path to .env file")
    args = parser.parse_args()

    env_file = find_env_file(args.env_file)
    loaded = load_env(env_file)

    print("=== 工具链可用性检查 ===")

    # Brave Search
    bx_ok, bx_detail = check_cmd("bx")
    print(f"  {'✅' if bx_ok else '❌'} bx (Brave Search): {bx_detail if not bx_ok else '可用'}")

    # Tavily Python
    tav_ok = check_python_pkg("tavily")
    print(f"  {'✅' if tav_ok else '❌'} tavily-python: {'可用' if tav_ok else '未安装'}")

    # firecrawl
    fc_ok, fc_detail = check_cmd("firecrawl", via_npx=True)
    fc_py_ok = check_python_pkg("firecrawl")
    print(f"  {'✅' if fc_ok else '❌'} firecrawl CLI: {fc_detail if not fc_ok else '可用'}")
    print(f"  {'✅' if fc_py_ok else '❌'} firecrawl (Python): {'可用' if fc_py_ok else '未安装'}")
    if not fc_ok and fc_py_ok:
        print(f"  ℹ️ firecrawl CLI 未找到，但 firecrawl-py 可用作为替代")

    # cc-connect
    cc_ok = check_cc_connect()
    print(f"  {'✅' if cc_ok else '❌'} cc-connect: {'可用' if cc_ok else '未安装 → https://github.com/chenhg5/cc-connect'}")

    # lark-cli
    lark_ok, lark_detail = check_cmd("lark")
    print(f"  {'✅' if lark_ok else '❌'} lark-cli: {lark_detail if not lark_ok else '可用'}")

    print("\n=== API Key 状态 ===")
    keys_to_check = [
        "FIRECRAWL_API_KEY",
        "FIRECRAWL_API_URL",
        "TAVILY_API_KEY",
        "BRAVE_API_KEY",
        "WEBHOOK_URL",
    ]
    for k in keys_to_check:
        v = os.environ.get(k, "")
        ok = bool(v)
        print(f"  {'✅' if ok else '❌'} {k}: {'已加载' if ok else '未找到'}")

    print("\n=== 去重后端状态 ===")
    dedup_backend = os.environ.get("DEDUP_BACKEND", "local")
    print(f"  当前配置: DEDUP_BACKEND={dedup_backend}")
    if dedup_backend == "hindsight":
        print(f"  ℹ️ hindsight: 依赖 Agent 原生能力，运行时检测")
    elif dedup_backend == "mem0":
        mem0_ok = check_python_pkg("mem0ai")
        print(f"  {'✅' if mem0_ok else '❌'} mem0ai: {'可用' if mem0_ok else '未安装'}")
    elif dedup_backend == "agentmemory":
        am_ok = check_python_pkg("agentmemory")
        print(f"  {'✅' if am_ok else '❌'} agentmemory: {'可用' if am_ok else '未安装'}")
    elif dedup_backend == "lark":
        print(f"  {'✅' if lark_ok else '❌'} lark-cli: {'可用' if lark_ok else '未安装'}")
    elif dedup_backend == "local":
        print(f"  ✅ local: 无需额外依赖")

    brave_ready = bx_ok  # bx may store credentials in its own config.
    tavily_ready = tav_ok and bool(os.environ.get("TAVILY_API_KEY"))
    firecrawl_ready = (fc_ok or fc_py_ok) and bool(
        os.environ.get("FIRECRAWL_API_KEY") or os.environ.get("FIRECRAWL_API_URL")
    )
    collection_ready = brave_ready or tavily_ready or firecrawl_ready

    print(f"\n{'✅ 至少一个采集工具就绪' if collection_ready else '⚠️ 无可用采集路径，请按 SKILL.md 安装指引补齐'}")
    print(f"  Brave Search: {'✅ 可用' if brave_ready else '❌ 不可用'}")
    print(f"  Tavily: {'✅ 可用' if tavily_ready else '❌ 需要 tavily-python + TAVILY_API_KEY'}")
    print(f"  firecrawl: {'✅ 可用' if firecrawl_ready else '❌ 需要 firecrawl CLI/Python + FIRECRAWL_API_KEY 或 FIRECRAWL_API_URL'}")

    return 0 if collection_ready else 1


if __name__ == "__main__":
    sys.exit(main())
