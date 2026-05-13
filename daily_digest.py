import requests
from config import PERPLEXITY_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from database import get_today_news


def deep_research(news_item: dict) -> str:
    """بحث عميق عن خبر معين"""
    url = "https://api.perplexity.ai/chat/completions"
    headers = {
        "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = f"""
Do a deep comprehensive research about this AI news:
Title: {news_item['title']}
Summary: {news_item['summary']}

Provide:
1. Full background and context
2. Key details and specifications
3. Industry implications and impact
4. Expert opinions if available
5. What happens next / future outlook

Write in Arabic. Be detailed and comprehensive (400-500 words).
"""

    body = {
        "model": "sonar-deep-research",
        "messages": [{"role": "user", "content": prompt}]
    }

    try:
        resp = requests.post(url, headers=headers, json=body)
        return resp.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"تعذر إجراء البحث: {e}"


def pick_top_3(news_items: list) -> list:
    """اختار أهم 3 أخبار"""
    priority = {'model': 3, 'company': 2, 'product': 1, 'general': 0}
    sorted_news = sorted(
        news_items,
        key=lambda x: priority.get(x['category'], 0),
        reverse=True
    )

    top3 = []
    used_categories = set()
    for item in sorted_news:
        if item['category'] not in used_categories and len(top3) < 3:
            top3.append(item)
            used_categories.add(item['category'])

    if len(top3) < 3:
        for item in sorted_news:
            if item not in top3 and len(top3) < 3:
                top3.append(item)

    return top3


def compose_digest(news_items: list, top3_research: list) -> str:
    """اكتب الملخص اليومي بالعربي"""
    categories = {'model': [], 'company': [], 'product': [], 'general': []}
    for item in news_items:
        cat = item.get('category', 'general')
        categories.get(cat, categories['general']).append(item)

    msg = "*ملخص أخبار الذكاء الاصطناعي اليومي*\n"
    msg += "━━━━━━━━━━━━━━━━━━━━━━\n\n"

    if categories['model']:
        msg += "*نماذج جديدة*\n"
        for item in categories['model'][:5]:
            msg += f"• {item['title'][:80]}\n"
        msg += "\n"

    if categories['company']:
        msg += "*أخبار الشركات*\n"
        for item in categories['company'][:5]:
            msg += f"• {item['title'][:80]}\n"
        msg += "\n"

    if categories['product']:
        msg += "*منتجات وأدوات*\n"
        for item in categories['product'][:5]:
            msg += f"• {item['title'][:80]}\n"
        msg += "\n"

    msg += "━━━━━━━━━━━━━━━━━━━━━━\n"
    msg += "*تقارير مفصّلة — أهم 3 أخبار*\n\n"

    for i, item in enumerate(top3_research, 1):
        msg += f"*{i}. {item['title']}*\n\n"
        msg += f"{item['research']}\n\n"
        if item.get('url'):
            msg += f"[اقرأ المزيد]({item['url']})\n"
        msg += "━━━━━━━━━━━━━━━━━━━━━━\n\n"

    return msg


def send_telegram(message: str):
    """إرسال الرسالة على تيليجرام"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    chunks = [message[i:i+4000] for i in range(0, len(message), 4000)]

    for chunk in chunks:
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False
        }
        try:
            resp = requests.post(url, json=payload)
            if resp.status_code != 200:
                print(f"Telegram error: {resp.text}")
            else:
                print("Message sent to Telegram")
        except Exception as e:
            print(f"Telegram send error: {e}")


def run_daily_digest():
    print("\nRunning Daily Digest...")

    news_items = get_today_news()
    if not news_items:
        print("No news found for today!")
        send_telegram("لم يتم العثور على أخبار اليوم. تأكد من تشغيل الـ collector أولاً.")
        return

    print(f"  Found {len(news_items)} news items for today")

    top3 = pick_top_3(news_items)
    print(f"  Selected top 3: {[i['title'][:50] for i in top3]}")

    top3_research = []
    for item in top3:
        print(f"  Deep researching: {item['title'][:50]}...")
        research = deep_research(item)
        top3_research.append({**item, 'research': research})

    digest = compose_digest(news_items, top3_research)
    send_telegram(digest)
    print("Daily digest sent!")
