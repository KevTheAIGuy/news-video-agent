#!/usr/bin/env python
"""Step 4 - Render Avatar V talking-head for <project>. Rotates through the
Avatar-V-eligible look pool (config/avatars.json) so each video uses a different
avatar; falls back to the verified look if a chosen one is ineligible.
Usage: python render_avatar.py <project> [--look <look_id>]

MCP mode (bills SUBSCRIPTION credits instead of the API bucket):
  python render_avatar.py <project> --mcp-plan      # uploads VO, prints the create args
  -> agent calls mcp__heygen__create_video_from_avatar with exactly those args
  python render_avatar.py <project> --fetch <video_id>   # polls + downloads
Upload/poll/download are free, so they stay on the API key either way."""
import os, sys, json, time, argparse, urllib.request, urllib.error, ssl
import _env; _env.load()  # auto-load repo-root .env if present
ctx = ssl.create_default_context()
HG = os.environ["HEYGEN_API_KEY"]
API = "https://api.heygen.com"; UPLOAD = "https://upload.heygen.com/v1/asset"
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--look")
ap.add_argument("--mcp-plan", action="store_true", help="upload VO, print MCP create args, exit")
ap.add_argument("--fetch", help="poll + download a video_id already created via MCP")
a = ap.parse_args(); PROJ = proj(a.project)
cfg = json.load(open(os.path.join(SYS, "config", "settings.json")))
pool = json.load(open(os.path.join(SYS, "config", "avatars.json")))["pool"]
statef = os.path.join(SYS, "config", "rotation_state.json")
state = json.load(open(statef))

# --fetch must NOT advance the rotation: the look was already consumed by --mcp-plan.
if a.look or a.fetch:
    look, chosen = a.look, {"id": a.look, "name": "(manual)" if a.look else "(fetch)"}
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

if not a.fetch:
    code, body = req(UPLOAD, "POST", {"Content-Type": "audio/mpeg"},
                     open(os.path.join(PROJ, "vo.mp3"), "rb").read())
    asset = json.loads(body)["data"]["id"]; print("audio asset:", asset)

if a.mcp_plan:
    # aspectRatio is pinned: the MCP defaults to "auto", which reads the photo look's
    # own ratio and returned 1280x714 in testing. The API path always gave 1280x720.
    print(json.dumps({"avatarId": look, "audioAssetId": asset,
                      "engine": {"type": "avatar_v"}, "aspectRatio": "16:9",
                      "motionPrompt": cfg["motion_prompt"]}, indent=2))
    print(f"\n-> mcp__heygen__create_video_from_avatar with the above, then:"
          f"\n   python scripts/render_avatar.py {a.project} --fetch <video_id>")
    sys.exit(0)

def create(look_id):
    payload = {"type": "avatar", "avatar_id": look_id, "audio_asset_id": asset,
               "engine": {"type": "avatar_v"}, "motion_prompt": cfg["motion_prompt"]}
    return req(f"{API}/v3/videos", "POST", {"Content-Type": "application/json"},
               json.dumps(payload).encode())

code, body = (200, json.dumps({"data": {"video_id": a.fetch}})) if a.fetch else create(look)
# rejected LOOK (ineligible for the engine, or deleted from the account) -> retry on the
# fallback. Rebuild the pool with build_avatar_pool.py when a look 404s; ids get re-issued.
if (code not in (200, 201) and look != cfg["fallback_look_id"]
        and ("cross-reference" in body.lower() or "avatar_not_found" in body.lower())):
    print("  look rejected, falling back to", cfg["fallback_look_id"])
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
