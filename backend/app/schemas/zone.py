from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class ZoneResponse(BaseModel):
    zone_id:          str
    name:             str
    zone_type:        str
    lat:              float
    lon:              float
    composite_score:  float
    decision:         str
    confidence:       str
    flags:            list[str]
    breakdown:        list[dict[str, Any]]
    scoring_version:  str
    scored_at:        Optional[datetime] = None

    class Config:
        from_attributes = True


class ZoneListResponse(BaseModel):
    total:  int
    zones:  list[ZoneResponse]


class StatsResponse(BaseModel):
    total_zones:   int
    invest_count:  int
    hold_count:    int
    avoid_count:   int
    avg_score:     float
    score_p25:     float
    score_p75:     float
    flags_summary: dict[str, int]
    by_zone_type:  dict[str, dict[str, Any]]
    last_scored:   Optional[datetime] = None


class ScoreOverrideRequest(BaseModel):
    invest_threshold: float = Field(0.65, ge=0, le=1)
    hold_threshold:   float = Field(0.40, ge=0, le=1)
    weight_overrides: Optional[dict[str, float]] = None


class PipelineRunResponse(BaseModel):
    id:               int
    dag_id:           str
    run_id:           str
    status:           str
    zones_processed:  int
    zones_scored:     int
    started_at:       Optional[datetime] = None
    finished_at:      Optional[datetime] = None
    duration_sec:     Optional[float] = None

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    status:   str
    version:  str
    db:       str
    redis:    str
