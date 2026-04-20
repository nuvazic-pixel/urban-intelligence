"""
Urban Zone Scoring Engine
--------------------------
Configurable, testable scoring system for infrastructure investment decisions.
Each metric is normalized, weighted, and combined into a composite score.
Weights are externally configurable — no magic numbers in logic.

Design decisions:
- Pydantic models for strict input validation
- Pure functions for easy unit testing
- Weights sum to 1.0 enforced at model level
- Penalty logic separated from scoring logic
- Decision thresholds configurable per use-case
"""

from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field, model_validator
import math


# ─────────────────────────────────────────────────────────────
# CONFIG — weights & thresholds (externally overridable)
# ─────────────────────────────────────────────────────────────

class ScoringWeights(BaseModel):
    """
    Defines the weight of each metric in the composite score.
    Weights must sum to 1.0.
    """
    population_density:      float = Field(0.20, ge=0, le=1)
    broadband_coverage:      float = Field(0.15, ge=0, le=1)
    road_quality_index:      float = Field(0.15, ge=0, le=1)
    public_transport_score:  float = Field(0.15, ge=0, le=1)
    avg_income_index:        float = Field(0.10, ge=0, le=1)
    utility_capacity:        float = Field(0.10, ge=0, le=1)
    building_age_score:      float = Field(0.05, ge=0, le=1)
    green_space_ratio:       float = Field(0.05, ge=0, le=1)
    # Penalty metrics (inverted — higher is worse)
    flood_risk:              float = Field(0.03, ge=0, le=1)
    noise_pollution:         float = Field(0.02, ge=0, le=1)

    @model_validator(mode='after')
    def weights_sum_to_one(self) -> 'ScoringWeights':
        total = sum([
            self.population_density, self.broadband_coverage,
            self.road_quality_index, self.public_transport_score,
            self.avg_income_index, self.utility_capacity,
            self.building_age_score, self.green_space_ratio,
            self.flood_risk, self.noise_pollution,
        ])
        if not math.isclose(total, 1.0, abs_tol=0.001):
            raise ValueError(f"Weights must sum to 1.0, got {total:.4f}")
        return self


class DecisionThresholds(BaseModel):
    invest:  float = Field(0.65, ge=0, le=1, description="Score >= invest → INVEST")
    hold:    float = Field(0.40, ge=0, le=1, description="Score >= hold → HOLD, else AVOID")


class ScoringConfig(BaseModel):
    weights:    ScoringWeights    = Field(default_factory=ScoringWeights)
    thresholds: DecisionThresholds = Field(default_factory=DecisionThresholds)
    version:    str = "1.0.0"


# ─────────────────────────────────────────────────────────────
# INPUT / OUTPUT MODELS
# ─────────────────────────────────────────────────────────────

class ZoneInput(BaseModel):
    zone_id:                str
    name:                   str
    zone_type:              str
    lat:                    float
    lon:                    float
    dist_to_center_km:      float
    population_density:     float   # people/km²
    broadband_coverage:     float   # 0-1
    road_quality_index:     float   # 0-1
    public_transport_score: float   # 0-1
    green_space_ratio:      float   # 0-1
    avg_income_index:       float   # 0-1
    building_age_score:     float   # 0-1 (1=newest)
    utility_capacity:       float   # 0-1
    flood_risk:             float   # 0-1
    noise_pollution:        float   # 0-1


class MetricBreakdown(BaseModel):
    metric:          str
    raw_value:       float
    normalized:      float
    weight:          float
    weighted_score:  float


class ZoneScore(BaseModel):
    zone_id:         str
    name:            str
    zone_type:       str
    lat:             float
    lon:             float
    composite_score: float
    decision:        str
    confidence:      str
    breakdown:       list[MetricBreakdown]
    flags:           list[str]
    scoring_version: str


# ─────────────────────────────────────────────────────────────
# NORMALIZERS — pure functions, easily testable
# ─────────────────────────────────────────────────────────────

def normalize_density(value: float, max_density: float = 2000.0) -> float:
    """Clip and normalize population density to 0-1."""
    return min(value / max_density, 1.0)


def normalize_linear(value: float) -> float:
    """Values already in 0-1 range — clamp for safety."""
    return max(0.0, min(1.0, value))


