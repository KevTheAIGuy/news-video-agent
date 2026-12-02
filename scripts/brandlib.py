"""Shared brand loader for the pipeline.

Each project may have its own brand.json (written at scaffold time from a brand guide,
or the no-logo default). If absent, falls back to config/brand_default.json
(no logo, neutral premium palette). Brand drives: accent color (captions active word, PiP ring, CTA pill +
chevron), the CTA card (wordmark / logo / button text / colors), and the corner watermark
(only shown when a logo is present).
"""
import os, json


def hex2rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex2ass(h):
    """#RRGGBB -> ASS &H00BBGGRR& (libass primary colour)."""
    r, g, b = hex2rgb(h)
    return f"&H00{b:02X}{g:02X}{r:02X}&"


def load_brand(PROJ, SYS):
    p = os.path.join(PROJ, "brand.json")
    if not os.path.exists(p):
        p = os.path.join(SYS, "config", "brand_default.json")
    b = json.load(open(p, encoding="utf-8"))
    b.setdefault("name", None)
    b.setdefault("wordmark", None)
    b.setdefault("cta", {})
    b["cta"].setdefault("headline", "LEARN MORE")
    b["cta"].setdefault("sub", "Tap the link below")
    defaults = {"accent": "#3D7BC7", "accent2": "#6EA9EC", "dark_bg": "#0B0F17",
                "card": "#24272E", "mist": "#EAF1FB", "text": "#FFFFFF", "ink": "#14161A"}
    cols = b.get("colors") or {}
    for k, v in defaults.items():
        cols.setdefault(k, v)
    b["colors"] = cols
    lg = b.get("logo")
    if lg:
        if not os.path.isabs(lg):
            lg = os.path.join(SYS, lg)
        b["logo"] = lg if os.path.exists(lg) else None
    else:
        b["logo"] = None
    return b
