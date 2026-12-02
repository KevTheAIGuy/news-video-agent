"""THE single source of truth for every frame-size number in the engine.

Nothing else in this repo may hardcode a width, a height, a safe-zone margin, a PiP
position, a CTA card size, or a caption baseline. They all read from here, and the
templates read the same numbers through `HF.R` (render_hyperframes.py injects this
dict into window.__DATA).

Why one file: a ratio is ~30 numbers that have to agree across make_final.py,
make_captions.py, render_hyperframes.py, render_avatar.py and preview_pip.py. Copy
them into five places and the fifth one drifts, and the drift shows up as text sitting
slightly wrong in one ratio only, which nobody catches because the other ratio looked
fine.

A project picks its ratio with `"ratio": "16x9"` in spec.json. Absent that key it is
"9x16", so every project that existed before this file renders byte-identical.

Usage:
    from ratios import from_spec, get
    R = from_spec(spec)          # or get("16x9")
    W, H = R["width"], R["height"]
"""

DEFAULT = "9x16"


# ---------------------------------------------------------------------------
# 9x16 — vertical. These numbers are LIFTED VERBATIM from the pre-ratio engine.
# Do not "clean them up": they are what shipped, they are verified against real
# renders, and changing one silently re-frames every video already made.
# ---------------------------------------------------------------------------
_P = {
    "name": "9x16",
    "width": 1080,
    "height": 1920,
    "vertical": True,

    # Safe zone for every scene, overlay, caption and the CTA. Platform chrome:
    # search/status bar at the top, nav buttons and swipe-up UI at the bottom.
    "safe": {"top": 150, "bottom": 170, "side": 60},

    # Absolute minimum type sizes for legibility on a phone.
    "fonts": {"headline_min": 56, "body_min": 36, "label_min": 28},

    # Karaoke captions (make_captions.py -> ASS). PlayRes matches the frame.
    "caption": {
        "size": 66,
        "center_x": 540,
        "normal_y": 1420,      # sits above the bottom-left PiP
        "cta_y": 1030,         # lifts above the CTA card for the close
        "margin_l": 90, "margin_r": 90, "margin_v": 360,
        "outline": 5, "shadow": 3,
        "max_words": 3,
    },

    # Circular speaker PiP shown during cutaways (make_final.py).
    "pip": {
        "d": 360,              # rendered diameter
        "x": 56, "y": 1470,    # top-left of the PiP in the output frame
        "ring_w": 10,
        # Used only when spec has no explicit "pip" block: crop off the base-cropped frame.
        "fallback_crop": "crop=960:960:65:30",
    },

    # Brand CTA card, drawn with PIL then overlaid at x=0.
    "cta": {
        "cw": 1080, "ch": 650,
        "y": 1040,             # overlay y; the card slides up 130px over 0.5s on entry
        "slide": 130,
        "pad_x": 48, "pad_y": 28, "radius": 46,
        "shadow_dy": 12,
        "f_wordmark": 54, "f_button": 50, "f_sub": 38,
        "logo_h": 84, "logo_dy": -16, "logo_gap": 16,
        "top_block_h": 134,    # wordmark row height when a top line exists
        "no_top_offset": 96,   # y offset from the card top when there is no wordmark/logo
        "pill_w": 740, "pill_h": 128, "pill_radius": 64,
        "sub_dy": 34,
        "chev_dy": 86, "chev_dx": 32, "chev_h": 32, "chev_w": 12,
    },

    # Corner watermark, only drawn when the brand has a logo.
    "watermark": {"h": 96, "x": 46, "y": 54},

    # Regions a template must keep key content OUT of.
    "exclude": {
        "pip_x_max": 430, "pip_y_min": 1450,     # bottom-left PiP during cutaways
        "caption_band": [1340, 1440],
    },
}


def _portrait_base(cropx):
    """The 16:9 HeyGen render scaled to frame height, then cropped to 1080 wide."""
    return f"scale=-2:1920,crop=1080:1920:{cropx}:0"