def invert(value: float) -> float:
    """Invert penalty metrics: high flood risk → low score contribution."""
    return 1.0 - normalize_linear(value)


# ─────────────────────────────────────────────────────────────
# CORE SCORING FUNCTION
# ─────────────────────────────────────────────────────────────

def score_zone(zone: ZoneInput, config: ScoringConfig) -> ZoneScore:
    """
    Compute composite infrastructure score for a single zone.

    Architecture note:
    - Each metric is normalized independently (different scales)
    - Penalty metrics are inverted before weighting
    - Composite score = weighted sum of normalized metrics
    - Decision is threshold-based, confidence from score distribution
    """
    w = config.weights
    t = config.thresholds

    # Normalize each metric
    metrics: list[tuple[str, float, float, float]] = [
        # (name, raw, normalized, weight)
        ("population_density",     zone.population_density,     normalize_density(zone.population_density), w.population_density),
        ("broadband_coverage",     zone.broadband_coverage,     normalize_linear(zone.broadband_coverage),  w.broadband_coverage),
        ("road_quality_index",     zone.road_quality_index,     normalize_linear(zone.road_quality_index),  w.road_quality_index),
        ("public_transport_score", zone.public_transport_score, normalize_linear(zone.public_transport_score), w.public_transport_score),
        ("avg_income_index",       zone.avg_income_index,       normalize_linear(zone.avg_income_index),    w.avg_income_index),
        ("utility_capacity",       zone.utility_capacity,       normalize_linear(zone.utility_capacity),    w.utility_capacity),
        ("building_age_score",     zone.building_age_score,     normalize_linear(zone.building_age_score),  w.building_age_score),
        ("green_space_ratio",      zone.green_space_ratio,      normalize_linear(zone.green_space_ratio),   w.green_space_ratio),
        # Penalty metrics — inverted
        ("flood_risk",             zone.flood_risk,             invert(zone.flood_risk),                    w.flood_risk),
        ("noise_pollution",        zone.noise_pollution,        invert(zone.noise_pollution),               w.noise_pollution),
    ]

    breakdown = [
        MetricBreakdown(
            metric=name,
            raw_value=round(raw, 4),
            normalized=round(norm, 4),
            weight=weight,
            weighted_score=round(norm * weight, 5),
        )
        for name, raw, norm, weight in metrics
    ]

    composite = round(sum(m.weighted_score for m in breakdown), 4)

    # Decision
    if composite >= t.invest:
        decision = "INVEST"
    elif composite >= t.hold:
        decision = "HOLD"
    else:
        decision = "AVOID"

    # Confidence: distance from nearest threshold boundary
    boundaries = sorted([t.invest, t.hold, 0.0, 1.0])
    min_dist = min(abs(composite - b) for b in [t.invest, t.hold])
    if min_dist >= 0.15:
        confidence = "HIGH"
    elif min_dist >= 0.07:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    # Flags — surface anomalies
    flags: list[str] = []
    if zone.flood_risk > 0.30:
        flags.append("HIGH_FLOOD_RISK")
    if zone.broadband_coverage < 0.65:
        flags.append("POOR_CONNECTIVITY")
    if zone.public_transport_score < 0.30:
        flags.append("TRANSPORT_UNDERSERVED")
    if zone.population_density > 1500:
        flags.append("HIGH_DENSITY")
    if zone.building_age_score < 0.40:
        flags.append("AGING_INFRASTRUCTURE")
    if zone.utility_capacity < 0.55:
        flags.append("UTILITY_CONSTRAINED")

    return ZoneScore(
        zone_id=zone.zone_id,
        name=zone.name,
        zone_type=zone.zone_type,
        lat=zone.lat,
        lon=zone.lon,
        composite_score=composite,
        decision=decision,
        confidence=confidence,
        breakdown=breakdown,
        flags=flags,
        scoring_version=config.version,
    )


def score_zones(zones: list[dict[str, Any]], config: ScoringConfig | None = None) -> list[ZoneScore]:
    """Batch scoring entry point."""
    if config is None:
        config = ScoringConfig()
    return [score_zone(ZoneInput(**z), config) for z in zones]


# ─────────────────────────────────────────────────────────────
# DEFAULT CONFIG SINGLETON
# ─────────────────────────────────────────────────────────────
DEFAULT_CONFIG = ScoringConfig()
