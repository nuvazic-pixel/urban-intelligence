"""
Seed script — loads and scores zones directly into PostgreSQL.
Use this for first-run setup or local dev without Airflow.

Usage:
    python scripts/seed_db.py
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from datetime import datetime, timezone
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/urbanintel"
)

engine = create_engine(DB_URL, pool_pre_ping=True)
Session = sessionmaker(bind=engine)

from app.db.database import Base
from app.models.zone import Zone, PipelineRun
from app.scoring.engine import score_zones, ScoringConfig, ZoneInput

Base.metadata.create_all(bind=engine)

db = Session()

try:
    db.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
    db.commit()
except Exception:
    db.rollback()

data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'zones.json')
with open(data_path) as f:
    raw_zones = json.load(f)

config = ScoringConfig()
scored = score_zones(raw_zones, config)
raw_map = {z["zone_id"]: z for z in raw_zones}
now = datetime.now(timezone.utc)

count = 0
for z in scored:
    raw = raw_map[z.zone_id]
    existing = db.get(Zone, z.zone_id)

    fields = dict(
        name=z.name, zone_type=z.zone_type, lat=z.lat, lon=z.lon,
        dist_to_center_km=raw.get("dist_to_center_km"),
        population_density=raw.get("population_density"),
        broadband_coverage=raw.get("broadband_coverage"),
        road_quality_index=raw.get("road_quality_index"),
        public_transport_score=raw.get("public_transport_score"),
        green_space_ratio=raw.get("green_space_ratio"),
        avg_income_index=raw.get("avg_income_index"),
        building_age_score=raw.get("building_age_score"),
        utility_capacity=raw.get("utility_capacity"),
        flood_risk=raw.get("flood_risk"),
        noise_pollution=raw.get("noise_pollution"),
        composite_score=z.composite_score,
        decision=z.decision,
        confidence=z.confidence,
        flags=z.flags,
        breakdown=[m.model_dump() for m in z.breakdown],
        scoring_version=z.scoring_version,
        scored_at=now,
    )

    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
    else:
        db.add(Zone(zone_id=z.zone_id, **fields))
    count += 1

db.commit()
print(f"✓ Seeded {count} zones")

invest = sum(1 for z in scored if z.decision == "INVEST")
hold   = sum(1 for z in scored if z.decision == "HOLD")
avoid  = sum(1 for z in scored if z.decision == "AVOID")
avg    = round(sum(z.composite_score for z in scored) / len(scored), 3)

print(f"  INVEST: {invest}  HOLD: {hold}  AVOID: {avoid}")
print(f"  Avg score: {avg}")
db.close()
