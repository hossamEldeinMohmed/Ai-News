import sqlite3
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH

app = FastAPI(title="AI News Dashboard")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def query_db(sql: str, params: tuple = ()) -> list:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(sql, params)
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ─── Pages ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ─── API Endpoints ────────────────────────────────────────────────────────────

@app.get("/api/news")
async def get_news(
    source: str = Query(None),
    category: str = Query(None),
    date_from: str = Query(None),
    date_to: str = Query(None),
    search: str = Query(None),
    page: int = Query(1),
    limit: int = Query(20)
):
    conditions = []
    params = []

    if source:
        conditions.append("source = ?")
        params.append(source)
    if category:
        conditions.append("category = ?")
        params.append(category)
    if date_from:
        conditions.append("DATE(collected_at) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(collected_at) <= ?")
        params.append(date_to)
    if search:
        conditions.append("(title LIKE ? OR summary LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    offset = (page - 1) * limit

    count_sql = f"SELECT COUNT(*) as total FROM ai_news {where}"
    total = query_db(count_sql, tuple(params))[0]['total']

    sql = f"""
        SELECT * FROM ai_news {where}
        ORDER BY collected_at DESC
        LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])
    news = query_db(sql, tuple(params))

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "pages": -(-total // limit),
        "data": news
    }


@app.get("/api/stats")
async def get_stats():
    total = query_db("SELECT COUNT(*) as c FROM ai_news")[0]['c']
    today = query_db(
        "SELECT COUNT(*) as c FROM ai_news WHERE DATE(collected_at) = DATE('now')"
    )[0]['c']

    by_source = query_db("SELECT source, COUNT(*) as count FROM ai_news GROUP BY source")
    by_category = query_db("SELECT category, COUNT(*) as count FROM ai_news GROUP BY category")
    last_collected = query_db("SELECT MAX(collected_at) as last FROM ai_news")[0]['last']

    return {
        "total": total,
        "today": today,
        "by_source": by_source,
        "by_category": by_category,
        "last_collected": last_collected
    }


@app.get("/api/news/{news_id}")
async def get_single_news(news_id: int):
    result = query_db("SELECT * FROM ai_news WHERE id = ?", (news_id,))
    if not result:
        return {"error": "Not found"}
    return result[0]
