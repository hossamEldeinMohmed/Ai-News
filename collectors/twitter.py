import requests
from config import TWITTER_BEARER_TOKEN


def fetch_twitter_news() -> list:
    print("Fetching from Twitter/X...")

    url = "https://api.twitter.com/2/tweets/search/recent"
    headers = {"Authorization": f"Bearer {TWITTER_BEARER_TOKEN}"}

    queries = [
        "#LLM OR #GenerativeAI OR \"new model\" lang:en",
        "AI product launch OR AI company OR \"artificial intelligence\" lang:en",
    ]

    results = []
    for query in queries:
        params = {
            "query": query,
            "max_results": 20,
            "tweet.fields": "created_at,text,entities",
            "expansions": "author_id",
            "user.fields": "name,username"
        }
        try:
            resp = requests.get(url, headers=headers, params=params)
            if resp.status_code != 200:
                print(f"Twitter API error {resp.status_code}: {resp.text}")
                continue
            data = resp.json()

            users = {u['id']: u for u in data.get('includes', {}).get('users', [])}

            for tweet in data.get('data', []):
                url_entity = tweet.get('entities', {}).get('urls', [{}])
                tweet_url = url_entity[-1].get('expanded_url', '') if url_entity else ''

                results.append({
                    'title': tweet['text'][:100],
                    'summary': tweet['text'],
                    'source': 'twitter',
                    'url': tweet_url or f"https://twitter.com/i/web/status/{tweet['id']}",
                    'category': classify_category(tweet['text']),
                    'published_date': tweet.get('created_at', '')
                })
        except Exception as e:
            print(f"Twitter error: {e}")

    print(f"  Found {len(results)} tweets")
    return results


def classify_category(text: str) -> str:
    text = text.lower()
    if any(w in text for w in ['model', 'gpt', 'claude', 'gemini', 'llm', 'release']):
        return 'model'
    elif any(w in text for w in ['product', 'launch', 'app', 'tool', 'feature']):
        return 'product'
    elif any(w in text for w in ['company', 'startup', 'funding', 'openai', 'google', 'meta', 'microsoft']):
        return 'company'
    return 'general'
