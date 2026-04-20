# Urban Intelligence Platform

A full-stack infrastructure scoring and decision-support system for urban zone analysis.

Ingests raw geospatial metrics, runs them through a configurable scoring engine, persists results to a PostGIS database, and surfaces decisions through a REST API and real-time React dashboard.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        DATA PIPELINE                        │
│                                                             │
│  Airflow DAG (daily @ 06:00)                                │
│  ingest → validate → score → load → notify                  │
│     │          │        │       │                           │
│  zones.json  quality  OR-Tools  PostgreSQL                  │
│             checks   scoring   + PostGIS                    │
└─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                        SERVING LAYER                        │
│                                                             │
│  FastAPI  ──  Redis (cache, TTL 30-60s)                     │
│    │                                                        │
│  /api/zones       — paginated, filterable                   │
│  /api/stats       — aggregations + percentiles              │
│  /api/zones/rescore — live re-score with custom weights     │
│  /api/pipeline/runs — observability                         │
└─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                       FRONTEND                              │
│                                                             │
│  React + Vite                                               │
│  ├─ KPI cards (invest/hold/avoid counts, avg score)         │
│  ├─ Mapbox GL map (colored markers by decision)             │
│  ├─ Score breakdown (Recharts radar + bar)                  │
│  ├─ Zone table (filterable, searchable)                     │
│  └─ Pipeline run history                                    │
└─────────────────────────────────────────────────────────────┘
```

---

## Stack

| Layer          | Technology                          | Reason                                              |
|----------------|-------------------------------------|-----------------------------------------------------|
| Orchestration  | Apache Airflow 2.9                  | Industry standard; retry logic, observability, DAG UI |
| Database       | PostgreSQL 16 + PostGIS 3.4         | Geospatial queries; production-grade                |
| Cache          | Redis 7                             | Sub-10ms API responses on repeated queries          |
| Backend        | FastAPI + SQLAlchemy                | Async-ready; auto-generated OpenAPI docs            |
| Scoring engine | Python + Pydantic                   | Pure functions; fully testable; config-driven       |
| Frontend       | React + Vite + Mapbox GL + Recharts | Composable; fast HMR; no framework lock-in          |
| Infra          | Docker Compose                      | One-command local + cloud parity                    |

---

## Scoring Engine

The scoring engine is the core of the system. It's designed to be:

- **Configurable** — weights and decision thresholds are defined in `ScoringConfig`, not hardcoded
- **Validated** — `ScoringWeights` enforces that all weights sum to 1.0 at construction time
- **Testable** — pure functions with no side effects; 20 unit tests cover all edge cases
- **Transparent** — every score includes a full metric breakdown for explainability

```python
# Weights are externally configurable — business can tune without code changes
config = ScoringConfig(
    weights=ScoringWeights(population_density=0.30, broadband_coverage=0.20, ...),
    thresholds=DecisionThresholds(invest=0.70, hold=0.45),
)
result = score_zone(zone, config)
# result.decision, result.composite_score, result.breakdown, result.flags
```

Penalty metrics (flood risk, noise pollution) are inverted before weighting — a high flood risk **reduces** the composite score. This is explicit and documented.

---

## Data Pipeline

The Airflow DAG runs 5 atomic, idempotent tasks:

```
ingest → validate → score → load → notify
```

- **ingest**: loads raw zone data from JSON (extensible to API/S3)
- **validate**: quality gate — missing fields, coordinate bounds, range checks. Failures halt the pipeline.
- **score**: runs the scoring engine; serializes results to XCom
- **load**: upserts to PostgreSQL, records `PipelineRun` for observability
- **notify**: structured log (extensible to Slack/PagerDuty)

Each task has 2 retries with 2-minute delay. Pipeline runs are queryable via `/api/pipeline/runs`.

---

## API

| Endpoint                | Method | Description                                    |
|-------------------------|--------|------------------------------------------------|
| `/api/health`           | GET    | DB + Redis connectivity check                  |
| `/api/zones`            | GET    | List zones, filterable by decision/type/score  |
| `/api/zones/{id}`       | GET    | Single zone with full breakdown                |
| `/api/stats`            | GET    | Global aggregations + percentiles              |
| `/api/zones/rescore`    | POST   | Preview re-score with custom weights (no write)|
| `/api/pipeline/runs`    | GET    | Recent pipeline run history                    |

Full OpenAPI spec at `/docs`.

---

## Quickstart

```bash
git clone https://github.com/your-username/urban-intelligence
cd urban-intelligence
cp .env.example .env

