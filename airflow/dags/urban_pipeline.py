"""
Urban Intelligence Pipeline DAG
---------------------------------
Orchestrates the full data pipeline:
  1. ingest    — load raw zone data from source
  2. validate  — schema + quality checks
  3. score     — run scoring engine over all zones
  4. load      — upsert results to PostgreSQL
  5. notify    — log pipeline run summary

Design decisions:
- Each task is atomic and idempotent
- Failures in validate stop the pipeline (data quality gate)
- Pipeline run is tracked in the database for observability
- XCom used for lightweight data passing between tasks
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

# Add backend to path so we can import scoring engine
BACKEND_PATH = os.environ.get("BACKEND_PATH", "/opt/airflow/backend")
sys.path.insert(0, BACKEND_PATH)

DATA_PATH = os.environ.get("DATA_PATH", "/opt/airflow/data/zones.json")

DEFAULT_ARGS = {
    "owner":            "data-engineering",
    "depends_on_past":  False,
    "retries":          2,
    "retry_delay":      timedelta(minutes=2),
    "email_on_failure": False,
}


# ─────────────────────────────────────────────────────────────
# TASK 1 — INGEST
# ─────────────────────────────────────────────────────────────
def ingest(**context) -> dict:
    """Load raw zone data from JSON source. In production: API / S3 / database."""
    import structlog
    log = structlog.get_logger()

    run_id = f"run_{uuid.uuid4().hex[:8]}_{context['ds_nodash']}"
    context["task_instance"].xcom_push(key="run_id", value=run_id)

    with open(DATA_PATH) as f:
        zones = json.load(f)

    log.info("ingest_complete", zones=len(zones), run_id=run_id)
    return {"zones": zones, "count": len(zones), "run_id": run_id}


# ─────────────────────────────────────────────────────────────
# TASK 2 — VALIDATE
# ─────────────────────────────────────────────────────────────
def validate(**context) -> dict:
    """
    Data quality gate.
    Checks required fields, value ranges, and anomalies.
    Raises ValueError on critical failures to halt pipeline.
    """
    import structlog
    log = structlog.get_logger()

    ti = context["task_instance"]
    data = ti.xcom_pull(task_ids="ingest")
    zones = data["zones"]

    REQUIRED_FIELDS = [
        "zone_id", "name", "zone_type", "lat", "lon",
        "population_density", "broadband_coverage", "road_quality_index",
        "public_transport_score", "flood_risk",
    ]
    FLOAT_RANGE_FIELDS = [
        "broadband_coverage", "road_quality_index", "public_transport_score",
        "green_space_ratio", "avg_income_index", "building_age_score",
        "utility_capacity", "flood_risk", "noise_pollution",
    ]

    errors = []
    warnings = []

    for i, zone in enumerate(zones):
        # Required field check
        missing = [f for f in REQUIRED_FIELDS if f not in zone or zone[f] is None]
        if missing:
            errors.append(f"Zone {i}: missing fields {missing}")

        # Range check (0-1 floats)
        for field in FLOAT_RANGE_FIELDS:
            val = zone.get(field, 0)
            if not (0.0 <= val <= 1.2):  # 1.2 tolerance for transport score
                warnings.append(f"Zone {zone.get('zone_id', i)}: {field}={val} out of range")

        # Coordinate check (Bavaria rough bounds)
        lat = zone.get("lat", 0)
        lon = zone.get("lon", 0)
        if not (47.2 <= lat <= 50.6 and 8.9 <= lon <= 13.9):
            warnings.append(f"Zone {zone.get('zone_id', i)}: coordinates ({lat},{lon}) outside Bavaria")

    if errors:
        log.error("validation_failed", errors=errors)
        raise ValueError(f"Validation failed with {len(errors)} critical errors: {errors[:3]}")

    log.info("validation_passed",
             zones=len(zones), errors=len(errors), warnings=len(warnings))

    return {"valid": True, "warnings": warnings, "zones_validated": len(zones)}


# ─────────────────────────────────────────────────────────────
# TASK 3 — SCORE
# ─────────────────────────────────────────────────────────────
def score(**context) -> dict:
    """Run scoring engine over all validated zones."""
    import structlog
    log = structlog.get_logger()

    ti = context["task_instance"]
    data = ti.xcom_pull(task_ids="ingest")
    zones = data["zones"]

    from app.scoring.engine import score_zones, ScoringConfig
    config = ScoringConfig()
    scored = score_zones(zones, config)

    decision_counts = {
        "INVEST": sum(1 for z in scored if z.decision == "INVEST"),
        "HOLD":   sum(1 for z in scored if z.decision == "HOLD"),
        "AVOID":  sum(1 for z in scored if z.decision == "AVOID"),
    }
    avg_score = round(sum(z.composite_score for z in scored) / len(scored), 4)

    log.info("scoring_complete",
             total=len(scored),
             decisions=decision_counts,
             avg_score=avg_score,
             version=config.version)

    # Serialize for XCom (Pydantic models → dicts)
    return {
        "scored_zones": [z.model_dump() for z in scored],
        "summary":      {"decisions": decision_counts, "avg_score": avg_score},
    }


# ─────────────────────────────────────────────────────────────
# TASK 4 — LOAD
# ─────────────────────────────────────────────────────────────
def load(**context) -> dict:
    """Upsert scored zones to PostgreSQL and record pipeline run."""
    import structlog
    from datetime import datetime, timezone
    log = structlog.get_logger()

    ti = context["task_instance"]
    score_data   = ti.xcom_pull(task_ids="score")
    ingest_data  = ti.xcom_pull(task_ids="ingest")
    run_id       = ti.xcom_pull(task_ids="ingest", key="run_id")

    import os
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:postgres@db:5432/urbanintel"
    )
    engine_ = create_engine(db_url, pool_pre_ping=True)
    Session_ = sessionmaker(bind=engine_)

    from app.db.database import Base
    from app.models.zone import Zone, PipelineRun
    from app.scoring.engine import ZoneScore

    Base.metadata.create_all(bind=engine_)

    db = Session_()
    started = datetime.now(timezone.utc)
    run_row = PipelineRun(
        dag_id="urban_intelligence_pipeline",
        run_id=run_id,
        status="running",
        zones_processed=ingest_data["count"],
    )
    db.add(run_row)
    db.commit()

    try:
        scored_zones = [ZoneScore(**z) for z in score_data["scored_zones"]]
        raw_zones = {z["zone_id"]: z for z in ingest_data["zones"]}
        now = datetime.now(timezone.utc)
        count = 0

        for z in scored_zones:
            raw = raw_zones.get(z.zone_id, {})
            existing = db.get(Zone, z.zone_id)

            metric_fields = {
                "population_density": raw.get("population_density"),
                "broadband_coverage": raw.get("broadband_coverage"),
                "road_quality_index": raw.get("road_quality_index"),
                "public_transport_score": raw.get("public_transport_score"),
                "green_space_ratio": raw.get("green_space_ratio"),
                "avg_income_index": raw.get("avg_income_index"),
                "building_age_score": raw.get("building_age_score"),
                "utility_capacity": raw.get("utility_capacity"),
                "flood_risk": raw.get("flood_risk"),
                "noise_pollution": raw.get("noise_pollution"),
                "dist_to_center_km": raw.get("dist_to_center_km"),
            }

            score_fields = {
                "composite_score": z.composite_score,
                "decision":        z.decision,
                "confidence":      z.confidence,
                "flags":           z.flags,
                "breakdown":       [m.model_dump() for m in z.breakdown],
                "scoring_version": z.scoring_version,
                "scored_at":       now,
            }

            if existing:
                for k, v in {**metric_fields, **score_fields}.items():
                    setattr(existing, k, v)
            else:
                db.add(Zone(
                    zone_id=z.zone_id, name=z.name,
                    zone_type=z.zone_type, lat=z.lat, lon=z.lon,
                    **metric_fields, **score_fields,
                ))
            count += 1

        finished = datetime.now(timezone.utc)
        run_row.status = "success"
        run_row.zones_scored = count
        run_row.finished_at = finished
        run_row.duration_sec = (finished - started).total_seconds()
        db.commit()
        log.info("load_complete", zones=count, run_id=run_id)
        return {"loaded": count, "run_id": run_id}

    except Exception as e:
        run_row.status = "failed"
        run_row.errors = [str(e)]
        db.commit()
        raise
    finally:
        db.close()


# ─────────────────────────────────────────────────────────────
# TASK 5 — NOTIFY
# ─────────────────────────────────────────────────────────────
def notify(**context) -> None:
    """Log pipeline summary. In production: Slack / email / PagerDuty."""
    import structlog
    log = structlog.get_logger()

    ti = context["task_instance"]
    score_data = ti.xcom_pull(task_ids="score")
    load_data  = ti.xcom_pull(task_ids="load")

    log.info(
        "pipeline_complete",
        run_id=load_data.get("run_id"),
        zones_loaded=load_data.get("loaded"),
        decisions=score_data["summary"]["decisions"],
        avg_score=score_data["summary"]["avg_score"],
    )


# ─────────────────────────────────────────────────────────────
# DAG DEFINITION
# ─────────────────────────────────────────────────────────────
with DAG(
    dag_id="urban_intelligence_pipeline",
    default_args=DEFAULT_ARGS,
    description="Urban zone ingestion, validation, scoring, and load pipeline",
    schedule_interval="0 6 * * *",   # Daily at 06:00
    start_date=days_ago(1),
    catchup=False,
    tags=["urban", "infrastructure", "scoring"],
    doc_md=__doc__,
) as dag:

    t_ingest   = PythonOperator(task_id="ingest",   python_callable=ingest)
    t_validate = PythonOperator(task_id="validate", python_callable=validate)
    t_score    = PythonOperator(task_id="score",    python_callable=score)
    t_load     = PythonOperator(task_id="load",     python_callable=load)
    t_notify   = PythonOperator(task_id="notify",   python_callable=notify)

    t_ingest >> t_validate >> t_score >> t_load >> t_notify
