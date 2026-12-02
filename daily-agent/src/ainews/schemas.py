"""Pydantic models for cross-module data."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


Layout = Literal["FULL", "SHRINK_BOTTOM", "GRAPHIC_ONLY"]
GraphicHint = Literal[
    "BIG_STAT", "LOGO_DROP", "BULLET_REVEAL", "COMPARE_TWO", "HEADLINE_CARD", "NONE"
]


class ResearchItem(BaseModel):
    headline: str
    summary: str
    why_it_matters: str
    source_name: str
    source_url: str
    published_at: Optional[str] = None


class ResearchOut(BaseModel):
    items: list[ResearchItem]
    freshness_fallback: bool = False
    raw: dict | None = None


class Beat(BaseModel):
    id: int
    text_span: str
    intent: str
    suggested_layout: Layout
    graphic_hint: GraphicHint = "NONE"
    graphic_payload: dict = Field(default_factory=dict)  # filled in stage 4


class Script(BaseModel):
    headline: str
    ranking_rationale: str
    script_text: str
    word_count: int
    estimated_seconds: float
    beats: list[Beat]
    chosen_story_source_urls: list[str]


class TranscriptWord(BaseModel):
    word: str
    start_ms: int
    end_ms: int


class Transcript(BaseModel):
    words: list[TranscriptWord]
    source: Literal["heygen", "elevenlabs"]


class CaptionChunk(BaseModel):
    text: str
    start_ms: int
    end_ms: int


class EditBeat(BaseModel):
    id: int
    layout: Layout
    start_ms: int
    end_ms: int
    text: str
    graphic_hint: GraphicHint
    graphic_payload: dict
    captions: list[CaptionChunk]


class EditSpec(BaseModel):
    date: str
    version: int
    duration_ms: int
    brand: dict
    beats: list[EditBeat]


class PlatformReceipt(BaseModel):
    platform: str
    account_id: str
    success: bool
    post_id: str | None = None
    url: str | None = None
    error: str | None = None
    ts: str
