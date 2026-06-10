#!/usr/bin/env python3
"""
执行搜索矩阵并输出结构化结果
用法: python3 search_runner.py matrix.json [--dry-run] [--limit N] [--output PATH]

不硬编码任何 Agent 特定路径。去重记录路径通过环境变量或默认相对路径解析。
"""
import os, json, subprocess, sys, argparse, time
from urllib.parse import urlparse


def get_data_dir():
    """获取数据目录，支持环境变量或默认相对路径"""
    return os.environ.get("MONITOR_DATA_DIR", "./data")


def run_bx(query, count=5, news=False):
    cmd = ["bx", "news" if news else "web", query, "--count", str(count)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return {"ok": False, "error": r.stderr.strip()}
        data = json.loads(r.stdout)
        results = data.get("web", {}).get("results", data.get("results", []))
        return {"ok": True, "results": results}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run_tavily(query, count=5):
    key = os.environ.get("TAVILY_API_KEY")
    if not key:
        return {"ok": False, "error": "TAVILY_API_KEY not set"}
    try:
        import requests
        resp = requests.post("https://api.tavily.com/search",
            json={"api_key": key, "query": query, "search_depth": "basic", "max_results": count},
            timeout=30)
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}"}
        data = resp.json()
        return {"ok": True, "results": data.get("results", [])}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run_firecrawl(url):
    try:
        r = subprocess.run(["firecrawl", "scrape", url], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return {"ok": False, "error": r.stderr.strip()[:200]}
        return {"ok": True, "markdown": r.stdout[:4000]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def normalize_url(url):
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}{p.path}".lower().rstrip('/')


def parse_direct_url(item):
    if isinstance(item, str):
        return item, item
    if isinstance(item, dict):
        url = item.get("url") or item.get("href") or ""
        title = item.get("name") or item.get("title") or url
        return url, title
    return "", ""


def iter_query_values(value):
    if isinstance(value, str):
        q = value.strip()
        if q:
            yield q
    elif isinstance(value, list):
        for item in value:
            yield from iter_query_values(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from iter_query_values(item)


def load_processed(task_name):
    """加载已处理的 URL 集合，支持多种路径"""
    data_dir = get_data_dir()
    candidates = [
        os.environ.get("DEDUP_LOCAL_PATH", "").replace("{task_name}", task_name),
        f"{data_dir}/cron/output/{task_name}/processed_urls.txt",
        f"./cron/output/{task_name}/processed_urls.txt",
        f"/tmp/monitor_dedup/{task_name}/processed_urls.txt",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            with open(path) as f:
                return set(line.strip() for line in f if line.strip())
    return set()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("matrix", help="Path to search matrix JSON")
    parser.add_argument("--dry-run", action="store_true", help="Only print queries, do not execute")
    parser.add_argument("--limit", type=int, default=999, help="Max entities to process")
    parser.add_argument("--output", default="/tmp/search_results.json", help="Output JSON path")
    args = parser.parse_args()

    with open(args.matrix) as f:
        matrix = json.load(f)

    entities = matrix.get("entities", [])[:args.limit]
    task_name = matrix.get("task_name", "task")
    processed = load_processed(task_name)
    all_results = []

    for ent in entities:
        name = ent.get("name", "unknown")
        print(f"\n--- 搜索: {name} ---")
        for item in ent.get("direct_urls", []):
            url, title = parse_direct_url(item)
            if not url:
                continue
            print(f"  [direct] {title}: {url}")
            if args.dry_run:
                continue
            nu = normalize_url(url)
            if nu in processed:
                continue
            fetched = run_firecrawl(url)
            all_results.append({
                "entity": name,
                "query": url,
                "lang": "direct",
                "title": title,
                "url": url,
                "source": "direct_url",
                "fetch_ok": fetched["ok"],
                "error": fetched.get("error", ""),
                "markdown": fetched.get("markdown", ""),
            })
        for lang, queries in ent.get("queries", {}).items():
            for q in list(iter_query_values(queries))[:2]:
                print(f"  [{lang}] {q}")
                if args.dry_run:
                    continue
                # 优先 Brave
                res = run_bx(q, count=5, news=(lang == "zh"))
                source = "brave"
                if not res["ok"] or not res.get("results"):
                    res = run_tavily(q, count=5)
                    source = "tavily"
                if res["ok"] and res.get("results"):
                    for item in res["results"]:
                        url = item.get("url", "")
                        nu = normalize_url(url)
                        if nu in processed:
                            continue
                        all_results.append({
                            "entity": name,
                            "query": q,
                            "lang": lang,
                            "title": item.get("title", ""),
                            "url": url,
                            "source": source
                        })
                time.sleep(1)

    for item in matrix.get("direct_urls", []):
        url, title = parse_direct_url(item)
        if not url:
            continue
        print(f"\n  [direct] {title}: {url}")
        if args.dry_run:
            continue
        nu = normalize_url(url)
        if nu in processed:
            continue
        fetched = run_firecrawl(url)
        all_results.append({
            "entity": "_direct",
            "query": url,
            "lang": "direct",
            "title": title,
            "url": url,
            "source": "direct_url",
            "fetch_ok": fetched["ok"],
            "error": fetched.get("error", ""),
            "markdown": fetched.get("markdown", ""),
        })

    # cross queries
    for lang, queries in matrix.get("cross_queries", {}).items():
        for q in list(iter_query_values(queries))[:3]:
            print(f"\n  [cross {lang}] {q}")
            if args.dry_run:
                continue
            res = run_bx(q, count=5)
            source = "brave"
            if not res["ok"] or not res.get("results"):
                res = run_tavily(q, count=5)
                source = "tavily"
            if res["ok"] and res.get("results"):
                for item in res["results"]:
                    url = item.get("url", "")
                    nu = normalize_url(url)
                    if nu in processed:
                        continue
                    all_results.append({
                        "entity": "_cross",
                        "query": q,
                        "lang": lang,
                        "title": item.get("title", ""),
                        "url": url,
                        "source": source
                    })

    # 确保输出目录存在
    out_dir = os.path.dirname(args.output)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with open(args.output, "w") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 共 {len(all_results)} 条新结果 → {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
