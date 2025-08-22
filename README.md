# URL Scraper Dashboard (Flask)

A simple, production-ready scaffold to:
- Accept a product URL,
- Scrape key stats (title, price, rating, reviews, availability, seller),
- Store in a database,
- Serve it through APIs, and
- Visualize on a dashboard with a price history chart.

> ⚠️ **Legal & Ethical Note**: Respect each website's Terms of Service and robots.txt. Do not hammer servers; add delays and avoid bypassing access controls or anti-bot protections. This code is for educational use; you are responsible for how you use it.

---

## Folder Structure

```
url-scraper-dashboard/
├─ app/
│  ├─ __init__.py
│  ├─ config.py
│  ├─ extensions.py
│  ├─ models.py
│  ├─ scraper/
│  │  ├─ __init__.py
│  │  └─ scraper.py
│  ├─ blueprints/
│  │  ├─ api/
│  │  │  ├─ __init__.py
│  │  │  └─ routes.py
│  │  └─ main/
│  │     ├─ __init__.py
│  │     ├─ routes.py
│  │     └─ templates/
│  │        ├─ base.html
│  │        ├─ index.html
│  │        └─ dashboard.html
├─ migrations/           # created at runtime by Flask-Migrate
├─ requirements.txt
├─ .env.example
├─ wsgi.py
└─ README.md
```

## What Each File Does

- **app/__init__.py** — App factory: creates Flask app, registers blueprints, initializes DB & migrations.
- **app/config.py** — Centralized configuration (reads `.env`), SQLAlchemy URI, secrets.
- **app/extensions.py** — Extensions (SQLAlchemy + Migrate) instances.
- **app/models.py** — ORM models: `Product`, `PriceHistory`, `ScrapeLog`.
- **app/scraper/scraper.py** — Core scraper. Tries domain-specific parsing (Amazon) + generic OpenGraph/product meta fallback.
- **app/blueprints/api/routes.py** — REST API to fetch products and histories, and a POST endpoint to trigger scraping.
- **app/blueprints/main/routes.py** — HTML routes: form to submit URL, dashboard view.
- **templates** — Jinja templates: base layout, index with URL form, dashboard with Chart.js price history.
- **wsgi.py** — Entry point for local dev (`python wsgi.py`) and for WSGI servers like gunicorn/uwsgi.

---

## Quick Start

1) **Create & activate a virtualenv**
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

2) **Install dependencies**
```bash
pip install -r requirements.txt
```

3) **Configure environment**
```bash
cp .env.example .env
# (Optional) edit .env to change DB path or secret
```

4) **Initialize database (with migrations)**
```bash
export FLASK_APP=app:create_app
flask db init            # creates migrations/ (run once)
flask db migrate -m "init"
flask db upgrade
```

> Tip: For quick local dev, the app also calls `db.create_all()` so it works even before migrations,
> but you should still use migrations for schema changes.

5) **Run the app**
```bash
python wsgi.py
# Visit http://127.0.0.1:5000
```

---

## Key Endpoints

- **HTML**
  - `GET /` — URL input form + recent products
  - `POST /scrape` — Form submit → scrape + save → redirect to dashboard
  - `GET /dashboard/<id>` — Product card + price history chart

- **API**
  - `POST /api/scrape` — `{ "url": "..." }` → scrape now (sync) and upsert
  - `GET  /api/products?limit=20` — list products (newest first)
  - `GET  /api/products/<id>` — single product
  - `GET  /api/products/<id>/history` — price history points

---

## Implementation Notes

- **Scraper Strategy**
  - Adds a realistic User-Agent and timeouts.
  - Parses Amazon with common selectors (may change over time).
  - Falls back to OpenGraph/product microdata when possible.
  - Normalizes price strings to floats (best effort).

- **Upsert Logic**
  - If URL exists → update fields, append to `PriceHistory`.
  - Else → create new `Product` and first `PriceHistory` row.

- **Dashboard**
  - Server-side renders the product card.
  - Fetches history via API and renders a Chart.js line chart.

---

## Next Steps (Optional Enhancements)

- Rotate user agents & delays; respect rate limits.
- Add Playwright for JS-heavy pages.
- Background jobs (Celery/Redis) for large-scale scraping.
- Auth + role-based admin area.
- Postgres for production, Docker Compose for deployment.
