import sqlite3
from config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS ai_news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT,
            source TEXT,
            url TEXT UNIQUE,
            category TEXT,
            published_date TEXT,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def save_news(items: list):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    saved = 0
    for item in items:
        try:
            c.execute('''
                INSERT OR IGNORE INTO ai_news (title, summary, source, url, category, published_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                item.get('title'),
                item.get('summary'),
                item.get('source'),
                item.get('url'),
                item.get('category', 'general'),
                item.get('published_date')
            ))
            if c.rowcount > 0:
                saved += 1
        except Exception as e:
            print(f"Error saving item: {e}")
    conn.commit()
    conn.close()
    print(f"Saved {saved} new items to DB")


def get_today_news():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT * FROM ai_news
        WHERE collected_at >= datetime('now', '-24 hours')
        ORDER BY collected_at DESC
    ''')
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]
