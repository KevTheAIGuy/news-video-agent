#!/usr/bin/env python
"""Step 8 - Compose the branded vertical cut for <project> from spec.json:
full-bleed avatar + b-roll cutaways (cross dissolve) + circular speaker PiP during
cutaways + brand CTA card + (optional) corner watermark + burned karaoke captions.

Branding comes from the project's brand.json (via brandlib). If a brand has no logo,
the corner watermark is skipped and the CTA card shows no logo, but the brand colors are
still used everywhere. If there is no brand.json at all, the default brand is used.
Usage: python make_final.py <project>"""
import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
from brandlib import load_brand, hex2rgb
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
spec = json.load(open(os.path.join(PROJ, "spec.json")))
B = load_brand(PROJ, SYS); C = B["colors"]; LOGO = B["logo"]
brolls = spec["brolls"]; CTA_START = spec["cta_start"]; DUR = spec["duration"]
CROPX = spec.get("avatar_crop_x", 1166)   # x-offset of the 1080-wide vertical crop (center the face)
ACCENT = hex2rgb(C["accent"]) + (255,)
TEXTC = hex2rgb(C["text"]) + (255,)
CARD = hex2rgb(C["card"]) + (242,)
MIST = hex2rgb(C["mist"]) + (255,)
GEN = os.path.join(PROJ, "_assets"); os.makedirs(GEN, exist_ok=True)

# circle mask + accent ring
D = 360
m = Image.new("L", (D, D), 0); ImageDraw.Draw(m).ellipse([5, 5, D - 5, D - 5], fill=255)
MASK = os.path.join(GEN, "mask.png"); m.save(MASK)
rg = Image.new("RGBA", (D, D), (0, 0, 0, 0)); ImageDraw.Draw(rg).ellipse([4, 4, D - 4, D - 4], outline=ACCENT, width=10)
RING = os.path.join(GEN, "ring.png"); rg.save(RING)

# brand CTA card
def font(sz, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if bold else "arial.ttf"), sz)
CW, CH = 1080, 650
cta = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); dc = ImageDraw.Draw(cta)
cx0, cy0, cx1, cy1 = 48, 28, CW - 48, CH - 28
dc.rounded_rectangle([cx0, cy0 + 12, cx1, cy1 + 12], radius=46, fill=(0, 0, 0, 95))
dc.rounded_rectangle([cx0, cy0, cx1, cy1], radius=46, fill=CARD)
dc.rounded_rectangle([cx0, cy0, cx1, cy1], radius=46, outline=(212, 222, 236, 70), width=2)

# top line: optional logo mark + optional wordmark (two-tone list, single string, or none)
fw = font(54)
mk = None
if LOGO:
    mk = Image.open(LOGO).convert("RGBA"); mh = 84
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
    gap = 16 if (mk is not None and wm_parts) else 0
    total = (mk.width if mk else 0) + gap + wm_w
    lx = (CW - total) / 2
    if mk is not None:
        cta.alpha_composite(mk, (int(lx), int(ly - 16)))
    tx = lx + ((mk.width + gap) if mk else 0)
    for t, col in wm_parts:
        dc.text((tx, ly), t, font=fw, fill=col); tx += dc.textlength(t, font=fw)
    py0 = ly + 134
else:
    py0 = cy0 + 96
fb = font(50); pill_w, pill_h = 740, 128; px0 = (CW - pill_w) // 2
dc.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=64, fill=ACCENT)
btn = B["cta"]["headline"]; bb = dc.textbbox((0, 0), btn, font=fb)
dc.text(((CW - (bb[2] - bb[0])) / 2, py0 + (pill_h - (bb[3] - bb[1])) / 2 - bb[1]), btn, font=fb, fill=TEXTC)
fs = font(38); sub = B["cta"]["sub"]; sb = dc.textbbox((0, 0), sub, font=fs); sy = py0 + pill_h + 34
dc.text(((CW - (sb[2] - sb[0])) / 2, sy), sub, font=fs, fill=MIST)
chx, chy = CW / 2, sy + 86
dc.line([(chx - 32, chy), (chx, chy + 32), (chx + 32, chy)], fill=ACCENT, width=12, joint="curve")
CTA = os.path.join(GEN, "cta_card.png"); cta.save(CTA)
CTA_Y = 1040

AV = os.path.join(PROJ, "talking_head.mp4"); BR = os.path.join(PROJ, "broll")
base_crop = f"scale=-2:1920,crop=1080:1920:{CROPX}:0"
parts = [f"[0:v]{base_crop},setsar=1,fps=30[base]"]
prev = "base"; inputs = ["-i", AV]; idx = 1; pip_terms = []
for b in brolls:
    s = b["start"]; e = s + b["dur"]
    inputs += ["-i", os.path.join(BR, b["file"])]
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
# in spec): the old fixed crop off the base-cropped frame.
pip = spec.get("pip")
if pip:
    parts.append(f"[0:v]crop={pip['size']}:{pip['size']}:{pip['x']}:{pip['y']},fps=30,scale=360:360,setsar=1[pipsq]")
else:
    parts.append(f"[0:v]{base_crop},fps=30,crop=960:960:65:30,scale=360:360,setsar=1[pipsq]")
parts.append(f"[pipsq][{mask_i}:v]alphamerge[pipc]")
parts.append(f"[pipc][{ring_i}:v]overlay=0:0[pipr]")
pip_en = "+".join(pip_terms) if pip_terms else "0"
parts.append(f"[{prev}][pipr]overlay=56:1470:enable='{pip_en}'[withpip]"); prev = "withpip"
# Optional transparent motion-graphic overlay over the talking head (a Remotion alpha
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
             f"y='{CTA_Y}+if(lt(t,{CTA_START}+0.5),(1-(t-{CTA_START})/0.5)*130,0)':"
             f"enable='between(t,{CTA_START},{DUR})'[vc]")
last_v = "vc"
if LOGO:
    parts.append(f"[{mark_i}:v]scale=-1:96[wm]")
    parts.append("[vc][wm]overlay=46:54[vw]")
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
print(f"brand={B.get('name') or 'default (no logo)'}  logo={'yes' if LOGO else 'no'}  "
      f"music={'yes' if music_cfg else 'no'}  sfx={len(sfx_list)}  inputs:", len(inputs)//2, "parts:", len(parts))
r = subprocess.run(cmd, cwd=PROJ, capture_output=True, text=True)
print("OK " + OUT if r.returncode == 0 else "FFMPEG ERR\n" + r.stderr[-3000:])
