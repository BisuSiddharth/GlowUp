<!-- NOTE: The journal entries (Stuck -> Solved / TIL) are drafted from common real-world pitfalls.
     Edit them to match what actually happens while building. -->

# ✨ GlowUp

### *Where messy data gets its glow up.*

**GlowUp** is a multi-source ETL and sales dashboard. It takes chaotic CSV exports and API responses, gives them a full makeover, and turns them into clean, interactive cohort and regional insights.

An end-to-end data engineering and analytics project: ingest sales data from **CSV files and REST APIs**, clean and validate it with **Python/Pandas**, load it into a **PostgreSQL** star-schema warehouse, and explore it through an **interactive dashboard** with cohort retention and regional sales views.

> **Status:** 🟢 Day 1 complete: the full pipeline (extract → clean → validate → load), the star-schema warehouse, a 3-page dashboard, and a test suite all run end to end on bundled sample data.

---

## Table of Contents

- [Overview](#overview)
- [Why I Built This](#why-i-built-this)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Data Sources](#data-sources)
- [Data Model](#data-model)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Dashboard Views](#dashboard-views)
- [Data Quality & Testing](#data-quality--testing)
- [Build Journal: Stuck, Solved, Learned](#build-journal-stuck-solved-learned)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

Real-world sales data rarely lives in one place. Orders arrive as CSV exports, customer and product details come from APIs, and currency or regional reference data comes from yet another source. This project demonstrates how to:

1. **Extract** data from multiple heterogeneous sources
2. **Transform** it into a clean, consistent, analysis-ready shape
3. **Load** it into a relational warehouse using a dimensional model
4. **Visualize** it with interactive cohort and regional analytics

It is designed to be reproducible (one command to spin up), testable, and easy to extend with new sources.

## Why I Built This

I kept seeing "ETL + dashboard" projects that started with one tidy CSV and ended with a pretty chart, and I realized I had never built one where the data fought back. That's where the name comes from: I wanted to take data at its worst and watch it **glow up** into something people actually enjoy exploring. So I picked the messy version on purpose: **two kinds of sources, inconsistent formats, a real database, and questions that need actual SQL** (like "how many customers from January came back in March?").

My goals were simple:

- Get comfortable with the full journey from raw file to dashboard, not just one slice of it
- Learn what breaks in a pipeline when you run it twice, or on a bad day
- Leave behind a repo that someone else can clone and run in a few minutes
- Make analytics feel fun, because a dashboard people *want* to open is a dashboard that gets used

Throughout this README you'll find little notes like **"Stuck → Solved"** and **"TIL"** (today I learned). Those are the moments where I got blocked or discovered something neat. A full list lives in the [Build Journal](#build-journal-stuck-solved-learned) near the end.

## Features

- **Multi-source ingestion**: batch CSV files plus paginated REST API calls with retries and rate-limit handling
- **Robust cleaning**: type coercion, deduplication, null handling, standardized country/region codes, currency normalization
- **Idempotent loads**: re-running the pipeline never creates duplicates (upserts on business keys)
- **Star-schema warehouse** in PostgreSQL (fact and dimension tables)
- **Data quality checks**: schema validation and rule-based checks that fail the run loudly
- **Interactive dashboard**: filters by date, region, product category, and channel
- **Cohort analysis**: customer retention heatmap by first-purchase month
- **Regional analytics**: revenue, orders, and AOV by country and region
- **Dockerized** local environment (Postgres + app) for one-command setup
- **CLI-driven** pipeline with logging and run summaries

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        A[CSV files<br/>orders, customers]
        B[REST API<br/>products, FX rates]
    end

    subgraph ETL["ETL (Python / Pandas)"]
        C[Extract]
        D[Validate & Clean]
        E[Transform<br/>enrich, derive metrics]
    end

    subgraph Warehouse["PostgreSQL"]
        F[(staging)]
        G[(warehouse<br/>star schema)]
    end

    H[Interactive Dashboard<br/>cohorts · regions · KPIs]

    A --> C
    B --> C
    C --> D --> E --> F --> G --> H
```

### The Glow-Up Stages

| Stage | Where it lives | What happens |
| --- | --- | --- |
| 😵 **Before** | `data/raw/`, source APIs | Mixed date formats, duplicates, missing values, inconsistent country names |
| 🧼 **Cleanup** | Pandas + validation | Types fixed, duplicates removed, bad rows quarantined |
| 💅 **Makeover** | `staging` → `warehouse` | Enriched, currency-normalized, modeled into a star schema |
| ✨ **Glow-up** | Dashboard | Interactive KPIs, regional views, and cohort retention |

**Flow:** raw data lands in a `staging` schema, gets transformed and upserted into the `warehouse` schema, and the dashboard reads from warehouse views.

## Tech Stack

| Layer            | Choice                                   |
| ---------------- | ---------------------------------------- |
| Language         | Python 3.11+                             |
| Data processing  | Pandas                                   |
| Validation       | Pandera (or Great Expectations)          |
| Database         | PostgreSQL 16                            |
| DB access        | SQLAlchemy + psycopg                     |
| CLI              | Typer                                    |
| Dashboard        | Streamlit + Plotly                       |
| Config           | python-dotenv / Pydantic Settings        |
| Testing          | pytest                                   |
| Code quality     | Ruff, Black, pre-commit                  |
| Containers       | Docker & Docker Compose                  |
| CI               | GitHub Actions                           |

> The warehouse layer is kept portable, so swapping PostgreSQL for BigQuery, Snowflake, or DuckDB later is a contained change.

## Project Structure

```
glowup/
├── README.md
├── LICENSE
├── .env.example
├── .gitignore
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
├── Makefile
│
├── data/
│   ├── raw/                  # Source files and API pulls (git-ignored)
│   ├── processed/            # Cleaned CSVs + rejects.csv (git-ignored)
│   └── sample/               # Committed, deliberately messy sample dataset
│
├── src/glowup/
│   ├── config.py             # Settings & environment loading
│   ├── cli.py                # Typer CLI: init-db, extract, transform, load, run-all
│   ├── pipeline.py           # The ETL stages
│   ├── sample_data.py        # Reproducible messy-data generator
│   ├── extract/
│   │   ├── csv_loader.py
│   │   └── api_client.py     # Retries + exponential backoff
│   ├── transform/
│   │   ├── clean.py          # Typing, aliases, quarantine of bad rows
│   │   └── enrich.py         # FX normalization, joins, revenue_usd
│   ├── validate/
│   │   └── schemas.py        # Pandera contracts
│   ├── load/
│   │   ├── staging.py        # Truncate + reload staging tables
│   │   └── warehouse.py      # Idempotent upserts into the star schema
│   └── utils/
│       └── logging.py
│
├── sql/
│   ├── 01_schemas.sql
│   ├── 02_staging_tables.sql
│   ├── 03_warehouse_tables.sql   # includes dim_date via generate_series
│   ├── 04_views.sql              # Cohort & regional analytics views
│   └── 05_load_warehouse.sql     # staging -> warehouse upserts
│
├── dashboard/
│   ├── app.py                # Streamlit entrypoint
│   ├── data.py               # Cached SQL queries
│   ├── components/filters.py # Shared sidebar filters
│   └── pages/
│       ├── 1_Overview.py
│       ├── 2_Regional.py
│       └── 3_Cohorts.py
│
├── tests/
│   ├── unit/
│   └── integration/          # Runs against a real PostgreSQL
│
├── notebooks/                # Exploration (optional)
├── docs/                     # Diagrams, ERD, design notes
└── .github/workflows/ci.yml
```

## Data Sources

| Source             | Type     | Content                                   | Notes                                        |
| ------------------ | -------- | ----------------------------------------- | -------------------------------------------- |
| `orders.csv`       | CSV      | Order headers and line items              | Timestamps, amounts, channel, customer ID    |
| `customers.csv`    | CSV      | Customer profile and location             | Country, signup date                         |
| Products API       | REST API | Product catalog and categories            | e.g. a public mock store API                 |
| FX Rates API       | REST API | Daily exchange rates                      | e.g. Frankfurter (free, no key required)     |
| Region reference   | CSV      | Country → region / sub-region mapping     | Used for regional rollups                    |

A small **sample dataset** is included in `data/sample/` so the project runs end to end without any external setup. Larger datasets (e.g. a public retail dataset from Kaggle or UCI) can be dropped into `data/raw/`.

> [!WARNING]
> **Stuck → Solved: the FX rates that "disappeared" on weekends.**
> I joined orders to exchange rates by date and suddenly weekend orders had no USD revenue. Turns out currency APIs only publish rates on business days. I fixed it by reindexing the rates to a full daily calendar and forward-filling, so Saturday and Sunday reuse Friday's rate.

> [!NOTE]
> **TIL:** Pandas 2.x can parse a column with several date styles in one go using `pd.to_datetime(..., format="mixed", errors="coerce")`. Rows that still fail become `NaT`, and I route them into a `rejects` file instead of silently dropping them.

## Data Model

A classic **star schema** in the `warehouse` schema:

**Fact table**
- `fact_sales`: one row per order line (order_id, date_key, customer_key, product_key, region_key, quantity, unit_price, discount, revenue_usd)

**Dimensions**
- `dim_date`: calendar attributes (day, week, month, quarter, year)
- `dim_customer`: customer attributes plus `first_purchase_month` (cohort key)
- `dim_product`: product name, category, brand
- `dim_region`: country, region, sub-region
- `dim_channel`: web, mobile, store, marketplace

**Analytics views** (`sql/04_views.sql`)
- `vw_monthly_revenue`
- `vw_regional_summary`
- `vw_customer_cohorts`: cohort month × months-since-first-purchase retention matrix

> [!TIP]
> **TIL: you don't need a Python loop to build a calendar table.** PostgreSQL's `generate_series('2020-01-01'::date, '2030-12-31'::date, '1 day')` produces every date in one query, and I derive week, month, and quarter from it for `dim_date`.

> [!WARNING]
> **Stuck → Solved: cohort retention made my brain hurt.**
> I tried to compute "months since first purchase" with self-joins and got slow, confusing SQL. The breakthrough was a window function: `MIN(order_month) OVER (PARTITION BY customer_id)` gives each customer's cohort month in one pass, and a simple date difference gives the retention column. The query got shorter *and* faster.

## Getting Started

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Git

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/glowup.git
cd glowup

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -e ".[dev]"

# 4. Configure environment variables
cp .env.example .env

# 5. Start PostgreSQL
docker compose up -d db

# 6. Run the whole pipeline on the bundled sample data (no network needed)
glowup run-all --offline

# 7. Open the dashboard
streamlit run dashboard/app.py
```

> [!WARNING]
> **Stuck → Solved: "connection refused" on the first run.**
> My ETL container kept starting before PostgreSQL was ready to accept connections. Adding a `healthcheck` (using `pg_isready`) to the database service and `depends_on: condition: service_healthy` to the app service fixed it for good. No more `sleep 10` hacks.

### Environment Variables

Defined in `.env` (see `.env.example`):

```ini
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=glowup_dw
POSTGRES_USER=glowup_user
POSTGRES_PASSWORD=change_me

PRODUCTS_API_URL=https://fakestoreapi.com
FX_API_URL=https://api.frankfurter.app
RAW_DATA_DIR=data/raw
LOG_LEVEL=INFO
```

## Usage

### Run the ETL pipeline

```bash
# Full pipeline: extract → clean → validate → load
glowup run-all            # pulls live APIs
glowup run-all --offline  # uses the bundled sample API payloads

# Or run individual stages
glowup extract
glowup transform
glowup load
```

### Launch the dashboard

```bash
streamlit run dashboard/app.py
```

Then open <http://localhost:8501>.

### Common commands (Makefile)

```bash
make setup      # start the database, install deps, create tables
make etl        # run the full pipeline
make dashboard  # launch the dashboard
make test       # run the test suite
make lint       # ruff + black checks
```

## Dashboard Views

This is the final glow-up: where the cleaned data finally gets to show off.

1. **Overview**: headline KPIs (revenue, orders, AOV, active customers), monthly revenue trend, top products and categories
2. **Regional**: choropleth map and ranked tables for revenue by country/region, period-over-period growth
3. **Cohorts**: retention heatmap by first-purchase month, cohort size, and revenue per cohort over time

All views support global filters for **date range, region, category, and channel**.

> [!NOTE]
> **Stuck → Solved: the dashboard felt sluggish.**
> Streamlit reruns the whole script on every click, so my SQL queries were firing again and again. Wrapping the query functions in `@st.cache_data(ttl=600)` made filter changes feel instant, and the database stopped getting hammered.

## Data Quality & Testing

- **Schema validation** on every source (column presence, dtypes, allowed values)
- **Business rules**: no negative quantities, order dates not in the future, valid country codes, referential integrity between facts and dimensions
- **Unit tests** for cleaning and transformation functions
- **Integration tests** that run the pipeline against a temporary Postgres container
- **CI** via GitHub Actions: lint, test, and build on every push and pull request

> [!TIP]
> **TIL:** By default, Pandera stops at the first validation error, which meant fixing bad data one failure at a time. Passing `lazy=True` collects *every* failure into a single report, which turned a 10-run debugging loop into one.

> [!WARNING]
> **Stuck → Solved: my pipeline created duplicates on the second run.**
> The first version just appended rows. Re-running meant doubled revenue, which is exactly the kind of bug that quietly ruins a dashboard. I switched the loaders to `INSERT ... ON CONFLICT (business_key) DO UPDATE`, so running the pipeline ten times gives the same result as running it once.

```bash
pytest -v
pytest --cov=glowup
```

## Build Journal: Stuck, Solved, Learned

A running log of the speed bumps and small discoveries along the way.

### 🧗 Stuck → Solved

| I got stuck on... | What I tried first | What actually worked |
| --- | --- | --- |
| Dates in five different formats across CSVs | Hand-written `strptime` patterns for each one | `pd.to_datetime(format="mixed", errors="coerce")` plus a rejects file for the leftovers |
| Integer IDs turning into floats (`101.0`) | Casting back with `astype(int)`, which crashed on nulls | Pandas nullable dtype `Int64`, which keeps integers *and* allows missing values |
| Loading 500k rows took forever | `df.to_sql()` with default settings, row by row | `chunksize` + `method="multi"`, and for big loads PostgreSQL's `COPY` through psycopg |
| Weekend orders with no exchange rate | Dropping those orders (bad idea) | Reindex rates to every calendar day and forward-fill |
| Duplicate rows after re-running | Truncating tables before every load | Upserts with `ON CONFLICT DO UPDATE`, making the pipeline idempotent |
| Flaky API calls failing the whole run | A bare `try/except` that hid the real error | Retries with exponential backoff (using `tenacity`) and clear logging of the failing URL |
| App starting before the database was ready | `sleep` statements in a shell script | Docker Compose healthchecks with `service_healthy` |

### 💡 Things I Learned (TIL)

- **Idempotency is a feature, not a nicety.** Designing for "safe to re-run" from day one removed a whole category of bugs.
- **Window functions are a superpower.** Cohorts, running totals, and "first purchase" logic all became one-liners once I stopped reaching for self-joins.
- **Reject, don't delete.** Sending bad rows to a quarantine file made data quality *visible* and gave me a to-do list of upstream problems.
- **`EXPLAIN ANALYZE` is a great teacher.** Adding one index on `fact_sales(date_key, region_key)` made a regional query visibly faster, and the query plan showed me why.
- **Caching changes how a dashboard feels.** Same charts, completely different experience.
- **GitHub renders Mermaid and alert callouts natively**, so documentation can have diagrams and highlights without any extra tooling.

### 🔭 What I'd Do Differently Next Time

- Start with data-quality tests *before* writing transformations, not after
- Introduce dbt earlier so the SQL transformations are versioned and tested
- Add incremental loads from day one instead of full refreshes

## Roadmap

- [x] Repository scaffolding, config, and Docker setup
- [x] CSV and API extractors with retry logic
- [x] Cleaning and validation layer
- [x] Staging and warehouse DDL
- [x] Idempotent upsert loaders
- [x] Analytics views (regional + cohort)
- [x] Streamlit dashboard (Overview, Regional, Cohorts)
- [x] Unit and integration tests
- [x] GitHub Actions CI
- [ ] Incremental loads (watermark-based)
- [ ] Orchestration with Prefect or Airflow
- [ ] dbt models for the transformation layer
- [ ] Cloud warehouse option (BigQuery or Snowflake)

## Contributing

Contributions are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Open a pull request

Please run `make lint test` before submitting.

## License

Distributed under the MIT License. See `LICENSE` for details.

---

<p align="center">Built with ☕, SQL, and a lot of <code>df.head()</code>. Give it a ⭐ if your data needed a glow up too.</p>