# Generate seed data
python scripts/generate_data.py

# Start all services
docker compose up --build
```

Then:

| Service        | URL                          |
|----------------|------------------------------|
| Frontend       | http://localhost:5173        |
| API + Docs     | http://localhost:8000/docs   |
| Airflow UI     | http://localhost:8080        |

**Airflow credentials**: admin / admin

**First run — seed without Airflow:**
```bash
# Requires local PostgreSQL running or docker compose up db
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/urbanintel \
  python scripts/seed_db.py
```

**Run tests:**
```bash
cd urban-intelligence
pip install pytest pydantic
pytest tests/ -v
```

---

## Architecture Decision Records

### ADR-001: Pydantic for scoring config instead of YAML/JSON config files
**Decision**: scoring weights are defined as Pydantic models, not loaded from config files.
**Rationale**: Pydantic enforces types and sum-to-1 invariant at construction time. Config file approach would require runtime validation boilerplate. IDE autocomplete on weight fields is a developer experience benefit.
**Trade-off**: changing weights requires a Python change and redeploy. Acceptable for a system where weight changes should be intentional and code-reviewed.

### ADR-002: Synchronous Airflow tasks, not Celery for pipeline
**Decision**: pipeline runs as Airflow tasks, not Celery workers.
**Rationale**: Airflow provides scheduling, dependency management, retry logic, and observability out of the box. Celery would require implementing all of this manually. Scoring is CPU-bound but completes in <1s for 30 zones — async overhead is not justified.
**Trade-off**: Airflow has higher startup overhead. Acceptable for a daily batch pipeline.

### ADR-003: Redis TTL cache at API layer, not DB materialized views
**Decision**: cache API responses in Redis with 30-60s TTL.
**Rationale**: Stats queries involve multiple aggregations across all zones. A 30s TTL gives dashboard users near-real-time data without hitting the DB on every request. Materialized views would require a separate refresh mechanism.
**Trade-off**: cache invalidation is time-based, not event-based. A pipeline run completed at T+1s will not be reflected until cache expires.

### ADR-004: Score breakdown persisted to JSON column, not normalized tables
**Decision**: `breakdown` stored as JSON in PostgreSQL, not as separate `metric_scores` table.
**Rationale**: breakdown is read-only audit data, never queried individually. A normalized table would add a JOIN on every zone read with no query benefit.
**Trade-off**: breakdown is not individually queryable in SQL. Acceptable — the API layer handles filtering.

---

## Extending

**Add a new metric:**
1. Add field to `ZoneInput` in `scoring/engine.py`
2. Add normalization function
3. Add to `metrics` list in `score_zone`
4. Add weight to `ScoringWeights` (adjust others to maintain sum=1.0)
5. Add column to `Zone` model and migration

**Add a new data source:**
Replace the `ingest` task in the DAG with an API call, S3 read, or database query — the rest of the pipeline is source-agnostic.

**Scale to 10k+ zones:**
The current architecture handles it with index on `composite_score` + `decision`, Redis caching, and connection pooling (pool_size=10). Mapbox GL clusters markers client-side above zoom threshold.

---

## Limitations

- Scoring weights are currently static per config — no ML-based weight optimization
- Single-tenant, no auth layer (add OAuth2 for production)
- Mapbox token required for satellite map tiles (fallback to dark-v11 style)
- Zone data is synthetic — real deployment requires actual municipal data sources

---

## License

MIT
