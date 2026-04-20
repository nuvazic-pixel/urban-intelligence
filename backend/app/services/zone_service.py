"""
Zone Service
------------
Business logic layer between API routes and database.
Handles caching, pagination, and aggregations.
"""
import json
import statistics
from datetime import datetime, timezone
from typing import Optional
from collections import defaultdict, Counter

from sqlalchemy.orm import Session
from sqlalchemy import select, func, update

from app.models.zone import Zone, PipelineRun
from app.core.logging import logger


# ─────────────────────────────────────────────────────────────
# READ OPERATIONS
# ─────────────────────────────────────────────────────────────

def get_zones(
    db: Session,
    decision: Optional[str] = None,
    zone_type: Optional[str] = None,
    min_score: Optional[float] = None,
    limit: int = 500,
) -> list[Zone]:
    stmt = select(Zone).where(Zone.is_active == True)

    if decision:
        stmt = stmt.where(Zone.decision == decision.upper())
    if zone_type:
        stmt = stmt.where(Zone.zone_type == zone_type)
    if min_score is not None:
        stmt = stmt.where(Zone.composite_score >= min_score)

    stmt = stmt.order_by(Zone.composite_score.desc()).limit(limit)
    return list(db.execute(stmt).scalars().all())


def get_zone_by_id(db: Session, zone_id: str) -> Optional[Zone]:
    return db.get(Zone, zone_id)


def get_stats(db: Session) -> dict:
    zones = list(db.execute(select(Zone).where(Zone.is_active == True)).scalars().all())

    if not zones:
        return {
            "total_zones": 0, "invest_count": 0, "hold_count": 0,
            "avoid_count": 0, "avg_score": 0.0, "score_p25": 0.0,
            "score_p75": 0.0, "flags_summary": {}, "by_zone_type": {},
            "last_scored": None,
        }

    scores = [z.composite_score for z in zones if z.composite_score is not None]
    sorted_scores = sorted(scores)
    n = len(sorted_scores)

    def percentile(data, p):
        idx = int(len(data) * p / 100)
        return data[min(idx, len(data) - 1)]

    # Flag aggregation
    flag_counter: Counter = Counter()
    for z in zones:
        for flag in (z.flags or []):
            flag_counter[flag] += 1

    # By zone type
    by_type: dict = defaultdict(lambda: {"count": 0, "invest": 0, "avg_score": []})
    for z in zones:
        t = z.zone_type
        by_type[t]["count"] += 1
        by_type[t]["avg_score"].append(z.composite_score or 0)
        if z.decision == "INVEST":
            by_type[t]["invest"] += 1

    by_type_clean = {
        k: {
            "count": v["count"],
            "invest": v["invest"],
            "avg_score": round(statistics.mean(v["avg_score"]), 3),
        }
        for k, v in by_type.items()
    }

    last_scored = max(
        (z.scored_at for z in zones if z.scored_at),
        default=None
    )

    return {
        "total_zones":   len(zones),
        "invest_count":  sum(1 for z in zones if z.decision == "INVEST"),
        "hold_count":    sum(1 for z in zones if z.decision == "HOLD"),
        "avoid_count":   sum(1 for z in zones if z.decision == "AVOID"),
        "avg_score":     round(statistics.mean(scores), 3) if scores else 0.0,
        "score_p25":     round(percentile(sorted_scores, 25), 3),
        "score_p75":     round(percentile(sorted_scores, 75), 3),
        "flags_summary": dict(flag_counter.most_common(10)),
        "by_zone_type":  by_type_clean,
        "last_scored":   last_scored,
    }


# ─────────────────────────────────────────────────────────────
# WRITE OPERATIONS
# ─────────────────────────────────────────────────────────────

def upsert_zones(db: Session, scored_zones: list) -> int:
    """
    Upsert scored zones into the database.
    Uses merge pattern (delete + insert) per zone_id.
    """
    count = 0
    now = datetime.now(timezone.utc)

    for z in scored_zones:
        existing = db.get(Zone, z.zone_id)
        data = {
            "composite_score":  z.composite_score,
            "decision":         z.decision,
            "confidence":       z.confidence,
            "flags":            z.flags,
            "breakdown":        [m.model_dump() for m in z.breakdown],
            "scoring_version":  z.scoring_version,
            "scored_at":        now,
        }

        if existing:
            for k, v in data.items():
                setattr(existing, k, v)
        else:
            zone_row = Zone(
                zone_id=z.zone_id,
                name=z.name,
                zone_type=z.zone_type,
                lat=z.lat,
                lon=z.lon,
                **data,
            )
            db.add(zone_row)

        count += 1

    db.commit()
    logger.info("zones_upserted", count=count)
    return count


def get_pipeline_runs(db: Session, limit: int = 20) -> list[PipelineRun]:
    stmt = select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(limit)
    return list(db.execute(stmt).scalars().all())
