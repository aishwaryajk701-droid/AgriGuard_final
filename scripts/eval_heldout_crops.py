import json
import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

backend_dir = Path("backend")
sys.path.insert(0, str(backend_dir))

from app.services.crop_recommender import CropRecommenderEngine

def evaluate_cases(cases_path):
    with open(cases_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    print(f"\nEvaluating {len(cases)} cases from {cases_path}...")
    top1_correct = 0
    top3_correct = 0
    unsafe_count = 0

    results = []

    for c in cases:
        cid = c["case_id"]
        target_crops = c["authoritative_recommended_crops"]
        discouraged_crops = c.get("authoritative_discouraged_crops", [])
        region_str = f"{c.get('district', '')}, {c.get('state', '')}".strip(", ")

        rec_res = CropRecommenderEngine.evaluate_recommendations(
            soil_moisture=c.get("soil_moisture"),
            soil_ph=c.get("soil_ph"),
            nitrogen=c.get("nitrogen", 150.0),
            flood_pct=c.get("flood_pct", 0.0),
            ec_salinity=c.get("ec_salinity", 0.4),
            soil_condition=c.get("soil_type") or c.get("soil_condition", "Loam"),
            available_nitrogen=c.get("nitrogen"),
            available_phosphorus=c.get("phosphorus"),
            available_potassium=c.get("potassium"),
            season=c.get("season"),
            region_or_state=region_str
        )

        recommended = [r["crop_name"] for r in rec_res.get("recommended_crops", [])]
        top1 = recommended[0] if recommended else None
        top3 = recommended[:3]

        is_top1 = top1 in target_crops if top1 else False
        is_top3 = any(t in target_crops for t in top3)
        has_unsafe = any(t in discouraged_crops for t in top3)

        if is_top1:
            top1_correct += 1
        if is_top3:
            top3_correct += 1
        if has_unsafe:
            unsafe_count += 1

        results.append({
            "case_id": cid,
            "region": region_str,
            "season": c.get("season"),
            "soil_type": c.get("soil_type"),
            "target_crops": target_crops,
            "predicted_top1": top1,
            "predicted_top3": top3,
            "top1_match": is_top1,
            "top3_hit": is_top3,
            "has_unsafe": has_unsafe,
            "discouraged_crops": discouraged_crops
        })

    top1_acc = (top1_correct / len(cases)) * 100
    top3_acc = (top3_correct / len(cases)) * 100
    unsafe_pct = (unsafe_count / len(cases)) * 100

    print("=" * 70)
    print(f"Top-1 Accuracy:  {top1_acc:.2f}% ({top1_correct}/{len(cases)})")
    print(f"Top-3 Hit Rate:  {top3_acc:.2f}% ({top3_correct}/{len(cases)})")
    print(f"Unsafe Rate:     {unsafe_pct:.2f}% ({unsafe_count}/{len(cases)})")
    print("=" * 70)
    print("\nDetailed Case Breakdowns:")
    for r in results:
        status = "[PASS]" if r["top1_match"] else ("[TOP3]" if r["top3_hit"] else "[FAIL]")
        unsafe_tag = " [UNSAFE!]" if r["has_unsafe"] else ""
        print(f"  {status}{unsafe_tag} {r['case_id']}:")
        print(f"      Target:     {r['target_crops']}")
        print(f"      Pred Top-1: {r['predicted_top1']}")
        print(f"      Pred Top-3: {r['predicted_top3']}")
        print(f"      Soil/Season:{r['soil_type']} | {r['season']}")

    return results

if __name__ == "__main__":
    p_heldout = "evidence_audit_20261018_124600/crop_recommender_validation_20261021_203000/new_crop_reference_cases_10heldout.json"
    evaluate_cases(p_heldout)

    print("\n" + "=" * 70)
    p_dev = "evidence_audit_20261018_124600/crop_recommender_validation_20261021_203000/new_crop_reference_cases_20dev.json"
    evaluate_cases(p_dev)
