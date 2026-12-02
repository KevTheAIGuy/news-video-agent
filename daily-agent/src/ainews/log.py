"""Logger: rich console + JSON file, with a redact filter that scrubs known secrets."""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.logging import RichHandler

_console = Console()
_SECRETS_CACHE: set[str] = set()


def _refresh_secrets() -> None:
    """Pull current env values for known sensitive keys so the redact filter can scrub them."""
    keys = [
        "PERPLEXITY_API_KEY", "HEYGEN_API_KEY", "ELEVENLABS_API_KEY",
        "BLOTATO_API_KEY", "AIRTABLE_API_KEY", "ANTHROPIC_API_KEY",
        "OPENROUTER_API_KEY", "OPENAI_API_KEY",
    ]
    for k in keys:
        v = os.getenv(k, "").strip()
        if v and len(v) >= 12:
            _SECRETS_CACHE.add(v)


class _RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not _SECRETS_CACHE:
            return True
        msg = str(record.getMessage())
        for secret in _SECRETS_CACHE:
            if secret in msg:
                msg = msg.replace(secret, "***REDACTED***")
        record.msg = msg
        record.args = ()
        return True


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


_configured = False


def setup_logging(run_log_path: Path | None = None, verbose: bool = False) -> logging.Logger:
    global _configured
    _refresh_secrets()
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if verbose else logging.INFO)

    if not _configured:
        # Console
        ch = RichHandler(console=_console, rich_tracebacks=True, show_time=False,
                         show_path=False, markup=False)
        ch.setLevel(logging.INFO)
        ch.addFilter(_RedactFilter())
        root.addHandler(ch)
        _configured = True

    if run_log_path is not None:
        run_log_path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(run_log_path, encoding="utf-8")
        fh.setFormatter(_JsonFormatter())
        fh.addFilter(_RedactFilter())
        fh.setLevel(logging.DEBUG)
        # remove any previous file handler from prior run
        for h in list(root.handlers):
            if isinstance(h, logging.FileHandler) and h is not fh:
                root.removeHandler(h)
        root.addHandler(fh)

    return logging.getLogger("ainews")


def get_logger(name: str = "ainews") -> logging.Logger:
    return logging.getLogger(name)
