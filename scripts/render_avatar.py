#!/usr/bin/env python
"""Step 4 - Render Avatar V talking-head for <project>. Rotates through the
Avatar-V-eligible look pool (config/avatars.json) so each video uses a different
avatar; falls back to the verified look if a chosen one is ineligible.
Usage: python render_avatar.py <project> [--look <look_id>]"""
import os, sys, json, time, argparse, urllib.request, urllib.error, ssl
ctx = ssl.create_default_context()
import _env; _env.load()  # auto-load repo-root .env if present
HG = os.environ["HEYGEN_API_KEY"]
API = "https://api.heygen.com"; UPLOAD = "https://upload.heygen.com/v1/asset"
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--look")
a = ap.parse_args(); PROJ = proj(a.project)
cfg = json.load(open(os.path.join(SYS, "config", "settings.json")))
pool = json.load(open(os.path.join(SYS, "config", "avatars.json")))["pool"]
statef = os.path.join(SYS, "config", "rotation_state.json")
state = json.load(open(statef))

if a.look:
    look, chosen = a.look, {"id": a.look, "name": "(manual)"}
else:
    idx = (state.get("last_index", -1) + 1) % len(pool)
    chosen = pool[idx]; look = chosen["id"]
    state["last_index"] = idx; json.dump(state, open(statef, "w"), indent=2)
print("avatar:", chosen["name"], "|", look)

def req(url, method="GET", headers=None, data=None, timeout=240):
    h = {"X-Api-Key": HG}
    if headers: h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=timeout) as resp:
            return resp.getcode(), resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

code, body = req(UPLOAD, "POST", {"Content-Type": "audio/mpeg"},
                 open(os.path.join(PROJ, "vo.mp3"), "rb").read())
asset = json.loads(body)["data"]["id"]; print("audio asset:", asset)

def create(look_id):
    payload = {"type": "avatar", "avatar_id": look_id, "audio_asset_id": asset,
               "engine": {"type": "avatar_v"}, "motion_prompt": cfg["motion_prompt"]}
    return req(f"{API}/v3/videos", "POST", {"Content-Type": "application/json"},
               json.dumps(payload).encode())

code, body = create(look)
if code not in (200, 201) and "cross-reference" in body.lower():
    print("  look ineligible, falling back to", cfg["fallback_look_id"])
    look = cfg["fallback_look_id"]; code, body = create(look)
if code not in (200, 201):
    print("CREATE FAILED", code, body[:400]); sys.exit(1)
vid = json.loads(body)["data"].get("video_id"); print("video_id:", vid)

out = os.path.join(PROJ, "talking_head.mp4")
for i in range(200):
    code, body = req(f"{API}/v1/video_status.get?video_id={vid}")
    d = json.loads(body)["data"]; s = d.get("status")
    print(f"[{i*8}s] {s} {d.get('error') or ''}")
    if s == "completed":
        rq = urllib.request.Request(d["video_url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(rq, context=ctx, timeout=600) as r:
            open(out, "wb").write(r.read())
        print("OK", out); break
    if s in ("failed", "error"):
        print("FAILED", json.dumps(d)[:400]); sys.exit(1)
    time.sleep(8)
