# AI News Aggregator

AI News Aggregator collects recent artificial-intelligence news from multiple sources, stores deduplicated items in SQLite, exposes an Arabic dashboard, and sends Arabic Telegram digests.

The current codebase is a Python application with two runtime entry points:

- `main.py` — scheduled collector + Telegram bot + daily digest worker.
- `api/app.py` — FastAPI dashboard and JSON API.

## Current system scope

This repository currently implements an AI news system only. It does **not** contain separate clinic, restaurant, school SaaS, or generic analytics products. The existing analytics/reporting functionality is limited to AI-news dashboard statistics, filtering, pagination, and source/category counts.

## Features

- Collects AI news from:
  - Twitter/X recent search API.
  - Hacker News Algolia API.
  - RSS feeds from AI-focused technology publications.
  - Tavily web/news search.
  - LinkedIn placeholder collector, currently disabled because free scraping is blocked.
- Deduplicates collected items by URL before saving.
- Stores news in local SQLite database `ai_news.db`.
- Classifies items into simple categories:
  - `model`
  - `company`
  - `product`
  - `general`
- Sends Arabic Telegram summaries and detailed daily digests.
- Runs scheduled jobs:
  - news collection every 12 hours
  - daily digest every day at 08:00
- Provides a FastAPI dashboard with:
  - Arabic RTL UI
  - source/category/date/search filters
  - grid/list view toggle
  - pagination
  - detail modal
  - aggregate statistics
- Provides JSON API endpoints for integrations and reporting.

## Project structure

```text
.
├── api/
│   └── app.py              # FastAPI dashboard + API endpoints
├── collectors/
│   ├── hackernews.py       # Hacker News collector
│   ├── linkedin.py         # disabled placeholder collector
│   ├── rss.py              # RSS collector
│   ├── twitter.py          # Twitter/X collector + classifier
│   └── web.py              # Tavily web/news collector
├── static/
│   └── style.css           # dashboard styling
├── templates/
│   └── index.html          # Arabic dashboard UI
├── bot.py                  # Telegram bot command polling
├── config.py               # environment loading and app constants
├── daily_digest.py         # digest composition, Perplexity research, Telegram send
├── database.py             # SQLite schema and queries
├── main.py                 # scheduler, collector orchestration, bot startup
└── requirements.txt        # Python dependencies
```

## Modules and responsibilities

### Collector orchestration

`main.py` initializes the database, starts the Telegram bot listener, runs collection immediately, and schedules recurring jobs.

`collect_news()` calls all collectors, deduplicates by URL, and persists new items through `save_news()`.

### Collectors

- `collectors/twitter.py`
  - Uses Twitter/X API v2 recent search.
  - Searches AI-related queries.
  - Extracts title, summary, source, URL, category, and publish date.
  - Contains `classify_category()` used by other collectors.
- `collectors/hackernews.py`
  - Uses the public Hacker News Algolia API.
  - Searches recent AI/LLM/startup stories from the last 24 hours.
- `collectors/rss.py`
  - Uses `feedparser` to read configured AI RSS feeds.
  - Skips older entries when feed timestamps are available.
- `collectors/web.py`
  - Uses Tavily search with `topic="news"` and `days=1`.
- `collectors/linkedin.py`
  - Currently returns no results.
  - Kept as a placeholder because LinkedIn scraping is blocked without a paid/approved integration.

### Storage

`database.py` manages a local SQLite database with this table:

