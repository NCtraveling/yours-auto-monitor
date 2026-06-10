#!/usr/bin/env python3
"""
URL 去重检查：多后端支持
用法: python3 dedup_check.py --job-id ID --urls url1,url2,url3 [--backend local|hindsight|mem0|agentmemory|lark] [--save]

支持的后端：
  - local:    本地文件存储（默认）
  - hindsight: Agent 内置记忆（需 Agent 支持 hindsight_recall/hindsight_retain）
  - mem0:     mem0 记忆层（需 pip install mem0ai）
  - agentmemory: agentmemory 记忆层（需 pip install agentmemory）
  - lark:     飞书文档/表格（需 lark-cli）

不硬编码任何 Agent 特定路径。
"""
import os, sys, argparse, json, subprocess
from urllib.parse import urlparse


def normalize_url(url):
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}{p.path}".lower().rstrip('/')


def get_default_local_path(job_id):
    """获取默认本地去重文件路径，支持多种常见 Agent 目录结构"""
    candidates = [
        os.environ.get("DEDUP_LOCAL_PATH"),
        os.environ.get("MONITOR_DATA_DIR", "") + f"/cron/output/{job_id}/processed_urls.txt",
        f"./data/cron/output/{job_id}/processed_urls.txt",
        f"./cron/output/{job_id}/processed_urls.txt",
        f"/tmp/monitor_dedup/{job_id}/processed_urls.txt",
    ]
    for c in candidates:
        if c:
            # 避免空字符串拼接导致绝对路径错误
            c = c.strip()
            if c.startswith("/cron") and not os.environ.get("MONITOR_DATA_DIR"):
                continue
            return os.path.expanduser(c)
    return f"./data/cron/output/{job_id}/processed_urls.txt"


# ── 后端实现 ──

def load_local(job_id):
    path = get_default_local_path(job_id)
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return set(line.strip() for line in f if line.strip())


def save_local(job_id, urls):
    path = get_default_local_path(job_id)
    dir_path = os.path.dirname(path)
    os.makedirs(dir_path, exist_ok=True)
    with open(path, "a") as f:
        for u in urls:
            f.write(u + "\n")


def load_hindsight(job_id):
    """通过 hindsight_recall 查询已处理 URL"""
    try:
        # 尝试调用 hindsight CLI 或 Agent 工具
        r = subprocess.run(
            ["python3", "-c", f"from hermes_tools import memory_recall; print(json.dumps(memory_recall(query='{job_id} dedup', limit=100)))"],
            capture_output=True, text=True, timeout=10
        )
        if r.returncode == 0:
            data = json.loads(r.stdout)
            urls = set()
            for item in data.get("results", []):
                content = item.get("content", "")
                for line in content.splitlines():
                    line = line.strip()
                    if line.startswith("http"):
                        urls.add(normalize_url(line))
            return urls
    except Exception:
        pass
    return set()


def save_hindsight(job_id, urls):
    """通过 hindsight_retain 保存已处理 URL"""
    try:
        content = "\n".join(urls)
        subprocess.run(
            ["python3", "-c",
             f"from hermes_tools import memory_save; memory_save(content='{job_id} dedup\\n{content}', type='pattern')"],
            capture_output=True, text=True, timeout=10
        )
    except Exception:
        pass


def load_mem0(job_id):
    try:
        from mem0 import Memory
        m = Memory()
        results = m.search(query=f"{job_id} dedup", limit=100)
        urls = set()
        for r in results:
            content = r.get("memory", "")
            for line in content.splitlines():
                if line.strip().startswith("http"):
                    urls.add(normalize_url(line.strip()))
        return urls
    except Exception:
        return set()


def save_mem0(job_id, urls):
    try:
        from mem0 import Memory
        m = Memory()
        content = f"{job_id} dedup\n" + "\n".join(urls)
        m.add(content, user_id="monitor", metadata={"job_id": job_id, "type": "dedup"})
    except Exception:
        pass


def load_agentmemory(job_id):
    try:
        from agentmemory import search_memory
        results = search_memory(category="monitor_dedup", search_text=job_id, n_results=100)
        urls = set()
        for r in results:
            content = r.get("document", "")
            for line in content.splitlines():
                if line.strip().startswith("http"):
                    urls.add(normalize_url(line.strip()))
        return urls
    except Exception:
        return set()


def save_agentmemory(job_id, urls):
    try:
        from agentmemory import create_memory
        content = f"{job_id} dedup\n" + "\n".join(urls)
        create_memory(category="monitor_dedup", content=content, metadata={"job_id": job_id})
    except Exception:
        pass


def load_lark(job_id):
    """从飞书文档/表格读取去重记录（简化实现，需配置 LARK_DEDUP_DOC_TOKEN）"""
    doc_token = os.environ.get("LARK_DEDUP_DOC_TOKEN", "")
    if not doc_token:
        return set()
    try:
        # 这里简化处理：通过 lark-cli 读取文档内容
        # 实际使用时可能需要根据文档类型调整
        r = subprocess.run(
            ["lark", "doc", "get", "--token", doc_token],
            capture_output=True, text=True, timeout=15
        )
        if r.returncode == 0:
            urls = set()
            for line in r.stdout.splitlines():
                if line.strip().startswith("http"):
                    urls.add(normalize_url(line.strip()))
            return urls
    except Exception:
        pass
    return set()


def save_lark(job_id, urls):
    """追加到飞书文档（简化实现）"""
    doc_token = os.environ.get("LARK_DEDUP_DOC_TOKEN", "")
    if not doc_token:
        return
    try:
        content = "\n".join(urls)
        # 简化：通过 lark-cli 追加内容
        # 实际实现可能需要使用 OpenAPI
        subprocess.run(
            ["lark", "doc", "append", "--token", doc_token, "--content", content],
            capture_output=True, text=True, timeout=15
        )
    except Exception:
        pass


# 后端路由
BACKENDS = {
    "local": (load_local, save_local),
    "hindsight": (load_hindsight, save_hindsight),
    "mem0": (load_mem0, save_mem0),
    "agentmemory": (load_agentmemory, save_agentmemory),
    "lark": (load_lark, save_lark),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--urls", required=True, help="Comma-separated URLs")
    parser.add_argument("--backend", default="local",
                        choices=["local", "hindsight", "mem0", "agentmemory", "lark"],
                        help="Dedup backend")
    parser.add_argument("--save", action="store_true", help="Append new URLs to dedup record")
    args = parser.parse_args()

    input_urls = [u.strip() for u in args.urls.split(",") if u.strip()]
    normalized = {normalize_url(u): u for u in input_urls}

    loader, saver = BACKENDS.get(args.backend, (load_local, save_local))
    existing = loader(args.job_id)

    new_urls = []
    dup_urls = []
    for nu, orig in normalized.items():
        if nu in existing:
            dup_urls.append(orig)
        else:
            new_urls.append(orig)

    result = {
        "job_id": args.job_id,
        "backend": args.backend,
        "total_input": len(input_urls),
        "new": new_urls,
        "duplicate": dup_urls,
        "existing_count": len(existing),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if args.save and new_urls:
        saver(args.job_id, [normalize_url(u) for u in new_urls])
        print(f"\n✅ 已保存 {len(new_urls)} 条新 URL 到 {args.backend} 去重记录")

    return 0


if __name__ == "__main__":
    sys.exit(main())
