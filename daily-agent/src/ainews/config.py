"""Config + secrets loader. Fails loud on missing required values."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "config.yaml"
# Secrets: AINEWS_ENV_FILE if set, else ~/.secrets/ainews.env (keeps keys out of synced folders),
# else daily-agent/.env.
_SECRETS_ENV = Path(os.environ.get("AINEWS_ENV_FILE") or (Path.home() / ".secrets" / "ainews.env"))
ENV_PATH = _SECRETS_ENV if _SECRETS_ENV.exists() else REPO_ROOT / ".env"


class HeyGenCfg(BaseModel):
    avatar_id: str = ""
    voice_id: str = ""
    # "avatar" = motion video avatar; "talking_photo" = animated photo
    character_type: str = "avatar"
    engine: str = "digital_twin"
    aspect_ratio: str = "9x16"
    prefer_alpha: bool = True


class BrandCfg(BaseModel):
    primary: str
    accent: str
    ink: str
    paper: str
    caption_highlight: str
    font_display: str
    font_body: str
    wordmark_text: str
    logo_path: str


class VoiceCfg(BaseModel):
    presenter_name: str = "the presenter"
    brand_name: str = ""
    opener: str = ""
    banned_last_word: str = ""
    signoff_example: str = "More tomorrow."
    cta_headline: str = "MORE TOMORROW"
    cta_sub: str = "Follow for more"


class VideoCfg(BaseModel):
    route: str = "short-kit"
    engine_root: str = ""


class ScriptCfg(BaseModel):
    target_seconds: int
    max_seconds: int
    words_per_second: float
    forbidden_words: list[str]


class CaptionsCfg(BaseModel):
    style: str = "chunked_pop"
    words_per_chunk_min: int = 2
    words_per_chunk_max: int = 3


class PlatformCaption(BaseModel):
    max_chars: int
    hashtags: int


class BlotatoCfg(BaseModel):
    brand_hashtags: list[str]
    captions: dict[str, PlatformCaption]


class AirtableCfg(BaseModel):
    workspace_id_env: str = "AIRTABLE_WORKSPACE_ID"
    base_name_format: str = "AINews {year}-{month:02d}"
    table_name: str = "Episodes"


class ScheduleCfg(BaseModel):
    timezone: str = "America/New_York"
    morning_cron: str
    watcher_cron: str
    expire_at_hour: int = 23


class BehaviorCfg(BaseModel):
    dry_run: bool = False
    heygen_poll_interval_s: int = 10
    heygen_timeout_s: int = 900
    retries: int = 3
    retry_base_s: int = 2
    final_bitrate_kbps: int = 4000


class Settings(BaseModel):
    heygen: HeyGenCfg
    brand: BrandCfg
    voice: VoiceCfg = Field(default_factory=VoiceCfg)
    video: VideoCfg = Field(default_factory=VideoCfg)
    script: ScriptCfg
    captions: CaptionsCfg
    publisher: str = "blotato"
    blotato: BlotatoCfg
    airtable: AirtableCfg
    schedule: ScheduleCfg
    behavior: BehaviorCfg

    # Loaded from env, not yaml
    env: dict[str, str] = Field(default_factory=dict)


REQUIRED_ENV_KEYS = [
    # Note: research uses FREE sources (Hacker News + Google News RSS) — no Perplexity key needed.
    "HEYGEN_API_KEY",
    "ELEVENLABS_API_KEY",
    "BLOTATO_API_KEY",
    "AIRTABLE_API_KEY",
    "AIRTABLE_WORKSPACE_ID",
]
# At least one of these must be set (Claude API access)
LLM_KEY_ALTERNATIVES = ["ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"]


class ConfigError(RuntimeError):
    pass


def _load_yaml() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise ConfigError(f"config.yaml not found at {CONFIG_PATH}")
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_env() -> dict[str, str]:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)
    env: dict[str, str] = {}
    missing: list[str] = []
    for k in REQUIRED_ENV_KEYS:
        v = os.getenv(k, "").strip()
        if not v:
            missing.append(k)
        env[k] = v
    # LLM access
    has_llm = any(os.getenv(k, "").strip() for k in LLM_KEY_ALTERNATIVES)
    for k in LLM_KEY_ALTERNATIVES:
        env[k] = os.getenv(k, "").strip()
    if not has_llm:
        missing.append("(ANTHROPIC_API_KEY or OPENROUTER_API_KEY)")
    if missing:
        joined = ", ".join(missing)
        raise ConfigError(
            f"Missing required environment variables: {joined}. "
            f"Copy .env.example to .env and fill them in."
        )
    return env


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Loaded once per process. Fails loud."""
    raw = _load_yaml()
    env = _load_env()
    settings = Settings(env=env, **raw)
    return settings


def reload_settings() -> Settings:
    get_settings.cache_clear()
    return get_settings()


def heygen_ids_configured(s: Settings) -> bool:
    return bool(s.heygen.avatar_id) and bool(s.heygen.voice_id)