```sql
CREATE TABLE IF NOT EXISTS ai_news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    summary TEXT,
    source TEXT,
    url TEXT UNIQUE,
    category TEXT,
    published_date TEXT,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Duplicate URLs are ignored with `INSERT OR IGNORE`.

### Telegram bot

`bot.py` polls Telegram updates in a daemon thread and supports:

- `/start` or `/news` — send today's digest summary.
- `/digest` — run and send the detailed daily digest.
- `/collect` — trigger collection immediately and report today's count.
- `/stats` — show source/category statistics for the last 24 hours.
- `/help` — show available commands.

Messages are sent with Markdown formatting and split into chunks under Telegram's message-size limit.

### Daily digest and deep research

`daily_digest.py`:

- Loads news from the last 24 hours.
- Picks the top 3 items using category priority.
- Uses Perplexity `sonar-deep-research` for detailed Arabic research.
- Composes an Arabic digest grouped by category.
- Sends the digest to the configured Telegram chat.

### Dashboard and API

`api/app.py` exposes the dashboard and API endpoints.

#### Pages

- `GET /` — Arabic dashboard UI.

#### API endpoints

- `GET /api/news`
  - Query parameters:
    - `source`
    - `category`
    - `date_from`
    - `date_to`
    - `search`
    - `page` (default `1`)
    - `limit` (default `20`)
  - Returns paginated news results.
- `GET /api/stats`
  - Returns total count, today's count, counts by source/category, and last collection timestamp.
- `GET /api/news/{news_id}`
  - Returns a single news item or `{ "error": "Not found" }`.

## Roles and permissions

There is currently no user authentication, role model, or authorization layer in this repository.

Current access model:

- Anyone who can access the FastAPI server can view dashboard data and API responses.
- Anyone who can message the configured Telegram bot can trigger bot commands if Telegram access is not otherwise restricted.
- API keys in `.env` determine which external services can be called.

If this is deployed beyond a trusted private environment, add authentication before exposing the dashboard/API publicly.

## Required environment variables

Create a `.env` file in the project root. Do not commit real secrets.

```env
TWITTER_BEARER_TOKEN=your_twitter_x_bearer_token
APIFY_API_KEY=your_apify_key_if_used_by_future_collectors
PERPLEXITY_API_KEY=your_perplexity_key
TAVILY_API_KEY=your_tavily_key
OPENAI_API_KEY=your_openai_key_if_used_by_future_features
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
```

Notes:

- `APIFY_API_KEY` and `OPENAI_API_KEY` are loaded by `config.py` but are not currently used by the visible code paths.
- `PERPLEXITY_API_KEY` is required for deep-research daily digests.
- `TAVILY_API_KEY` is required for the web collector.
- `TWITTER_BEARER_TOKEN` is required for the Twitter/X collector.
- `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are required for Telegram bot/digest delivery.

## Dependencies and services

Python packages are listed in `requirements.txt`:

- `requests`
- `tavily-python`
- `feedparser`
- `python-telegram-bot`
- `schedule`
- `fastapi`
- `uvicorn[standard]`
- `jinja2`
- `python-multipart`

External services used by the current system:

- Twitter/X API v2
- Hacker News Algolia API
- RSS feeds
- Tavily Search API
- Perplexity Chat Completions API
- Telegram Bot API
- SQLite local database

## Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd Ai_news
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `.env` in the project root using the template in [Required environment variables](#required-environment-variables).

### 5. Initialize the database

The database is initialized automatically when `main.py` starts. To initialize it manually:

```bash
python -c "from database import init_db; init_db()"
```

## Running the application

### Run scheduler, collectors, Telegram bot, and digest worker

```bash
python main.py
```

This starts:

- SQLite initialization
- Telegram bot polling
- immediate news collection
- scheduled collection every 12 hours
- scheduled digest at 08:00

### Run the dashboard/API server

In a separate terminal:

```bash
uvicorn api.app:app --reload
```

Open:

```text
http://127.0.0.1:8000/
```

## Build and deployment

There is currently no Dockerfile, docker-compose file, CI pipeline, or packaging script in the repository.

Recommended deployment shape:

1. Provision Python 3.11+ on the target server.
2. Create a virtual environment.
3. Install `requirements.txt`.
4. Create a production `.env` file with real secrets.
5. Run `main.py` as a long-running worker process.
6. Run `uvicorn api.app:app --host 0.0.0.0 --port 8000` behind a reverse proxy if exposing the dashboard.
7. Protect the dashboard/API with authentication or network-level access control before public exposure.
8. Back up `ai_news.db` if historical news data matters.

Example production API command:

```bash
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

## Operations

### Trigger manual collection

From Telegram:

```text
/collect
```

From Python:

```bash
python -c "from main import collect_news; collect_news()"
```

### Send a daily digest manually

From Telegram:

```text
/digest
```

From Python:

```bash
python -c "from daily_digest import run_daily_digest; run_daily_digest()"
```

### Check today's data

```bash
python -c "from database import get_today_news; print(len(get_today_news()))"
```

## Known limitations

- No authentication or authorization is implemented.
- SQLite is local-file based; concurrent/high-volume deployments may need PostgreSQL or another server database.
- Twitter/X, Tavily, Perplexity, and Telegram calls depend on valid API keys and external API availability.
- LinkedIn collection is disabled.
- Category classification is simple keyword matching.
- Digest deep research can be slow and may fail if Perplexity quota or network access is unavailable.
- The dashboard is read-only; collection and digest actions are currently controlled through the worker and Telegram bot.

## Development notes

- Keep `.env` and `ai_news.db` out of git.
- Avoid committing generated caches such as `__pycache__/`.
- When adding a new collector, return dictionaries with these fields where possible:
  - `title`
  - `summary`
  - `source`
  - `url`
  - `category`
  - `published_date`
- Use `classify_category()` or replace it with a more robust classifier if category quality becomes important.
