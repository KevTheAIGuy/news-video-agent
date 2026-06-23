#!/usr/bin/env python
"""Fetch real Google reviews into the 'reviews' template content for a project.
Uses the Apify Google Maps Reviews scraper (needs APIFY_API_TOKEN / APIFY_TOKEN).
Usage: python scripts/fetch_reviews.py <slug> "<google-maps-url>" [--scene reviews] [--max 3] [--force]
Writes projects/<slug>/remotion/<scene>.json. If that file already exists it is kept
(a user-provided reviews JSON wins) unless --force.
"""
import os, sys, json, argparse, urllib.request, urllib.error, ssl

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)

ap = argparse.ArgumentParser()
ap.add_argument("slug"); ap.add_argument("maps_url")
ap.add_argument("--scene", default="reviews"); ap.add_argument("--max", type=int, default=3)
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

PROJ = proj(a.slug)
rdir = os.path.join(PROJ, "remotion"); os.makedirs(rdir, exist_ok=True)
out = os.path.join(rdir, f"{a.scene}.json")
if os.path.exists(out) and not a.force:
    print("KEEP (exists, user content wins):", out); sys.exit(0)

import _env; _env.load()  # auto-load repo-root .env if present
TOKEN = os.environ.get("APIFY_API_TOKEN") or os.environ.get("APIFY_TOKEN")
if not TOKEN:
    sys.exit("APIFY_API_TOKEN / APIFY_TOKEN not set in environment.")

actor = "compass~Google-Maps-Reviews-Scraper"
url = f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={TOKEN}"
payload = {"startUrls": [{"url": a.maps_url}], "maxReviews": max(a.max * 6, 12),
           "reviewsSort": "mostRelevant", "language": "en", "personalData": True}
req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                            headers={"Content-Type": "application/json"}, method="POST")
ctx = ssl.create_default_context()
try:
    with urllib.request.urlopen(req, context=ctx, timeout=300) as r:
        items = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    sys.exit(f"Apify error {e.code}: {e.read().decode()[:400]}")

if not items:
    sys.exit("No items returned from Apify.")


def first(d, *keys, default=None):
    for k in keys:
        if isinstance(d, dict) and d.get(k) not in (None, ""):
            return d[k]
    return default


def trim(text, n=240):
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    cut = text[:n]
    dot = cut.rfind(".")
    return (cut[: dot + 1] if dot > 80 else cut.rstrip() + "...")


place = items[0]
business = {
    "name": first(place, "title", "placeName", default="This Business"),
    "rating": float(first(place, "totalScore", "rating", default=4.9) or 4.9),
    "count": int(first(place, "reviewsCount", "reviewsCountText", default=0) or 0),
}
city = first(place, "city"); state = first(place, "state")
if city or state:
    business["cityState"] = ", ".join([x for x in [city, state] if x])

reviews = []
for it in items:
    stars = first(it, "stars", "rating", default=0)
    text = first(it, "text", "textTranslated", "reviewText", default="")
    name = first(it, "name", "reviewerName", "author", default="A customer")
    if not text or (stars and float(stars) < 5):
        continue
    reviews.append({"name": str(name).split()[0], "text": trim(text), "stars": 5})
    if len(reviews) >= a.max:
        break

if not reviews:
    sys.exit("No 5-star reviews with text found; try a different URL or provide the JSON manually.")

content = {"business": business, "reviews": reviews}
json.dump(content, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"OK {out}  business={business['name']}  rating={business['rating']}  reviews={len(reviews)}")