# ---------------------------------------------------------------------------
# 16x9 — horizontal. NEW. The avatar needs no crop at all here, because HeyGen
# already renders 16:9, so `avatar_crop_x` is simply unused in this ratio.
#
# Type does not scale by width. A landscape frame is 1080 tall against the
# vertical frame's 1920, and legibility follows height, so sizes come down. They
# do not come all the way down by the 0.5625 height ratio, because landscape is
# watched further from a bigger screen where slightly smaller type still reads.
#
# Margins follow broadcast title-safe (about 5% of the frame) rather than the
# phone-chrome margins, since a landscape export is not fighting a feed UI.
# ---------------------------------------------------------------------------
_L = {
    "name": "16x9",
    "width": 1920,
    "height": 1080,
    "vertical": False,

    "safe": {"top": 60, "bottom": 90, "side": 96},

    "fonts": {"headline_min": 44, "body_min": 30, "label_min": 24},

    "caption": {
        "size": 52,
        "center_x": 960,
        "normal_y": 980,
        # Captions do NOT move during the close in landscape. Vertical has 1920px of
        # height, so it can park a tall CTA card low and lift the captions above it onto
        # the presenter's chest. A 1080px frame has no such spare band: lifting put the
        # captions across the presenter's eyes. Raising the card instead leaves the
        # caption row untouched all the way through, which also reads as steadier.
        "cta_y": 980,
        "margin_l": 160, "margin_r": 160, "margin_v": 100,
        "outline": 4, "shadow": 3,
        "max_words": 4,        # a wider frame fits another word per chunk comfortably
    },

    # Vertical stacks captions above the PiP because it has 1920px of height to spend.
    # Landscape does not, so the PiP sits beside the caption column instead: it clears
    # the band vertically as well, which keeps it honest if a chunk ever runs long.
    "pip": {
        "d": 280,
        "x": 64, "y": 636,
        "ring_w": 8,
        "fallback_crop": "crop=810:810:555:135",
    },

    # Full-width card like vertical, so the x=0 overlay and the slide-up entry are
    # unchanged. Sits in the lower-middle: high enough that its painted bottom clears
    # the caption row (so captions never have to move), low enough that it still reads
    # as a close rather than a mid-frame slab.
    "cta": {
        "cw": 1920, "ch": 480,
        "y": 400,
        "slide": 110,
        "pad_x": 300, "pad_y": 24, "radius": 40,
        "shadow_dy": 10,
        "f_wordmark": 48, "f_button": 44, "f_sub": 34,
        "logo_h": 74, "logo_dy": -14, "logo_gap": 14,
        "top_block_h": 118,
        "no_top_offset": 84,
        "pill_w": 660, "pill_h": 112, "pill_radius": 56,
        "sub_dy": 30,
        "chev_dy": 74, "chev_dx": 28, "chev_h": 28, "chev_w": 10,
    },

    "watermark": {"h": 78, "x": 52, "y": 44},

    "exclude": {
        "pip_x_max": 410, "pip_y_min": 610,
        "caption_band": [940, 1020],
    },
}


def _landscape_base(cropx):
    """HeyGen already renders 16:9. No crop, so avatar_crop_x is ignored here."""
    return "scale=1920:1080"


_BASE = {"9x16": _portrait_base, "16x9": _landscape_base}
_ALL = {"9x16": _P, "16x9": _L}

# Aliases so a spec written by hand still resolves.
_ALIAS = {
    "9:16": "9x16", "vertical": "9x16", "portrait": "9x16", "1080x1920": "9x16",
    "16:9": "16x9", "horizontal": "16x9", "landscape": "16x9", "1920x1080": "16x9",
}


def names():
    return list(_ALL)


def get(name=None):
    """Resolve a ratio dict by name. Unknown names fail loudly rather than
    silently falling back, because a typo that quietly renders vertical is the
    exact failure this module exists to prevent."""
    key = (name or DEFAULT)
    key = _ALIAS.get(str(key).strip().lower(), key)
    if key not in _ALL:
        raise SystemExit(
            f"unknown ratio {name!r}; use one of {names()} "
            f"(or an alias: {', '.join(sorted(_ALIAS))})"
        )
    return _ALL[key]


def from_spec(spec):
    """The ratio a project renders at. No "ratio" key means 9x16, so every
    project written before this module existed is untouched."""
    return get((spec or {}).get("ratio"))


def base_filter(R, cropx):
    """The ffmpeg filter that turns the raw 16:9 talking head into the base layer."""
    return _BASE[R["name"]](cropx)


def wh(R):
    return R["width"], R["height"]


def for_template(R):
    """The subset injected into window.__DATA for templates to read as HF.R.
    Templates need to place things and stay legal; they never need the ffmpeg or
    PIL numbers, so those stay out of the browser."""
    return {
        "name": R["name"],
        "width": R["width"], "height": R["height"],
        "vertical": R["vertical"],
        "safe": dict(R["safe"]),
        "fonts": dict(R["fonts"]),
        "exclude": {k: (list(v) if isinstance(v, list) else v)
                    for k, v in R["exclude"].items()},
    }


