"""The presenter take: one HeyGen Avatar 6 render of the whole narration, 9:16, 1080p, mp4.

  python short-kit/presenter.py <slug> --plan            uploads narration.mp3 (free) and prints the create args
  -> call the HeyGen MCP tool create_video_from_avatar with exactly those args (the paid step)
  python short-kit/presenter.py <slug> --fetch <video_id>  polls and downloads to renders/presenter.mp4 (free)

The create goes through the HeyGen MCP on purpose: it bills your plan's subscription credits, while the raw
API key bills a separate, smaller API credit pool at a much higher per-minute rate. Upload, status and
download are free, so they use HEYGEN_API_KEY.

Settings come from config/settings.json: short_look_id (a 9:16 photo or video look of you), short_engine
("heygen-avatar-6" = Pro, "heygen-avatar-6-turbo" = Turbo, about half the credits) and short_motion_prompt.
plan.json "motion_prompt" overrides the motion prompt for one video (use it to cue a gesture on a word).
Every step is recorded in projects/<slug>/jobs.json. Check it before creating again: a second create is a
second charge."""
import argparse, json, os, ssl, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import _env; _env.load()  # auto-load repo-root .env if present

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API, UPLOAD = "https://api.heygen.com", "https://upload.heygen.com/v1/asset"
ctx = ssl.create_default_context()
ap = argparse.ArgumentParser(); ap.add_argument("project")
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--plan", action="store_true"); g.add_argument("--fetch", metavar="VIDEO_ID")
ap.add_argument("--look", help="override short_look_id"); ap.add_argument("--engine", help="override short_engine")
a = ap.parse_args()
P = a.project if os.path.isdir(a.project) else os.path.join(ROOT, "projects", a.project)
HG = os.environ.get("HEYGEN_API_KEY") or sys.exit("HEYGEN_API_KEY is not set (.env or environment)")
cfg = json.load(open(os.path.join(ROOT, "config", "settings.json"), encoding="utf-8"))
plan = json.load(open(os.path.join(P, "plan.json"), encoding="utf-8")) if os.path.exists(os.path.join(P, "plan.json")) else {}
jobs_path = os.path.join(P, "jobs.json")
jobs = json.load(open(jobs_path, encoding="utf-8")) if os.path.exists(jobs_path) else {}


def req(url, method="GET", headers=None, data=None, timeout=240):
    r = urllib.request.Request(url, data=data, method=method, headers={"X-Api-Key": HG, **(headers or {})})
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=timeout) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def save():
    json.dump(jobs, open(jobs_path, "w", encoding="utf-8"), indent=1)


if a.plan:
    prev = jobs.get("presenter", {})
    if prev.get("video_id"):
        sys.exit(f"jobs.json already records presenter video {prev['video_id']} ({prev.get('state', '?')}). "
                 "Fetch it instead of creating another (a new create is a new charge). Delete that entry only on purpose.")
    look = a.look or cfg.get("short_look_id") or sys.exit("set short_look_id in config/settings.json (a 9:16 look of you)")
    mp3 = os.path.join(P, "narration.mp3")
    if not os.path.exists(mp3):
        sys.exit("narration.mp3 missing: run python short-kit/narration.py <slug> first")
    code, body = req(UPLOAD, "POST", {"Content-Type": "audio/mpeg"}, open(mp3, "rb").read())
    if code not in (200, 201):
        sys.exit(f"upload failed {code}: {body[:300]}")
    asset = json.loads(body)["data"]["id"]
    args = {"avatarId": look, "audioAssetId": asset,
            "engine": {"type": a.engine or cfg.get("short_engine", "heygen-avatar-6")},
            "aspectRatio": "9:16", "resolution": "1080p", "fit": "cover",
            "motionPrompt": plan.get("motion_prompt") or cfg.get("short_motion_prompt") or cfg.get("motion_prompt")}
    jobs["presenter"] = {"state": "PLANNED: asset uploaded, create not yet called", "create_args": args,
                         "planned_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    save()
    print(json.dumps(args, indent=2))
    print(f"\n-> HeyGen MCP create_video_from_avatar with the args above (aspectRatio, resolution and fit are required:"
          f"\n   the MCP defaults to 'auto' ratio and 720p when they are left off), then:"
          f"\n   python short-kit/presenter.py {a.project} --fetch <video_id>")
    sys.exit(0)

vid = a.fetch
jobs.setdefault("presenter", {})["video_id"] = vid
jobs["presenter"]["state"] = "CREATED, fetching"; save()
os.makedirs(os.path.join(P, "renders"), exist_ok=True)
out = os.path.join(P, "renders", "presenter.mp4")
for i in range(400):
    code, body = req(f"{API}/v1/video_status.get?video_id={vid}")
    d = (json.loads(body) if code == 200 else {}).get("data") or {}
    s = d.get("status")
    print(f"[{i * 8}s] {s or code} {d.get('error') or ''}", flush=True)
    if s == "completed":
        r = urllib.request.Request(d["video_url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(r, context=ctx, timeout=600) as resp:
            open(out, "wb").write(resp.read())
        jobs["presenter"]["state"] = f"COMPLETED, downloaded {time.strftime('%Y-%m-%d %H:%M:%S')} to renders/presenter.mp4. Do not create again."
        save(); print("OK", out); break
    if s in ("failed", "error"):
        jobs["presenter"]["state"] = f"FAILED: {json.dumps(d.get('error'))[:300]}"; save()
        sys.exit("FAILED " + json.dumps(d)[:400])
    time.sleep(8)
else:
    sys.exit("timed out waiting; run --fetch again later (it does not create anything)")
