"""Debug the Hacker News fetch."""
import time
import httpx

URL = "https://hn.algolia.com/api/v1/search_by_date"
since_ts = int(time.time()) - 72 * 3600

queries = ["AI", "LLM", "OpenAI", "Anthropic", "GPT", "Claude"]
for q in queries:
    params = {
        "tags": "story",
        "query": q,
        "numericFilters": f"created_at_i>{since_ts}",
        "hitsPerPage": 30,
    }
    with httpx.Client(timeout=20.0) as c:
        r = c.get(URL, params=params,
                  headers={"User-Agent": "ainews/0.1"})
    hits = r.json().get("hits", [])
    pts_hits = [h for h in hits if (h.get("points") or 0) >= 25]
    print(f"query='{q}': {len(hits)} hits / {len(pts_hits)} >= 25 pts")
    for h in pts_hits[:3]:
        print(f"   [{h.get('points'):>3} pts] {(h.get('title') or '')[:80]}")
