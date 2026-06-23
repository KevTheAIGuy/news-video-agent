"""Minimal .env loader — no dependencies.

Loads KEY=VALUE lines from the repo-root .env into os.environ so the pipeline
scripts pick up your API keys automatically. Real environment variables already
set in your shell always win (this never overwrites them), so it is safe to use
alongside system env vars or Claude Code's environment.

Usage (already wired into the scripts that need keys):
    import _env; _env.load()
"""
import os


def load(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(path):
        return
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v
