"""`ainews heygen list` — print your private avatars + voices with IDs."""
from __future__ import annotations

import os

import httpx
from rich.console import Console
from rich.table import Table

HEYGEN_API = "https://api.heygen.com"
console = Console()


def _headers() -> dict[str, str]:
    return {"X-Api-Key": os.environ["HEYGEN_API_KEY"], "Accept": "application/json"}


def list_avatars() -> list[dict]:
    """List private avatar groups + looks via v2 endpoints."""
    out: list[dict] = []
    with httpx.Client(timeout=30.0) as c:
        # Avatar groups
        try:
            r = c.get(f"{HEYGEN_API}/v2/avatar_group.list",
                      headers=_headers(), params={"include_public": "false"})
            if r.status_code == 200:
                groups = r.json().get("data", {}).get("avatar_group_list", [])
                for g in groups:
                    out.append({
                        "type": "group",
                        "id": g.get("id"),
                        "name": g.get("name"),
                        "looks": g.get("num_looks"),
                    })
        except Exception:
            pass
        # Avatars (single avatars)
        try:
            r = c.get(f"{HEYGEN_API}/v2/avatars", headers=_headers())
            if r.status_code == 200:
                avs = r.json().get("data", {}).get("avatars", [])
                for a in avs:
                    out.append({
                        "type": "avatar",
                        "id": a.get("avatar_id"),
                        "name": a.get("avatar_name"),
                        "looks": None,
                    })
        except Exception:
            pass
    return out


def list_voices() -> list[dict]:
    out: list[dict] = []
    with httpx.Client(timeout=30.0) as c:
        try:
            r = c.get(f"{HEYGEN_API}/v2/voices", headers=_headers())
            if r.status_code == 200:
                voices = r.json().get("data", {}).get("voices", [])
                for v in voices:
                    out.append({
                        "id": v.get("voice_id"),
                        "name": v.get("name"),
                        "lang": v.get("language"),
                        "gender": v.get("gender"),
                    })
        except Exception:
            pass
    return out


def print_all() -> None:
    avatars = list_avatars()
    voices = list_voices()

    at = Table(title="HeyGen avatars (private)", show_lines=False)
    at.add_column("Type"); at.add_column("ID"); at.add_column("Name"); at.add_column("Looks")
    for a in avatars:
        at.add_row(a["type"], str(a["id"]), str(a["name"]), str(a.get("looks") or ""))
    console.print(at)

    vt = Table(title="HeyGen voices", show_lines=False)
    vt.add_column("ID"); vt.add_column("Name"); vt.add_column("Lang"); vt.add_column("Gender")
    for v in voices[:50]:
        vt.add_row(str(v["id"]), str(v["name"]), str(v.get("lang") or ""),
                   str(v.get("gender") or ""))
    console.print(vt)
    console.print(
        "\n[bold]Paste your chosen avatar_id and voice_id into config.yaml under [heygen][/bold]"
    )
