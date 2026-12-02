"""Smoke test: hit both free news sources and print what comes back."""
from ainews import research


def main() -> None:
    hn = research._fetch_hn(hours=72)
    print(f"Hacker News: {len(hn)} items (last 72h, filtered to >=25 pts)")
    for it in hn[:6]:
        print(f"  [{it['score']:>3} pts | {it['comments']:>3} cmts] {it['headline'][:90]}")

    print()
    gn = research._fetch_google_news("artificial intelligence", hours=24)
    print(f"Google News 'artificial intelligence' (24h): {len(gn)} items")
    for it in gn[:6]:
        print(f"  [{it['source_name'][:24]:<24}] {it['headline'][:80]}")

    print()
    # Dedupe a small mixed batch
    combined = hn[:10] + gn[:10]
    deduped = research._dedupe(combined)
    print(f"Mixed batch: {len(combined)} -> {len(deduped)} after dedupe")


if __name__ == "__main__":
    main()
