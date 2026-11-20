"""
Command-Line Utility for Soil Record Comparison.
Compares genuine empirical reference records (Soil Health Cards or portable sensors)
against AgriGuard ISRIC SoilGrids predictions while enforcing strict comparability rules.
"""
import sys
import os
import argparse
import json

# Ensure backend root is on sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.soil_comparator import SoilRecordComparator
from app.services.soil_service import SoilService

def main():
    parser = argparse.ArgumentParser(description="AgriGuard Soil Ground-Truth Record Comparison Utility")
    parser.add_argument(
        "--csv",
        type=str,
        default=os.path.join(backend_dir, "reference_data", "soil_health_card_template.csv"),
        help="Path to CSV containing reference soil records"
    )
    parser.add_argument("--lat", type=float, default=None, help="Field latitude for AgriGuard soil query")
    parser.add_argument("--lon", type=float, default=None, help="Field longitude for AgriGuard soil query")
    parser.add_argument("--json", action="store_true", help="Output comparison results in JSON format")

    args = parser.parse_args()

    records, has_genuine = SoilRecordComparator.load_reference_records(args.csv)

    if not has_genuine or len(records) == 0:
        report = {
            "status": "UNPERFORMED",
            "genuine_reference_count": 0,
            "message": (
                f"No genuine in-situ reference measurements found in '{args.csv}'. "
                "Template is provided at 'backend/reference_data/soil_health_card_template.csv'. "
                "Comparison was intentionally unperformed to prevent fabricating artificial accuracy metrics."
            ),
            "csv_path": args.csv
        }
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print("\n================================================================================")
            print(" AgriGuard Soil Reference Record Comparison Utility")
            print("================================================================================")
            print(report["message"])
            print("================================================================================\n")
        return 0

    # Determine coordinate for query
    lat = args.lat
    lon = args.lon
    if lat is None or lon is None:
        # Try to extract from first record
        try:
            lat = float(records[0].get("latitude", 26.8467))
            lon = float(records[0].get("longitude", 80.9462))
        except (ValueError, TypeError):
            lat, lon = 26.8467, 80.9462

    print(f"Querying AgriGuard soil telemetry for ({lat}, {lon})...")
    soil_res = SoilService.analyze_soil_after_flood(lat, lon, flood_percentage=0.0)

    summary = SoilRecordComparator.compare_records(soil_res, records)

    if args.json:
        print(json.dumps(summary, indent=2))
        return 0

    print("\n================================================================================")
    print(f" AgriGuard Soil Comparison Report: {len(records)} Reference Records Evaluated")
    print(f" Coordinate: ({lat}, {lon})")
    print("================================================================================")
    print(f"{'Parameter':<18} | {'Reference':<14} | {'AgriGuard':<16} | {'Status':<16} | {'Diff':<10}")
    print("-" * 80)

    for item in summary.get("comparisons", []):
        param = item.get("parameter", "Unknown")[:18]
        ref_v = f"{item.get('reference_value')} {item.get('reference_unit', '')}"[:14]
        agy_v = f"{item.get('agriguard_value')} {item.get('agriguard_unit', '')}"[:16]
        status = item.get("comparability_status", "")[:16]
        diff = f"{item.get('absolute_difference')}" if item.get("absolute_difference") is not None else "N/A"
        print(f"{param:<18} | {ref_v:<14} | {agy_v:<16} | {status:<16} | {diff:<10}")
        notes = item.get("scientific_notes", "")
        if notes:
            print(f"  Note: {notes}")
        print("-" * 80)

    print(f"Summary: {summary.get('valid_comparisons_count')} valid comparisons, {summary.get('incomparable_count')} incomparable / screening proxy only.")
    print("================================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
