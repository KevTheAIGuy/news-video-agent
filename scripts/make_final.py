#!/usr/bin/env python
"""Step 8 - Compose the branded cut for <project> from spec.json, at the ratio
spec["ratio"] names (9x16 by default, 16x9 optional - every number comes from ratios.py):
full-bleed avatar + b-roll cutaways (cross dissolve) + circular speaker PiP during
cutaways + brand CTA card + (optional) corner watermark + burned karaoke captions.

Branding comes from the project's brand.json (via brandlib). If a brand has no logo,
the corner watermark is skipped and the CTA card shows no logo, but the brand colors are
still used everywhere. If there is no brand.json at all, config/brand_default.json is used.
Usage: python make_final.py <project>"""
import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
from brandlib import load_brand, hex2rgb
import ratios
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
spec = json.load(open(os.path.join(PROJ, "spec.json")))
R = ratios.from_spec(spec); W, H = ratios.wh(R)   # every frame number below comes from here
B = load_brand(PROJ, SYS); C = B["colors"]; LOGO = B["logo"]
brolls = spec["brolls"]; CTA_START = spec["cta_start"]; DUR = spec["duration"]
CROPX = spec.get("avatar_crop_x", 1166)   # x-offset of the 1080-wide vertical crop (center the face)
ACCENT = hex2rgb(C["accent"]) + (255,)
TEXTC = hex2rgb(C["text"]) + (255,)
CARD = hex2rgb(C["card"]) + (242,)
MIST = hex2rgb(C["mist"]) + (255,)
GEN = os.path.join(PROJ, "_assets"); os.makedirs(GEN, exist_ok=True)

# circle mask + accent ring. The 5px/4px insets were tuned against the 360px vertical
# PiP, so they scale with the diameter instead of staying literal.
PIP = R["pip"]; D = PIP["d"]
mi = int(round(D * 5 / 360.0)); ri = int(round(D * 4 / 360.0))
m = Image.new("L", (D, D), 0); ImageDraw.Draw(m).ellipse([mi, mi, D - mi, D - mi], fill=255)
MASK = os.path.join(GEN, "mask.png"); m.save(MASK)
rg = Image.new("RGBA", (D, D), (0, 0, 0, 0)); ImageDraw.Draw(rg).ellipse([ri, ri, D - ri, D - ri], outline=ACCENT, width=PIP["ring_w"])
RING = os.path.join(GEN, "ring.png"); rg.save(RING)

# brand CTA card
def font(sz, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if bold else "arial.ttf"), sz)
T = R["cta"]
CW, CH = T["cw"], T["ch"]
cta = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); dc = ImageDraw.Draw(cta)
cx0, cy0, cx1, cy1 = T["pad_x"], T["pad_y"], CW - T["pad_x"], CH - T["pad_y"]
RAD = T["radius"]
dc.rounded_rectangle([cx0, cy0 + T["shadow_dy"], cx1, cy1 + T["shadow_dy"]], radius=RAD, fill=(0, 0, 0, 95))
dc.rounded_rectangle([cx0, cy0, cx1, cy1], radius=RAD, fill=CARD)
dc.rounded_rectangle([cx0, cy0, cx1, cy1], radius=RAD, outline=(212, 222, 236, 70), width=2)

# top line: optional logo mark + optional wordmark (two-tone list, single string, or none)
fw = font(T["f_wordmark"])
mk = None
if LOGO:
    mk = Image.open(LOGO).convert("RGBA"); mh = T["logo_h"]
    mk = mk.resize((int(mk.width * mh / mk.height), mh))
wm = B.get("wordmark")
wm_parts = []
if isinstance(wm, list):
    wm_parts = [(t, ACCENT if i % 2 == 0 else TEXTC) for i, t in enumerate(wm)]
elif isinstance(wm, str) and wm.strip():
    wm_parts = [(wm, TEXTC)]
wm_w = sum(dc.textlength(t, font=fw) for t, _ in wm_parts)
has_top = (mk is not None) or bool(wm_parts)
ly = cy0 + 52
if has_top:
    gap = T["logo_gap"] if (mk is not None and wm_parts) else 0
    total = (mk.width if mk else 0) + gap + wm_w
    lx = (CW - total) / 2
    if mk is not None:
        cta.alpha_composite(mk, (int(lx), int(ly + T["logo_dy"])))
    tx = lx + ((mk.width + gap) if mk else 0)
    for t, col in wm_parts:
        dc.text((tx, ly), t, font=fw, fill=col); tx += dc.textlength(t, font=fw)
    py0 = ly + T["top_block_h"]
else:
    py0 = cy0 + T["no_top_offset"]
