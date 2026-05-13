import feedparser
import time
from collectors.twitter import classify_category

# Free AI news RSS feeds — no API key needed
RSS_FEEDS = [
    ("TechCrunch AI",     "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("VentureBeat AI",    "https://venturebeat.com/category/ai/feed/"),
    ("The Verge AI",      "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml"),
    ("MIT Tech Review",   "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("Wired AI",          "https://www.wired.com/feed/tag/artificial-intelligence/latest/rss"),
]

# Only keep articles from the last 24 hours
SINCE = time.time() - 86400


def fetch_rss_news() -> list:
    print("Fetching from RSS feeds...")

    results = []
    seen_urls = set()

    for feed_name, feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)

            for entry in feed.entries:
                url = entry.get("link", "")
                if not url or url in seen_urls:
                    continue

                # Skip articles older than 24h (if date is available)
                published = entry.get("published_parsed")
                if published and time.mktime(published) < SINCE:
                    continue

                seen_urls.add(url)
                title   = entry.get("title", "")
                summary = entry.get("summary", "") or entry.get("description", "")
                # Strip HTML tags simply
                import re
                summary = re.sub(r"<[^>]+>", "", summary)[:500]
                date_str = entry.get("published", "")

                results.append({
                    "title":          title[:150],
                    "summary":        summary,
                    "source":         "rss",
                    "url":            url,
                    "category":       classify_category(title + " " + summary),
                    "published_date": date_str,
                })

        except Exception as e:
            print(f"RSS error for {feed_name}: {e}")

    print(f"  Found {len(results)} RSS articles")
    return results
