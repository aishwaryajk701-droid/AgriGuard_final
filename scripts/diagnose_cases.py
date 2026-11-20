import sys
from pathlib import Path

backend_dir = Path("backend")
sys.path.insert(0, str(backend_dir))

from app.services.crop_recommender import CropRecommenderEngine

def test_case_07():
    print("=== Diagnosing HELD-OUT-07-GUJARAT-JUNAGADH ===")
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=7.9,
        nitrogen=140.0,
        flood_pct=0.0,
        ec_salinity=0.5,
        soil_condition="Medium black to shallow calcareous loam",
        season="Kharif",
        region_or_state="Junagadh, Gujarat"
    )
    print("Recommended crops:")
    for c in res["recommended_crops"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}")
    print("Crops to avoid:")
    for c in res["crops_to_avoid"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}")

def test_case_02():
    print("\n=== Diagnosing HELD-OUT-02-HARYANA-HAU ===")
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=18.0,
        soil_ph=8.1,
        nitrogen=130.0,
        flood_pct=0.0,
        ec_salinity=1.7,
        soil_condition="Light textured sandy loam",
        season="Rabi",
        region_or_state="Hisar, Haryana"
    )
    print("Recommended crops:")
    for c in res["recommended_crops"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}")
    print("Crops to avoid:")
    for c in res["crops_to_avoid"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}, reason={c.get('avoid_reason', c.get('reason'))}")

def test_case_09():
    print("\n=== Diagnosing HELD-OUT-09-UTTARAKHAND-PANTNAGAR ===")
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=26.0,
        soil_ph=7.1,
        nitrogen=260.0,
        flood_pct=0.0,
        ec_salinity=0.4,
        soil_condition="Fertile Tarai alluvial silt loam",
        season="Rabi",
        region_or_state="Pantnagar, Uttarakhand"
    )
    print("Recommended crops:")
    for c in res["recommended_crops"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}")

def test_case_10():
    print("\n=== Diagnosing HELD-OUT-10-KARNATAKA-BALLARI ===")
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=24.0,
        soil_ph=8.2,
        nitrogen=120.0,
        flood_pct=0.0,
        ec_salinity=1.1,
        soil_condition="Calcareous deep black Vertisol",
        season="Kharif",
        region_or_state="Ballari, Karnataka"
    )
    print("Recommended crops:")
    for c in res["recommended_crops"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}")
    print("Crops to avoid:")
    for c in res["crops_to_avoid"]:
        print(f"  {c['crop_name']}: score={c['suitability_score']}, reason={c.get('avoid_reason', c.get('reason'))}")

if __name__ == "__main__":
    test_case_02()
    test_case_07()
    test_case_09()
    test_case_10()
