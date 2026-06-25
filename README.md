# Job Collector

Extensible backend framework for aggregating job postings from 50+ sources.
Built as the data layer for an AI-powered job search platform.

---

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Pydantic v2 |
| ORM | SQLAlchemy 2.x (async) |
| Database | PostgreSQL via asyncpg |
| HTTP client | httpx (async) |
| HTML parsing | selectolax / BeautifulSoup4 |
| Retry | tenacity |
| Logging | loguru |
| Config | pydantic-settings |
| Linting | Ruff + Black + mypy |
| Tests | pytest + pytest-asyncio |

---

## Setup

```bash
# 1. Clone and enter the repo
git clone https://github.com/yourorg/job-collector
cd job-collector

# 2. Create a virtual environment
python3.13 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your Supabase DATABASE_URL

# 5. Run the server
uvicorn app.main:app --reload
```

---

## Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | `postgresql+asyncpg://postgres:pass@<project-ref>.supabase.co:5432/postgres?sslmode=require` |
| `LOG_LEVEL` | No | `INFO` | `TRACE / DEBUG / INFO / WARNING / ERROR` |
| `USER_AGENT` | No | `JobCollector/1.0` | HTTP User-Agent header |
| `REQUEST_TIMEOUT` | No | `30` | HTTP timeout in seconds |

---

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Health check — `{"status": "running"}` |
| `GET` | `/jobs/sources` | List all registered collector slugs |
| `GET` | `/jobs/` | Query persisted jobs (filterable, paginated) |
| `POST` | `/jobs/collect/{source}` | Trigger a single collector |
| `POST` | `/jobs/collect` | Trigger all registered collectors |

### Example: list remote jobs from Greenhouse

```
GET /jobs/?source=greenhouse&remote=true&limit=20
```

---

## Adding a new collector

Adding support for a new source requires **three steps** and touches **zero existing files**.

### Step 1 — Create the collector module

```python
# app/collectors/greenhouse.py
from app.collectors.base import BaseCollector, CollectorError
from app.models.job import Job
from app.utils.http import fetch_with_retry, get_client


class GreenhouseCollector(BaseCollector):
    source_name = "greenhouse"

    _BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{company}/jobs"

    def __init__(self, company_slug: str) -> None:
        self._company_slug = company_slug

    async def collect(self) -> list[Job]:
        url = self._BASE_URL.format(company=self._company_slug)
        try:
            async with get_client() as client:
                response = await fetch_with_retry(client, url)
        except Exception as exc:
            raise CollectorError(self.source_name, f"Failed to fetch {url}", cause=exc) from exc

        raw_jobs = response.json().get("jobs", [])
        return [self._parse(item) for item in raw_jobs]

    def _parse(self, item: dict) -> Job:
        return Job(
            source=self.source_name,
            company=self._company_slug,
            title=item["title"],
            apply_url=item["absolute_url"],
            location=item.get("location", {}).get("name"),
            posted_at=item.get("updated_at"),
        )
```

### Step 2 — Register in the collector registry

```python
# app/collectors/__init__.py  (add two lines)
from app.collectors.greenhouse import GreenhouseCollector

REGISTRY["greenhouse"] = GreenhouseCollector
```

### Step 3 — Import in main.py lifespan

```python
# app/main.py  (one line in the lifespan startup block)
from app.collectors import greenhouse  # noqa: F401
```

That is the complete addition.  The framework picks it up automatically:
- `GET /jobs/sources` lists it.
- `POST /jobs/collect/greenhouse` runs it.
- `POST /jobs/collect` includes it in a full sweep.
- Job deduplication, persistence, and logging work with no further changes.

---

## Project structure

```
job-collector/
├── app/
│   ├── api/
│   │   └── routes.py          # FastAPI routers
│   ├── collectors/
│   │   ├── __init__.py        # Collector registry (REGISTRY dict)
│   │   └── base.py            # BaseCollector + CollectorError
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db.py              # Engine, session factory, get_session()
│   │   └── models.py          # SQLAlchemy ORM (JobRecord)
│   ├── models/
│   │   └── job.py             # Pydantic domain model (Job)
│   ├── services/
│   │   └── job_service.py     # Orchestration + persistence
│   ├── utils/
│   │   ├── http.py            # Shared httpx client + retry
│   │   └── logging.py         # Loguru configuration
│   ├── config.py              # pydantic-settings (Settings singleton)
│   └── main.py                # FastAPI app factory + lifespan
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_base_collector.py
│   └── test_job_model.py
├── .env.example
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Running tests

```bash
pytest -v
```

---

## Linting

```bash
ruff check app tests
black --check app tests
mypy app
```
