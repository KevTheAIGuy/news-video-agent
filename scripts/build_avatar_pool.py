#!/usr/bin/env python
"""Query HeyGen and build the Avatar V rotation pool (config/avatars.json).

It collects the motion-enabled looks from your HeyGen avatar groups (only motion
looks work with Avatar V). By default it includes every group on your account; to
restrict to groups whose name starts with a prefix (e.g. your name), set
HEYGEN_AVATAR_GROUP_PREFIX. To skip looks whose name contains a word, set
HEYGEN_LOOK_EXCLUDE (comma-separated).

Run:  python scripts/build_avatar_pool.py   (after setting HEYGEN_API_KEY)
"""
import os, json, urllib.request, urllib.error, ssl
ctx = ssl.create_default_context()
import _env; _env.load()  # auto-load repo-root .env if present
HG = os.environ["HEYGEN_API_KEY"]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(HERE, "config"); os.makedirs(CFG, exist_ok=True)

PREFIX = os.environ.get("HEYGEN_AVATAR_GROUP_PREFIX", "").strip().lower()
EXCLUDE = [w.strip().lower() for w in os.environ.get("HEYGEN_LOOK_EXCLUDE", "").split(",") if w.strip()]


def get(url):
    r = urllib.request.Request(url, headers={"X-Api-Key": HG})
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return {"_error": e.read().decode()[:300]}

ag = get("https://api.heygen.com/v2/avatar_group.list?include_public=false")
groups = (ag.get("data") or {}).get("avatar_group_list") or []
pool = []
for g in groups:
    name = g.get("name", "")
    if PREFIX and not name.lower().startswith(PREFIX):
        continue
    looks = get(f"https://api.heygen.com/v2/avatar_group/{g['id']}/avatars")
    L = (looks.get("data") or {}).get("avatar_list") or []
    motion = [x for x in L if x.get("is_motion")]
    if not motion:
        continue  # group has no cross-reference candidate -> Avatar V ineligible
    for x in motion:
        ln = (x.get("name") or "").strip()
        if any(w in ln.lower() for w in EXCLUDE):
            continue
        pool.append({"id": x["id"], "name": ln, "group": name})

pool.sort(key=lambda p: (p["group"], p["name"]))
json.dump({"pool": pool}, open(os.path.join(CFG, "avatars.json"), "w"), indent=2)
print(f"Avatar-V-eligible looks: {len(pool)}")
for p in pool:
    print(" ", p["id"], "|", p["group"], "|", p["name"])
