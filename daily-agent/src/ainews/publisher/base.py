"""Publisher protocol."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ..schemas import PlatformReceipt, Script


class Publisher(Protocol):
    def list_accounts(self) -> list[dict]: ...

    def publish(
        self,
        video_path: Path,
        script: Script,
        per_platform_captions: dict[str, str],
    ) -> list[PlatformReceipt]: ...
