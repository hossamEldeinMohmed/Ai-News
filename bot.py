import threading
import time
import requests
from config import TELEGRAM_BOT_TOKEN
from database import get_today_news
from daily_digest import compose_digest, pick_top_3, run_daily_digest


def _send(chat_id, text: str):
    """Send a message (splits if > 4000 chars)."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    for chunk in [text[i:i+4000] for i in range(0, len(text), 4000)]:
        try:
            requests.post(url, json={
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            }, timeout=10)
        except Exception as e:
            print(f"Bot send error: {e}")


def _handle(chat_id: int, text: str):
    cmd = text.strip().split()[0].lower()

    if cmd in ("/start", "/news"):
        news = get_today_news()
        if not news:
            _send(chat_id,
                  "لا توجد أخبار حتى الآن.\n"
                  "استخدم /collect لجمع الأخبار الآن.")
            return

        top3 = pick_top_3(news)
        top3_r = [{**i, "research": i.get("summary") or i["title"]} for i in top3]
        digest = compose_digest(news, top3_r)
        _send(chat_id, digest)

    elif cmd == "/digest":
        _send(chat_id, "جاري إعداد الملخص المفصّل... قد يستغرق دقيقة.")
        run_daily_digest()          # sends to configured TELEGRAM_CHAT_ID

    elif cmd == "/collect":
        _send(chat_id, "جاري جمع الأخبار الجديدة...")
        # import here to avoid circular import
        from main import collect_news
        collect_news()
        count = len(get_today_news())
        _send(chat_id, f"تم جمع الأخبار. إجمالي أخبار اليوم: *{count}*")

    elif cmd == "/stats":
        news = get_today_news()
        from collections import Counter
        by_src = Counter(n["source"] for n in news)
        by_cat = Counter(n["category"] for n in news)
        lines = [f"*إحصائيات اليوم — {len(news)} خبر*\n"]
        lines.append("*المصادر:*")
        for src, cnt in by_src.most_common():
            lines.append(f"  • {src}: {cnt}")
        lines.append("\n*التصنيفات:*")
        for cat, cnt in by_cat.most_common():
            lines.append(f"  • {cat}: {cnt}")
        _send(chat_id, "\n".join(lines))

    elif cmd == "/help":
        _send(chat_id,
              "*الأوامر المتاحة:*\n\n"
              "/start أو /news — ملخص أخبار اليوم\n"
              "/digest — ملخص مفصّل مع بحث عميق\n"
              "/collect — جمع أخبار جديدة الآن\n"
              "/stats — إحصائيات المصادر والتصنيفات\n"
              "/help — عرض هذه القائمة")
    else:
        _send(chat_id, "أمر غير معروف. اكتب /help لعرض الأوامر.")


def _poll():
    offset = None
    print("Bot polling started — listening for commands...")
    while True:
        try:
            params = {"timeout": 30, "allowed_updates": ["message"]}
            if offset:
                params["offset"] = offset
            resp = requests.get(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates",
                params=params, timeout=35
            )
            for update in resp.json().get("result", []):
                offset = update["update_id"] + 1
                msg  = update.get("message", {})
                text = msg.get("text", "")
                chat_id = msg.get("chat", {}).get("id")
                if text and chat_id:
                    print(f"Bot command from {chat_id}: {text[:50]}")
                    _handle(chat_id, text)
        except Exception as e:
            print(f"Bot polling error: {e}")
            time.sleep(5)


def start_bot():
    """Start the bot listener in a background daemon thread."""
    t = threading.Thread(target=_poll, daemon=True)
    t.start()
