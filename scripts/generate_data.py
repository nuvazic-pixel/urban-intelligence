"""
Generate realistic urban zone data for Landsberg am Lech and surroundings.
Produces zones with infrastructure metrics used by the scoring engine.
"""
import json
import os
import random
import math

random.seed(42)

# Landsberg am Lech center + surrounding area
CENTER_LAT = 48.0500
CENTER_LON = 10.8667
RADIUS_KM = 12

ZONE_NAMES = [
    "Altstadt", "Kaufering Nord", "Kaufering Süd", "Landsberg West",
    "Landsberg Ost", "Pitzling", "Ellighofen", "Reisch", "Epfenhausen",
    "Hurlach", "Obermühlhausen", "Scheuring", "Eresing", "Greifenberg",
    "Fuchstal", "Denklingen", "Igling", "Entraching", "Penzing", "Stoffen",
    "Weil", "Untermühlhausen", "Pflugdorf", "Stadl", "Holzhausen",
    "Erpfting", "Pürgen", "Lengenfeld", "Geltendorf", "Moorenweis"
]

ZONE_TYPES = ["residential", "commercial", "industrial", "mixed", "agricultural"]


def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def rand_point_in_radius(center_lat, center_lon, radius_km):
    r = radius_km / 111.0
    angle = random.uniform(0, 2 * math.pi)
    dist = random.uniform(0, r)
    lat = center_lat + dist * math.cos(angle)
    lon = center_lon + dist * math.sin(angle) / math.cos(math.radians(center_lat))
    return round(lat, 6), round(lon, 6)


zones = []
for i, name in enumerate(ZONE_NAMES):
    lat, lon = rand_point_in_radius(CENTER_LAT, CENTER_LON, RADIUS_KM)
    dist_to_center = haversine(CENTER_LAT, CENTER_LON, lat, lon)
    zone_type = random.choices(
        ZONE_TYPES,
        weights=[0.35, 0.25, 0.15, 0.15, 0.10]
    )[0]

    # Infrastructure metrics (realistic distributions)
    population_density = max(50, int(random.gauss(
        800 if zone_type in ["residential", "mixed"] else 200, 300
    )))
    broadband_coverage = round(random.uniform(
        0.55 if dist_to_center > 8 else 0.75, 1.0
    ), 3)
    road_quality_index = round(random.uniform(0.4, 1.0), 3)
    public_transport_score = round(max(0.1, random.gauss(
        0.7 if dist_to_center < 4 else 0.35, 0.2
    )), 3)
    green_space_ratio = round(random.uniform(
        0.05 if zone_type == "commercial" else 0.15, 0.6
    ), 3)
    avg_income_index = round(random.uniform(0.45, 0.95), 3)
    building_age_score = round(random.uniform(0.3, 1.0), 3)  # 1.0 = newest
    utility_capacity = round(random.uniform(0.5, 1.0), 3)
    flood_risk = round(random.uniform(0.0, 0.4), 3)
    noise_pollution = round(random.uniform(
        0.5 if zone_type == "industrial" else 0.1, 0.8
    ), 3)

    zones.append({
        "zone_id": f"ZONE_{i+1:03d}",
        "name": name,
        "zone_type": zone_type,
        "lat": lat,
        "lon": lon,
        "dist_to_center_km": round(dist_to_center, 2),
        "population_density": population_density,
        "broadband_coverage": broadband_coverage,
        "road_quality_index": road_quality_index,
        "public_transport_score": public_transport_score,
        "green_space_ratio": green_space_ratio,
        "avg_income_index": avg_income_index,
        "building_age_score": building_age_score,
        "utility_capacity": utility_capacity,
        "flood_risk": flood_risk,
        "noise_pollution": noise_pollution,
    })

output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'zones.json')
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, "w") as f:
    json.dump(zones, f, indent=2)

print(f"Generated {len(zones)} zones")
print(f"Sample: {zones[0]}")
