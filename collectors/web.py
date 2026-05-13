from tavily import TavilyClient
from config import TAVILY_API_KEY
from collectors.twitter import classify_category


def fetch_web_news() -> list:
    print("Fetching from Web (Tavily)...")

    client = TavilyClient(api_key=TAVILY_API_KEY)

    queries = [
        "new AI model released 2025",
        "AI company announcement funding 2025",
        "new AI product tool launch 2025",
    ]

    results = []
    seen_urls = set()

    for query in queries:
        try:
            response = client.search(
                query=query,
                max_results=8,
                search_depth="advanced",
                topic="news",
                days=1,          # last 24 hours only
                include_answer=False
            )

            for item in response.get("results", []):
                url = item.get("url", "")
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                title   = item.get("title", "")
                content = item.get("content", "")

                results.append({
                    "title":          title[:150],
                    "summary":        content[:500],
                    "source":         "web",
                    "url":            url,
                    "category":       classify_category(title + " " + content),
                    "published_date": item.get("published_date", ""),
                })

        except Exception as e:
            print(f"Tavily error for query '{query}': {e}")

    print(f"  Found {len(results)} web news items")
    return results
