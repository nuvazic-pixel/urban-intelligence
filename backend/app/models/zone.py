from sqlalchemy import Column, String, Float, Integer, JSON, DateTime, Text, Boolean, func
from sqlalchemy.dialects.postgresql import ARRAY
from app.db.database import Base


class Zone(Base):
    __tablename__ = "zones"

    zone_id          = Column(String, primary_key=True)
    name             = Column(String, nullable=False)
    zone_type        = Column(String, nullable=False)
    lat              = Column(Float, nullable=False)
    lon              = Column(Float, nullable=False)
    dist_to_center_km = Column(Float)

    # Raw metrics
    population_density      = Column(Float)
    broadband_coverage      = Column(Float)
    road_quality_index      = Column(Float)
    public_transport_score  = Column(Float)
    green_space_ratio       = Column(Float)
    avg_income_index        = Column(Float)
    building_age_score      = Column(Float)
    utility_capacity        = Column(Float)
    flood_risk              = Column(Float)
    noise_pollution         = Column(Float)

    # Computed scores
    composite_score  = Column(Float)
    decision         = Column(String)
    confidence       = Column(String)
    flags            = Column(JSON)
    breakdown        = Column(JSON)
    scoring_version  = Column(String)

    # Metadata
    ingested_at  = Column(DateTime(timezone=True), server_default=func.now())
    scored_at    = Column(DateTime(timezone=True))
    is_active    = Column(Boolean, default=True)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    dag_id       = Column(String, nullable=False)
    run_id       = Column(String, nullable=False, unique=True)
    status       = Column(String, default="running")
    zones_processed = Column(Integer, default=0)
    zones_scored    = Column(Integer, default=0)
    errors       = Column(JSON, default=list)
    started_at   = Column(DateTime(timezone=True), server_default=func.now())
    finished_at  = Column(DateTime(timezone=True))
    duration_sec = Column(Float)
    metadata_    = Column("metadata", JSON, default=dict)
