# AI News Aggregator

AI News Aggregator collects recent artificial-intelligence news from multiple sources, stores deduplicated items in SQLite, exposes an Arabic dashboard, and sends Arabic Telegram digests.

The current codebase is a Python application with two runtime entry points:

- `main.py` — scheduled collector + Telegram bot + daily digest worker.
- `api/app.py` — FastAPI dashboard and JSON API.

## Current system scope

This repository implements **AI news ingestion + Telegram distribution + read-only dashboard/API only**. There is **no** clinic management system, restaurant POS/booking stack, multi-tenant SaaS, generic BI/reporting product beyond dashboard totals/filters, or conversational LLM chatbot product—the Telegram bot is command-driven polling with fixed slash commands, not an open-ended chat assistant.

## Features

- Collects AI news from:
  - Twitter/X recent search API (`collectors/twitter.py`).
  - Hacker News Algolia API (`collectors/hackernews.py`).
  - RSS feeds (TechCrunch AI, VentureBeat AI, The Verge AI, MIT Technology Review AI topic, Wired AI tag — see `collectors/rss.py`).
  - Tavily web/news search (`collectors/web.py`).
  - LinkedIn placeholder collector returning no rows (`collectors/linkedin.py`).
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

`bot.py` starts a daemon thread that long-polls Telegram’s HTTP API with `requests` (the `python-telegram-bot` package is listed in `requirements.txt` but is **not** used by this code path).

Supported commands:

- `/start` or `/news` — build and send an Arabic digest for items collected in the **rolling last 24 hours** (`database.get_today_news()`), using summaries for the “top 3” sections unless `/digest`-style deep research was run separately.
- `/digest` — replies “in progress” to **whichever chat sent the command**, runs the same pipeline as the scheduled digest (`daily_digest.run_daily_digest`), and sends the **full digest message only** to `TELEGRAM_CHAT_ID` from `.env`. If you chat with the bot from a different Telegram account than that chat ID, you will not receive the digest body in your personal chat—only the acknowledgment line.
- `/collect` — trigger collection immediately and reply with **today’s row count** (`DATE(collected_at) = today` semantics via `get_today_news()` length after collect — same helper as `/news`, i.e. **rolling last 24 hours**, not strictly calendar midnight-to-midnight).
- `/stats` — source/category breakdown for items in the **rolling last 24 hours** (`get_today_news()`).
- `/help` — list commands.

Messages use Telegram Markdown (`parse_mode: Markdown`) and are split into chunks under Telegram’s size limit.

**Note:** `/api/stats` “today” uses `DATE(collected_at) = DATE('now')` (calendar day in SQLite’s `now`), which can disagree with the bot’s rolling 24-hour window for the same label “today”.

### Daily digest and deep research

`daily_digest.py`:

- Loads news via `get_today_news()` (**rolling last 24 hours** by `collected_at`).
- Picks up to three items with `pick_top_3()` (prefers distinct categories: model → company → product → general, then fills remaining slots).
- Calls Perplexity Chat Completions (`sonar-deep-research`) per top item for Arabic deep-research paragraphs (`deep_research`).
- Composes an Arabic digest grouped by category plus the three detailed sections (`compose_digest`).
- Sends the finished digest with `send_telegram()` to **`TELEGRAM_CHAT_ID` only** (not to arbitrary callers unless that ID matches their chat).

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

- `APIFY_API_KEY` and `OPENAI_API_KEY` are loaded by `config.py` but are not referenced elsewhere in this repository.
- `PERPLEXITY_API_KEY` is required for **`run_daily_digest()`** paths only (scheduled digest at 08:00 and Telegram `/digest`). `/start` and `/news` compose the digest from stored summaries/titles only—no Perplexity call.
- `TAVILY_API_KEY` is required for `collectors/web.py` (Tavily client).
- `TWITTER_BEARER_TOKEN` is required for `collectors/twitter.py`; without it, Twitter collection fails at runtime (errors are printed, other collectors still run).
- `TELEGRAM_BOT_TOKEN` is required for any bot command or outbound Telegram send. `TELEGRAM_CHAT_ID` is required for scheduled digests and for the **delivered** digest body from `run_daily_digest()`; polling still starts if misconfigured but sends will fail.

`config.py` sets `DB_PATH = "ai_news.db"` (relative path, project working directory matters for both `main.py` and `uvicorn`).

## Dependencies and services

Python packages are listed in `requirements.txt` (install with `pip install -r requirements.txt`). Highlights:

- `python-dotenv` — loads `.env` in `config.py`.
- `requests` — HTTP client for Twitter, Hacker News, Perplexity, Telegram (including bot polling/sends).
- `tavily-python` — Tavily client for `collectors/web.py`.
- `feedparser` — RSS parsing.
- `python-telegram-bot` — **declared dependency only**; current bot code uses direct Bot API HTTP calls via `requests`.
- `schedule` — interval scheduling in `main.py`.
- `fastapi`, `uvicorn[standard]`, `jinja2`, `python-multipart` — dashboard/API server stack (multipart unused by current handlers but commonly bundled with FastAPI file uploads).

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

The SQLite file is created when `database.init_db()` runs. `main.py` does this on startup. If you run **only** the FastAPI app (`uvicorn api.app:app`), start the worker once or run manual init so `ai_news.db` exists:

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

### Check recent rows (rolling last 24 hours)

```bash
python -c "from database import get_today_news; print(len(get_today_news()))"
```

## Known limitations

- No authentication or authorization is implemented.
- SQLite is local-file based; concurrent/high-volume deployments may need PostgreSQL or another server database.
- Twitter/X, Tavily, Perplexity, and Telegram calls depend on valid API keys and external API availability.
- LinkedIn collection is a stub returning an empty list (`collectors/linkedin.py`).
- Category classification is simple keyword matching in `collectors/twitter.py::classify_category`, reused by other collectors.
- Digest deep research can be slow (three sequential Perplexity calls for top stories) and may return error text if Perplexity responds unexpectedly or quotas fail.
- The dashboard is read-only; collection and digest actions are driven by `main.py` and Telegram commands.
- **Digest routing:** outbound digest content goes to `TELEGRAM_CHAT_ID`, not necessarily the user who typed `/digest`.
- **“Today” semantics:** `/api/stats` uses SQLite calendar “today”; bot helpers use a rolling 24-hour window—numbers may differ for the same wall-clock moment.
- Tavily search queries in `collectors/web.py` embed fixed example years in the query strings; refresh wording periodically if relevance drops.

## Development notes

- `.gitignore` excludes virtualenvs, `.env`, `*.db`, caches, IDE folders, and common Python build/test artifacts—keep secrets and local SQLite files untracked.
- Avoid committing generated caches such as `__pycache__/`.
- When adding a new collector, return dictionaries with these fields where possible:
  - `title`
  - `summary`
  - `source`
  - `url`
  - `category`
  - `published_date`
- Use `classify_category()` or replace it with a more robust classifier if category quality becomes important.
