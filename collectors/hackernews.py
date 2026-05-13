import time
import requests
from collectors.twitter import classify_category


HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search"


def fetch_hackernews_news() -> list:
    print("Fetching from HackerNews...")

    since = int(time.time()) - 86400  # last 24 hours

    queries = [
        "artificial intelligence model",
        "AI startup funding",
        "LLM GPT Claude Gemini",
    ]

    results = []
    seen_ids = set()

    for query in queries:
        try:
            resp = requests.get(HN_SEARCH_URL, params={
                "query": query,
                "tags": "story",
                "numericFilters": f"created_at_i>{since}",
                "hitsPerPage": 15,
            }, timeout=10)
            resp.raise_for_status()

            for hit in resp.json().get("hits", []):
                hn_id = hit.get("objectID")
                if hn_id in seen_ids:
                    continue
                seen_ids.add(hn_id)

                title = hit.get("title", "")
                url   = hit.get("url") or f"https://news.ycombinator.com/item?id={hn_id}"

                results.append({
                    "title":          title[:150],
                    "summary":        title,
                    "source":         "hackernews",
                    "url":            url,
                    "category":       classify_category(title),
                    "published_date": hit.get("created_at", ""),
                })

        except Exception as e:
            print(f"HackerNews error for query '{query}': {e}")

    print(f"  Found {len(results)} HackerNews stories")
    return results