fb = font(T["f_button"]); pill_w, pill_h = T["pill_w"], T["pill_h"]; px0 = (CW - pill_w) // 2
dc.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=T["pill_radius"], fill=ACCENT)
btn = B["cta"]["headline"]; bb = dc.textbbox((0, 0), btn, font=fb)
dc.text(((CW - (bb[2] - bb[0])) / 2, py0 + (pill_h - (bb[3] - bb[1])) / 2 - bb[1]), btn, font=fb, fill=TEXTC)
fs = font(T["f_sub"]); sub = B["cta"]["sub"]; sb = dc.textbbox((0, 0), sub, font=fs); sy = py0 + pill_h + T["sub_dy"]
dc.text(((CW - (sb[2] - sb[0])) / 2, sy), sub, font=fs, fill=MIST)
chx, chy = CW / 2, sy + T["chev_dy"]
dc.line([(chx - T["chev_dx"], chy), (chx, chy + T["chev_h"]), (chx + T["chev_dx"], chy)],
        fill=ACCENT, width=T["chev_w"], joint="curve")
CTA = os.path.join(GEN, "cta_card.png"); cta.save(CTA)
CTA_Y = T["y"]

AV = os.path.join(PROJ, "talking_head.mp4"); BR = os.path.join(PROJ, "broll")
base_crop = ratios.base_filter(R, CROPX)   # landscape needs no crop, so CROPX is unused there
parts = [f"[0:v]{base_crop},setsar=1,fps=30[base]"]
prev = "base"; inputs = ["-i", AV]; idx = 1; pip_terms = []
for i, b in enumerate(brolls):
    s = b["start"]; e = s + b["dur"]
    nxt = brolls[i + 1] if i + 1 < len(brolls) else None
    contig_next = nxt is not None and abs(nxt["start"] - e) < 0.30
    inputs += ["-i", os.path.join(BR, b["file"])]
    if contig_next:
        # The next cutaway begins exactly where this one ends. Don't fade back to the
        # avatar in between (that briefly flashes the full-screen avatar). Instead hold
        # this cutaway's last frame and let the next one cross-dissolve in ON TOP of it,
        # so the transition goes scene -> scene with no avatar showing through.
        ee = e + 0.25
        parts.append(f"[{idx}:v]fps=30,format=yuva420p,tpad=stop_mode=clone:stop_duration=0.3,"
                     f"setpts=PTS-STARTPTS+{s}/TB,fade=t=in:st={s}:d=0.25:alpha=1[bv{idx}]")
        parts.append(f"[{prev}][bv{idx}]overlay=0:0:eof_action=pass:enable='between(t,{s},{ee})'[ov{idx}]")
    else:
        parts.append(f"[{idx}:v]fps=30,format=yuva420p,setpts=PTS-STARTPTS+{s}/TB,"
                     f"fade=t=in:st={s}:d=0.25:alpha=1,fade=t=out:st={e-0.25}:d=0.25:alpha=1[bv{idx}]")
        parts.append(f"[{prev}][bv{idx}]overlay=0:0:eof_action=pass:enable='between(t,{s},{e})'[ov{idx}]")
    prev = f"ov{idx}"; pip_terms.append(f"between(t,{s},{e})"); idx += 1
cta_i = idx; inputs += ["-loop", "1", "-framerate", "30", "-i", CTA]; idx += 1
mask_i = idx; inputs += ["-loop", "1", "-framerate", "30", "-i", MASK]; idx += 1
ring_i = idx; inputs += ["-loop", "1", "-framerate", "30", "-i", RING]; idx += 1
mark_i = None
if LOGO:
    mark_i = idx; inputs += ["-loop", "1", "-framerate", "30", "-i", LOGO]; idx += 1
# Circular PiP, accent ring. Preferred: spec["pip"]={size,x,y} crops a face-centered
# head-and-shoulders square straight from the RAW avatar, so the PiP is consistently
# framed on every look (set + verified with scripts/preview_pip.py). Fallback (no pip
# in spec): the old fixed crop off the base-cropped frame. Optional spec["pip"]["src"]
# names an alternate project file to crop from (multicam projects: ALWAYS the main
# head-on angle, never the side or the composed cut).
pip = spec.get("pip")
if pip:
    pip_in = "0:v"
    if pip.get("src"):
        pip_i = idx; inputs += ["-i", os.path.join(PROJ, pip["src"])]; idx += 1
        pip_in = f"{pip_i}:v"
    parts.append(f"[{pip_in}]crop={pip['size']}:{pip['size']}:{pip['x']}:{pip['y']},fps=30,scale={D}:{D},setsar=1[pipsq]")
else:
    parts.append(f"[0:v]{base_crop},fps=30,{PIP['fallback_crop']},scale={D}:{D},setsar=1[pipsq]")
