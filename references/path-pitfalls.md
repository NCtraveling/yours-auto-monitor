# Path Resolution Pitfalls

## Empty env-var concatenation → absolute path bug

**Symptom**: `os.environ.get("MONITOR_DATA_DIR", "") + "/cron/output/..."` produces `/cron/output/...` when the env var is unset or empty. `os.makedirs()` then tries to create `/cron` at filesystem root and fails with `OSError: [Errno 30] Read-only file system`.

**Fix**: Always guard against empty-string concatenation:

```python
# BAD
candidates = [
    os.environ.get("MONITOR_DATA_DIR", "") + "/cron/output/...",
]

# GOOD
candidates = [
    os.environ.get("DEDUP_LOCAL_PATH"),
    os.environ.get("MONITOR_DATA_DIR", "").rstrip("/") + "/cron/output/..." if os.environ.get("MONITOR_DATA_DIR") else None,
    "./data/cron/output/...",
]
# Then filter out None / empty strings before use
```

**Applied in**: `scripts/dedup_check.py` `get_default_local_path()` (2026-06-10).

## General rule for this skill

All scripts must:
1. Accept `--env-file` CLI argument
2. Use `find_env_file()` helper with fallback chain (cli arg → cwd → parent → home)
3. Never hardcode agent-specific paths (`~/.hermes/`, `~/.claude/`, etc.)
4. Use relative paths (`./data/...`) or env-var-driven paths as defaults
