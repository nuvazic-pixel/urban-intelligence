from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
import redis as redis_client
import json

from app.db.database import get_db
from app.core.config import get_settings
from app.schemas.zone import (
    ZoneResponse, ZoneListResponse, StatsResponse,
    PipelineRunResponse, HealthResponse, ScoreOverrideRequest,
)
from app.services import zone_service
from app.core.logging import logger

router = APIRouter()
settings = get_settings()


def get_redis():
    return redis_client.from_url(settings.redis_url, decode_responses=True)


# ── Health ────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)):
    db_ok = "ok"
    redis_ok = "ok"
    try:
        db.execute(__import__('sqlalchemy').text("SELECT 1"))
    except Exception:
        db_ok = "error"
    try:
        r = get_redis()
        r.ping()
    except Exception:
        redis_ok = "error"

    return HealthResponse(
        status="ok" if db_ok == "ok" else "degraded",
        version=settings.app_version,
        db=db_ok,
        redis=redis_ok,
    )


# ── Zones ─────────────────────────────────────────────────────

@router.get("/zones", response_model=ZoneListResponse)
def list_zones(
    decision:  Optional[str]   = Query(None, description="INVEST | HOLD | AVOID"),
    zone_type: Optional[str]   = Query(None),
    min_score: Optional[float] = Query(None, ge=0, le=1),
    limit:     int             = Query(500, le=1000),
    db: Session = Depends(get_db),
):
    # Cache key
    cache_key = f"zones:{decision}:{zone_type}:{min_score}:{limit}"
    try:
        r = get_redis()
        cached = r.get(cache_key)
        if cached:
            data = json.loads(cached)
            return ZoneListResponse(**data)
    except Exception:
        pass  # Redis unavailable — continue without cache

    zones = zone_service.get_zones(db, decision=decision, zone_type=zone_type,
                                    min_score=min_score, limit=limit)
    result = ZoneListResponse(
        total=len(zones),
        zones=[ZoneResponse.model_validate(z) for z in zones]
    )

    try:
        r.setex(cache_key, 60, result.model_dump_json())
    except Exception:
        pass

    return result


@router.get("/zones/{zone_id}", response_model=ZoneResponse)
def get_zone(zone_id: str, db: Session = Depends(get_db)):
    zone = zone_service.get_zone_by_id(db, zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail=f"Zone {zone_id} not found")
    return ZoneResponse.model_validate(zone)


# ── Stats ─────────────────────────────────────────────────────

@router.get("/stats", response_model=StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    cache_key = "stats:global"
    try:
        r = get_redis()
        cached = r.get(cache_key)
        if cached:
            return StatsResponse(**json.loads(cached))
    except Exception:
        pass

    stats = zone_service.get_stats(db)
    result = StatsResponse(**stats)

    try:
        r.setex(cache_key, 30, result.model_dump_json())
    except Exception:
        pass

    return result


# ── Pipeline runs ─────────────────────────────────────────────

@router.get("/pipeline/runs", response_model=list[PipelineRunResponse])
def get_pipeline_runs(db: Session = Depends(get_db)):
    runs = zone_service.get_pipeline_runs(db)
    return [PipelineRunResponse.model_validate(r) for r in runs]


# ── Re-score with custom weights (advanced) ───────────────────

@router.post("/zones/rescore")
def rescore_zones(
    payload: ScoreOverrideRequest,
    db: Session = Depends(get_db),
):
    """
    Re-score all zones with custom thresholds/weights.
    Returns updated scores without persisting (preview mode).
    """
    import json as _json
    from sqlalchemy import select
    from app.models.zone import Zone
    from app.scoring.engine import (
        ScoringConfig, DecisionThresholds, ScoringWeights,
        ZoneInput, score_zone,
    )

    zones_raw = db.execute(select(Zone).where(Zone.is_active == True)).scalars().all()

    weight_kwargs = {}
    if payload.weight_overrides:
        weight_kwargs = payload.weight_overrides

    try:
        weights = ScoringWeights(**weight_kwargs) if weight_kwargs else ScoringWeights()
        config = ScoringConfig(
            weights=weights,
            thresholds=DecisionThresholds(
                invest=payload.invest_threshold,
                hold=payload.hold_threshold,
            )
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    results = []
    for z in zones_raw:
        zone_dict = {
            "zone_id": z.zone_id, "name": z.name, "zone_type": z.zone_type,
            "lat": z.lat, "lon": z.lon, "dist_to_center_km": z.dist_to_center_km or 0,
            "population_density": z.population_density or 0,
            "broadband_coverage": z.broadband_coverage or 0,
            "road_quality_index": z.road_quality_index or 0,
            "public_transport_score": z.public_transport_score or 0,
            "green_space_ratio": z.green_space_ratio or 0,
            "avg_income_index": z.avg_income_index or 0,
            "building_age_score": z.building_age_score or 0,
            "utility_capacity": z.utility_capacity or 0,
            "flood_risk": z.flood_risk or 0,
            "noise_pollution": z.noise_pollution or 0,
        }
        scored = score_zone(ZoneInput(**zone_dict), config)
        results.append({
            "zone_id": scored.zone_id,
            "name": scored.name,
            "composite_score": scored.composite_score,
            "decision": scored.decision,
            "confidence": scored.confidence,
            "flags": scored.flags,
        })

    return {"preview": True, "config": payload.model_dump(), "zones": results}
