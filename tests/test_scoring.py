"""
Unit tests for the scoring engine.
Run with: pytest tests/test_scoring.py -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import pytest
import math
from app.scoring.engine import (
    ScoringWeights, ScoringConfig, DecisionThresholds,
    ZoneInput, score_zone, score_zones,
    normalize_density, normalize_linear, invert,
)


# ── Fixtures ──────────────────────────────────────────────────

def make_zone(**overrides) -> dict:
    base = {
        "zone_id": "TEST_001",
        "name": "Test Zone",
        "zone_type": "residential",
        "lat": 48.05,
        "lon": 10.87,
        "dist_to_center_km": 1.0,
        "population_density": 800,
        "broadband_coverage": 0.85,
        "road_quality_index": 0.80,
        "public_transport_score": 0.70,
        "green_space_ratio": 0.25,
        "avg_income_index": 0.70,
        "building_age_score": 0.65,
        "utility_capacity": 0.80,
        "flood_risk": 0.10,
        "noise_pollution": 0.15,
    }
    base.update(overrides)
    return base


# ── Normalizer tests ───────────────────────────────────────────

class TestNormalizers:
    def test_density_clamps_at_1(self):
        assert normalize_density(9999) == 1.0

    def test_density_zero(self):
        assert normalize_density(0) == 0.0

    def test_density_midpoint(self):
        assert normalize_density(1000, max_density=2000) == pytest.approx(0.5)

    def test_linear_clamp_high(self):
        assert normalize_linear(1.5) == 1.0

    def test_linear_clamp_low(self):
        assert normalize_linear(-0.5) == 0.0

    def test_invert_zero_risk(self):
        assert invert(0.0) == 1.0

    def test_invert_full_risk(self):
        assert invert(1.0) == 0.0

    def test_invert_midpoint(self):
        assert invert(0.5) == pytest.approx(0.5)


# ── Weight validation tests ────────────────────────────────────

class TestScoringWeights:
    def test_default_weights_sum_to_one(self):
        w = ScoringWeights()
        total = sum([
            w.population_density, w.broadband_coverage, w.road_quality_index,
            w.public_transport_score, w.avg_income_index, w.utility_capacity,
            w.building_age_score, w.green_space_ratio, w.flood_risk, w.noise_pollution,
        ])
        assert math.isclose(total, 1.0, abs_tol=0.001)

    def test_invalid_weights_raise(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ScoringWeights(population_density=0.9)  # sum >> 1.0


# ── Scoring logic tests ────────────────────────────────────────

class TestScoreZone:
    def test_score_in_range(self):
        result = score_zone(ZoneInput(**make_zone()), ScoringConfig())
        assert 0.0 <= result.composite_score <= 1.0

    def test_perfect_zone_is_invest(self):
        perfect = make_zone(
            broadband_coverage=1.0, road_quality_index=1.0,
            public_transport_score=1.0, avg_income_index=1.0,
            utility_capacity=1.0, building_age_score=1.0,
            flood_risk=0.0, noise_pollution=0.0,
            population_density=1800,
        )
        result = score_zone(ZoneInput(**perfect), ScoringConfig())
        assert result.decision == "INVEST"

    def test_poor_zone_is_avoid(self):
        poor = make_zone(
            broadband_coverage=0.2, road_quality_index=0.2,
            public_transport_score=0.1, avg_income_index=0.2,
            utility_capacity=0.2, building_age_score=0.2,
            flood_risk=0.8, noise_pollution=0.8,
            population_density=50,
        )
        result = score_zone(ZoneInput(**poor), ScoringConfig())
        assert result.decision == "AVOID"

    def test_flood_risk_flag(self):
        zone = make_zone(flood_risk=0.35)
        result = score_zone(ZoneInput(**zone), ScoringConfig())
        assert "HIGH_FLOOD_RISK" in result.flags

    def test_poor_connectivity_flag(self):
        zone = make_zone(broadband_coverage=0.50)
        result = score_zone(ZoneInput(**zone), ScoringConfig())
        assert "POOR_CONNECTIVITY" in result.flags

    def test_breakdown_weights_sum_to_composite(self):
        result = score_zone(ZoneInput(**make_zone()), ScoringConfig())
        breakdown_sum = sum(m.weighted_score for m in result.breakdown)
        assert math.isclose(breakdown_sum, result.composite_score, abs_tol=0.0001)

    def test_custom_thresholds(self):
        config = ScoringConfig(thresholds=DecisionThresholds(invest=0.90, hold=0.80))
        result = score_zone(ZoneInput(**make_zone()), config)
        # With very high thresholds, a normal zone should AVOID
        assert result.decision in ["AVOID", "HOLD"]

    def test_scoring_version_propagated(self):
        config = ScoringConfig(version="2.0.0")
        result = score_zone(ZoneInput(**make_zone()), config)
        assert result.scoring_version == "2.0.0"


# ── Batch scoring tests ────────────────────────────────────────

class TestBatchScoring:
    def test_batch_returns_all(self):
        zones = [make_zone(zone_id=f"Z_{i}") for i in range(10)]
        results = score_zones(zones)
        assert len(results) == 10

    def test_batch_uses_default_config(self):
        zones = [make_zone()]
        results = score_zones(zones)
        assert results[0].scoring_version == "1.0.0"
