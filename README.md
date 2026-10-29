# LeadPulse AI — AI-Powered B2B Lead Intelligence Platform

A production-quality MVP for natural language B2B lead generation, entity resolution, verifiable data lineage, and on-demand deliverability verification.

---

## 1. System Architecture

```mermaid
flowchart TD
    User([User Prompt: 'Find HR Managers at tech companies in India']) --> UI[React + Vite SaaS Dashboard]
    UI --> API[FastAPI REST Backend]
    
    subgraph Pipeline [Ingestion & Processing Pipeline]
        API --> Parser[LLM Query Parser with 1-Shot Retry]
        Parser --> Router[Country Router: India & Global Adapters]
        Router --> Discovery[Public Source Discovery: Team Pages, Registries & News]
        Discovery --> Normalizer[Normalization Engine: Legal Suffixes, Domains & Roles]
        Normalizer --> Resolver[Entity Resolution: Domain-First & Anti-Merge Rules]
        Resolver --> Scorer[Explainable Confidence Scorer: Reliability + Corroboration + Recency]
    end

    subgraph Storage [Persistence & Lineage]
        Resolver --> Postgres[(PostgreSQL / SQLite Database)]
        Scorer --> Postgres
        Postgres --> Cache[(24-Hour Shared Query Cache)]
    end

    subgraph Verification [On-Demand Verification & Compliance]
        UI -->|User Click: Verify Now| EmailVerify[Email Verification Service: DNS MX & Provider]
        EmailVerify --> Postgres
        UI -->|Privacy Request| Removal[Data Subject Removal: GDPR / CCPA Expungement]
        Removal --> Postgres
    end

    Cache -.->|Instant Cache Hit| UI
    Postgres --> UI
```

---

## 2. Core Pillars & Design Philosophy

1. **Zero Data Fabrication**: We never invent people, job titles, companies, or emails. Every single returned lead is corroborated by a public URL, a verbatim excerpt snippet, and an observed timestamp.
2. **Explicit Verification Labels**: Every data field is clearly labelled as `verified`, `inferred`, or `unavailable`. Pattern-generated emails are marked `inferred` until verified via DNS MX lookups on user request.
3. **Anti-Merge Guardrails**: Two people with the same name at different companies are **never merged**. Ambiguous same-company title changes are flagged as `"possible_match"`.
4. **Explainable Confidence Heuristic**: Confidence is not an opaque probability. We report an auditable breakdown:
   $$\text{Score} = (0.35 \times \text{Source Reliability}) + (0.25 \times \text{Title Match}) + (0.20 \times \text{Corroboration}) + (0.10 \times \text{Recency}) - \text{Conflict Penalty}$$
   Syndicated copies of the exact same press release or snippet are de-duplicated and never counted as independent corroborating sources.
5. **Strict Web Compliance**: We use only permitted public corporate sources, respect `robots.txt`, identify with a compliant User-Agent, and never scrape LinkedIn or bypass authentication walls.

---

## 3. Technology Stack

- **Backend**: Python 3.13 / 3.11+, FastAPI, Uvicorn (ASGI), SQLAlchemy 2.0 (ORM), Pydantic v2, Alembic (Migrations), pytest, httpx.
- **Database**: PostgreSQL 18 (production) with dynamic dialect switching to SQLite (for fast in-memory test isolation).
- **Frontend**: React 18 / 19, TypeScript, Vite, Tailwind CSS, Lucide Icons. Meets WCAG AA accessibility standards with full dark and light mode support.

---

## 4. Repository Structure

