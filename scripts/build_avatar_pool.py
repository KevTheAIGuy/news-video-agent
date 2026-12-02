#!/usr/bin/env python
"""Query HeyGen and build the Avatar V rotation pool: motion-enabled looks from your
own avatar groups whose name starts with HEYGEN_AVATAR_GROUP_PREFIX (or --prefix), skipping
looks whose name contains a word in --skip. Writes config/avatars.json.
Usage: python build_avatar_pool.py [--prefix "Your Name"] [--skip clown,test]  (or HEYGEN_LOOK_EXCLUDE)"""
import os, json, urllib.request, urllib.error, ssl
import _env; _env.load()  # auto-load repo-root .env if present
import argparse
ap = argparse.ArgumentParser(); ap.add_argument("--prefix", default=os.environ.get("HEYGEN_AVATAR_GROUP_PREFIX", ""))
ap.add_argument("--skip", default=os.environ.get("HEYGEN_LOOK_EXCLUDE", "")); A = ap.parse_args()
SKIP = [w.strip().lower() for w in A.skip.split(",") if w.strip()]
ctx = ssl.create_default_context()
HG = os.environ["HEYGEN_API_KEY"]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(HERE, "config"); os.makedirs(CFG, exist_ok=True)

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
    if A.prefix and not name.lower().startswith(A.prefix.lower()):
        continue
    looks = get(f"https://api.heygen.com/v2/avatar_group/{g['id']}/avatars")
    L = (looks.get("data") or {}).get("avatar_list") or []
    motion = [x for x in L if x.get("is_motion")]
    if not motion:
        continue  # group has no cross-reference candidate -> Avatar V ineligible
    for x in motion:
        ln = (x.get("name") or "").strip()
        if any(w in ln.lower() for w in SKIP):
            continue
        pool.append({"id": x["id"], "name": ln, "group": name})

# your verified-good default (settings.json fallback_look_id) first
try:
    FALLBACK = json.load(open(os.path.join(CFG, "settings.json")))["fallback_look_id"]
except Exception:
    FALLBACK = None
pool.sort(key=lambda p: (p["id"] != FALLBACK, p["group"], p["name"]))
json.dump({"pool": pool}, open(os.path.join(CFG, "avatars.json"), "w"), indent=2)
print(f"AV5-eligible looks: {len(pool)}")
for p in pool:
    print(" ", p["id"], "|", p["group"], "|", p["name"])