parts.append(f"[pipsq][{mask_i}:v]alphamerge[pipc]")
parts.append(f"[pipc][{ring_i}:v]overlay=0:0[pipr]")
pip_en = "+".join(pip_terms) if pip_terms else "0"
parts.append(f"[{prev}][pipr]overlay={PIP['x']}:{PIP['y']}:enable='{pip_en}'[withpip]"); prev = "withpip"
# Optional transparent motion-graphic overlay over the talking head (a HyperFrames alpha
# render, e.g. step titles / keyword badges / progress bar). Composited above the
# avatar+cutaways+PiP but below the CTA card and captions. It is authored transparent
# outside its beats and its segments are disjoint from cutaway windows (check_overlay.py),
# so it never fights the cutaways. With no spec["overlay"], the graph is unchanged.
ov_cfg = spec.get("overlay")
if ov_cfg and ov_cfg.get("file") and os.path.exists(os.path.join(PROJ, ov_cfg["file"])):
    ov_i = idx; inputs += ["-i", os.path.join(PROJ, ov_cfg["file"])]; idx += 1
    parts.append(f"[{ov_i}:v]fps=30,format=yuva420p,setpts=PTS-STARTPTS[ovl]")
    parts.append(f"[{prev}][ovl]overlay=0:0:eof_action=pass[withov]"); prev = "withov"
parts.append(f"[{cta_i}:v]format=rgba,fade=t=in:st={CTA_START}:d=0.35:alpha=1[ctaf]")
parts.append(f"[{prev}][ctaf]overlay=x=0:"
             f"y='{CTA_Y}+if(lt(t,{CTA_START}+0.5),(1-(t-{CTA_START})/0.5)*{T['slide']},0)':"
             f"enable='between(t,{CTA_START},{DUR})'[vc]")
last_v = "vc"
if LOGO:
    WM = R["watermark"]
    parts.append(f"[{mark_i}:v]scale=-1:{WM['h']}[wm]")
    parts.append(f"[vc][wm]overlay={WM['x']}:{WM['y']}[vw]")
    last_v = "vw"
parts.append(f"[{last_v}]subtitles=captions.ass[vout]")

# ---- audio: VO (0:a) + optional subtle background music + optional timed SFX ----
# music.mp3 (or spec["music"]={file,vol}) is mixed quietly UNDER the VO; spec["sfx"] is a
# list of {file, t, vol} placed at exact times (always verify with scripts/check_sfx.py so
# each effect hits on time). amix sums them (normalize=0) and a limiter guards clipping.
# With no music and no sfx, the VO is mapped through unchanged.
amap = "0:a"
music_cfg = spec.get("music")
if not music_cfg and os.path.exists(os.path.join(PROJ, "music.mp3")):
    music_cfg = {"file": "music.mp3", "vol": 0.13}
sfx_list = spec.get("sfx", [])
if music_cfg or sfx_list:
    parts.append("[0:a]aformat=sample_rates=44100:channel_layouts=stereo[vo]")
    alabels = ["vo"]
    if music_cfg:
        mi = idx; inputs += ["-i", os.path.join(PROJ, music_cfg["file"])]; idx += 1
        mvol = music_cfg.get("vol", 0.13); fo = max(0.0, DUR - 1.5)
        parts.append(f"[{mi}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={mvol},"
                     f"afade=t=in:st=0:d=0.5,afade=t=out:st={fo}:d=1.5[mus]")
        alabels.append("mus")
    for j, sfx in enumerate(sfx_list):
        si = idx; inputs += ["-i", os.path.join(PROJ, sfx["file"])]; idx += 1
        ms = int(round(float(sfx["t"]) * 1000)); vol = sfx.get("vol", 0.3)
        parts.append(f"[{si}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                     f"adelay={ms}:all=1,volume={vol}[sfx{j}]")
        alabels.append(f"sfx{j}")
    mixin = "".join(f"[{l}]" for l in alabels)
    parts.append(f"{mixin}amix=inputs={len(alabels)}:duration=first:normalize=0,"
                 f"alimiter=level_in=1:level_out=1:limit=0.95[aout]")
    amap = "[aout]"

fc = ";".join(parts)
OUT = os.path.join(PROJ, "final.mp4")
cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-map", "[vout]", "-map", amap,
       "-t", str(DUR), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
       "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
print(f"ratio={R['name']} {W}x{H}  brand={B.get('name') or 'default (no logo)'}  logo={'yes' if LOGO else 'no'}  "
      f"music={'yes' if music_cfg else 'no'}  sfx={len(sfx_list)}  inputs:", len(inputs)//2, "parts:", len(parts))
r = subprocess.run(cmd, cwd=PROJ, capture_output=True, text=True)
print("OK " + OUT if r.returncode == 0 else "FFMPEG ERR\n" + r.stderr[-3000:])