```text
lead_generation/
├── backend/
│   ├── alembic/                      # Alembic schema migrations
│   │   └── versions/                 # 001_initial, 002_evidence, 003_searches, 004_verifications
│   ├── app/
│   │   ├── api/routes/               # HTTP endpoints: companies, people, search, leads, email, removal
│   │   ├── core/                     # config.py (Pydantic settings), database.py, rate_limiter.py
│   │   ├── models/                   # SQLAlchemy 2.0 declarative models
│   │   ├── schemas/                  # Pydantic schemas (Pydantic v2 from_attributes)
│   │   ├── repositories/             # Database access layer (CRUD & queries)
│   │   ├── services/                 # Business logic orchestration
│   │   ├── sources/                  # BaseSourceAdapter, IndiaSourceAdapter, GlobalSourceAdapter, CountryRouter
│   │   └── pipeline/                 # normalization.py, query_parser.py, entity_resolution.py, scoring.py
│   ├── tests/                        # 60 automated unit and integration tests (100% pass)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/               # Header, SearchBar, ResultsTable, LeadDetailDrawer, StatusBadge, etc.
│   │   ├── services/api.ts           # Typed API client with live polling
│   │   ├── types/lead.ts             # TypeScript interfaces matching backend models
│   │   └── index.css                 # Design tokens, semantic palette, dark mode variables
│   ├── package.json
│   └── vite.config.ts
├── .gitignore
└── README.md
```

---

## 5. Quick-Start Guide

### Prerequisites
- Python 3.11+ (Python 3.13 supported)
- Node.js 18+ and npm
- PostgreSQL (or local SQLite fallback)

### Step 1: Backend Setup
```powershell
# 1. From workspace root, activate virtual environment
.\venv\Scripts\activate

# 2. Configure environment variables
Copy-Item backend\.env.example backend\.env

# 3. Apply database migrations
cd backend
alembic upgrade head
cd ..

# 4. Start the FastAPI development server
.\venv\Scripts\uvicorn backend.app.main:app --reload --port 8000
```
- Interactive OpenAPI documentation will be live at: [http://localhost:8000/docs](http://localhost:8000/docs)
- Heartbeat health check: [http://localhost:8000/health](http://localhost:8000/health)

### Step 2: Frontend Setup
```powershell
# Open a new terminal in the frontend directory
cd frontend

# Run Vite development server
npm run dev
```
- Open your browser at: [http://localhost:5173](http://localhost:5173)

---

## 6. Running Automated Tests

The test suite contains **60 comprehensive tests** covering normalization, query parsing, entity resolution, confidence scoring, caching, rate limiting, and REST endpoints:

```powershell
.\venv\Scripts\python.exe -m pytest backend/tests/ -v
```

All 60 tests execute in under 2 seconds.

---

## 7. REST API Catalog

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/search` | Submit natural-language query; returns background `search_id` or 24h cache hit |
| `GET` | `/api/search/{id}` | Poll background execution status and retrieve leads with evidence |
| `GET` | `/api/leads` | Searchable, filterable leads directory (`?country=`, `?q=`, `?role_family=`) |
| `GET` | `/api/leads/{id}` | Inspect lead with verbatim citations and confidence breakdown |
| `POST` | `/api/email/verify` | On-demand domain MX verification and provider check |
| `POST` | `/api/removal-requests`| GDPR / CCPA right-to-erasure removal request |
| `GET` | `/api/companies` | List companies with pagination |
| `POST` | `/api/companies` | Create company with unique domain validation |
| `GET` | `/health` | Cloud-native health check endpoint |

---

## 8. Known Limitations

- **Permitted Public Web Only**: Because we strictly forbid bypassing login walls or scraping protected platforms (like LinkedIn), discovery is restricted to open web sources (company about/team directories, corporate filings, press releases, and search indexes).
- **On-Demand Email Verification**: Email deliverability checks are executed strictly on user request rather than pre-scraped in bulk, respecting destination mail server rate limits.
- **Sliding-Window Rate Limits**: By default, search endpoints enforce 40 requests/minute and 300 requests/day per client IP.

---

## 9. Legal, Privacy & Ethical Compliance

- **No LinkedIn Scraping**: This system explicitly prohibits scraping LinkedIn or social media accounts. All discovery targets open corporate websites in accordance with `robots.txt` directives.
- **GDPR / CCPA Right to Erasure**: Anyone can submit an expungement request via the `/api/removal-requests` endpoint or the frontend modal. Verified requests immediately deactivate the record and erase all associated contact information.
- **Bot Identification**: Outgoing web probes identify via a compliant User-Agent header (`LeadGenBot/1.0 (+https://example.com/bot; compliance-ready)`).
