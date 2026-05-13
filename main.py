import schedule
import time
from database import init_db, save_news
from collectors.twitter import fetch_twitter_news
from collectors.hackernews import fetch_hackernews_news
from collectors.rss import fetch_rss_news
from collectors.linkedin import fetch_linkedin_news
from collectors.web import fetch_web_news
from daily_digest import run_daily_digest
from bot import start_bot


def collect_news():
    print("\nStarting news collection...")

    all_news = []
    all_news.extend(fetch_twitter_news())
    all_news.extend(fetch_hackernews_news())
    all_news.extend(fetch_rss_news())
    all_news.extend(fetch_linkedin_news())
    all_news.extend(fetch_web_news())

    seen_urls = set()
    unique_news = []
    for item in all_news:
        url = item.get('url', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_news.append(item)

    print(f"\nTotal unique news: {len(unique_news)}")
    save_news(unique_news)


def main():
    init_db()
    print("Database initialized")

    schedule.every(12).hours.do(collect_news)
    schedule.every().day.at("08:00").do(run_daily_digest)

    start_bot()
    collect_news()

    print("\nScheduler running...")
    print("  - News collection: every 12 hours")
    print("  - Daily digest: every day at 08:00 AM")
    print("\nPress Ctrl+C to stop\n")

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