def demo():
    """Self-check: the 9x16 numbers must still be exactly what shipped before this
    module existed, or every past project re-renders differently."""
    p = get("9x16")
    assert (p["width"], p["height"]) == (1080, 1920)
    assert p["caption"]["size"] == 66 and p["caption"]["center_x"] == 540
    assert p["caption"]["normal_y"] == 1420 and p["caption"]["cta_y"] == 1030
    assert (p["caption"]["margin_l"], p["caption"]["margin_v"]) == (90, 360)
    assert p["pip"]["d"] == 360 and (p["pip"]["x"], p["pip"]["y"]) == (56, 1470)
    assert (p["cta"]["cw"], p["cta"]["ch"], p["cta"]["y"]) == (1080, 650, 1040)
    assert p["cta"]["pill_w"] == 740 and p["cta"]["f_button"] == 50
    assert p["watermark"] == {"h": 96, "x": 46, "y": 54}
    assert base_filter(p, 1166) == "scale=-2:1920,crop=1080:1920:1166:0"
    assert p["safe"] == {"top": 150, "bottom": 170, "side": 60}

    l = get("16x9")
    assert (l["width"], l["height"]) == (1920, 1080)
    assert base_filter(l, 1166) == "scale=1920:1080", "landscape must not crop"

    # Aliases and defaults.
    assert get() is p and get("16:9") is l and get("landscape") is l
    assert from_spec({}) is p, "a spec with no ratio key must stay vertical"
    assert from_spec({"ratio": "16x9"}) is l
    try:
        get("4x3")
    except SystemExit:
        pass
    else:
        raise AssertionError("an unknown ratio must fail loudly, not default")

    # Layout laws. Every one of these was written after a probe frame showed the
    # numbers colliding on screen, so they earn their place: they fail here instead
    # of shipping as text sitting slightly wrong in one ratio only.
    for R in _ALL.values():
        W, H = wh(R)
        pip, cap, ex, cta, safe = (R["pip"], R["caption"], R["exclude"],
                                   R["cta"], R["safe"])
        n = R["name"]
        b0, b1 = ex["caption_band"]

        # Everything stays inside its own frame.
        assert pip["x"] + pip["d"] <= W, f"{n}: PiP runs off the right edge"
        assert pip["y"] + pip["d"] <= H, f"{n}: PiP runs off the bottom"
        assert cap["center_x"] * 2 == W, f"{n}: captions are not centred"
        assert 0 < cap["cta_y"] < H and 0 < cap["normal_y"] < H
        assert cta["y"] + cta["ch"] <= H, f"{n}: CTA card overflows the frame"
        assert cta["cw"] <= W
        assert cta["pill_w"] < cta["cw"] - 2 * cta["pad_x"], \
            f"{n}: CTA pill is wider than the card body"

        # The reserved band has to be where the captions actually are.
        assert b0 < cap["normal_y"] <= b1 + 40, \
            f"{n}: the caption band does not match the caption baseline"

        # The PiP must not sit in the caption band. Vertical clears it by stacking
        # below; landscape clears it by sitting above. Either is fine, overlapping
        # is not.
        assert pip["y"] + pip["d"] <= b0 or pip["y"] >= b1, \
            f"{n}: the PiP overlaps the caption band ({pip['y']}-{pip['y']+pip['d']} vs {b0}-{b1})"

        # During the close, captions must not overlap the CTA card. They may clear it
        # either way: vertical lifts them above the card, landscape raises the card and
        # leaves them where they are. So test the actual overlap, not one arrangement.
        #
        # The card is overlaid at cta["y"] but its visible rounded edge is inset by
        # pad_y, so the painted band is [y+pad_y, y+ch-pad_y] (1068-1662 in vertical,
        # and 1068 is the number make_captions.py's own comment quotes).
        # With \\an2 the caption text hangs upward from its baseline.
        card_top = cta["y"] + cta["pad_y"]
        card_bot = cta["y"] + cta["ch"] - cta["pad_y"]

        def cap_box(baseline):
            return (baseline - cap["size"] * 1.25, baseline)

        t, b = cap_box(cap["cta_y"])
        assert b <= card_top - 20 or t >= card_bot + 20, (
            f"{n}: CTA captions occupy {t:.0f}-{b:.0f} and the card is painted "
            f"{card_top}-{card_bot}; they overlap"
        )

        # And the NORMAL caption row has to be the reason the close moves something.
        # If it already clears the card, cta_y must not move at all: a pointless lift
        # is what put the captions across the presenter's face in landscape.
        nt, nb = cap_box(cap["normal_y"])
        normal_is_clear = nb <= card_top - 20 or nt >= card_bot + 20
        if normal_is_clear:
            assert cap["cta_y"] == cap["normal_y"], (
                f"{n}: the normal caption row already clears the CTA card, so cta_y "
                f"should stay at {cap['normal_y']}, not move to {cap['cta_y']}"
            )

        # The CTA card's own contents must fit inside its height, or the chevron
        # silently clips off the bottom of a card that still looks fine in a thumbnail.
        ly = cta["pad_y"] + 52
        py0 = ly + cta["top_block_h"]
        sy = py0 + cta["pill_h"] + cta["sub_dy"]
        needed = sy + cta["chev_dy"] + cta["chev_h"] + cta["pad_y"]
        assert needed <= cta["ch"], \
            f"{n}: CTA content needs {needed}px but the card is only {cta['ch']}px tall"

        # The PiP has to live inside the exclusion zone templates are told to avoid,
        # or a card will happily draw underneath it.
        assert pip["x"] + pip["d"] <= ex["pip_x_max"], \
            f"{n}: pip_x_max {ex['pip_x_max']} does not cover the PiP"
        assert pip["y"] >= ex["pip_y_min"], \
            f"{n}: pip_y_min {ex['pip_y_min']} does not cover the PiP"

        # Safe margins have to leave a usable frame and the type floors have to be legible.
        assert safe["top"] + safe["bottom"] < H // 2 and safe["side"] * 2 < W // 2
        assert R["fonts"]["headline_min"] > R["fonts"]["body_min"] > R["fonts"]["label_min"] >= 24

        assert for_template(R)["width"] == W
    print(f"ratios OK: {names()}")


if __name__ == "__main__":
    demo()
