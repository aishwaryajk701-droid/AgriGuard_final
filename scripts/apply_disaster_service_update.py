"""
Script to apply multi-hazard radar monitoring enhancements to disaster_service.py and disaster.py
"""
import re

# 1. Update backend/app/routers/disaster.py
with open("backend/app/routers/disaster.py", "r", encoding="utf-8") as f:
    router_code = f.read()

old_list_disasters = """@router.get("")
def list_disasters(
    field_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    \"\"\"
    Get all active and reference disaster alerts.
    If field_id provided, calculates exact distance from user's farm field.
    \"\"\"
    field_lat = None
    field_lon = None
    if current_user and field_id:
        field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
        if field:
            field_lat = field.latitude
            field_lon = field.longitude

    # Default to user's first field if available
    if field_lat is None and current_user:
        first_field = db.query(Field).filter(Field.user_id == current_user.id).first()
        if first_field:
            field_lat = first_field.latitude
            field_lon = first_field.longitude

    events = DisasterService.get_all_disasters(field_lat, field_lon)
    return {
        "status": "success",
        "reference_location": {"lat": field_lat, "lon": field_lon} if field_lat else None,
        "total_events": len(events),
        "events": events
    }"""

new_list_disasters = """@router.get("")
def list_disasters(
    field_id: Optional[int] = Query(None, description="Field ID for distance calculation"),
    disaster_type: Optional[str] = Query(None, description="Filter by disaster type (Flood, Earthquake, Volcano, Extreme Rainfall, Landslide, Drought)"),
    severity: Optional[str] = Query(None, description="Filter by severity (LOW, MODERATE, HIGH, SEVERE)"),
    state_name: Optional[str] = Query(None, description="Filter by Indian state or region name"),
    alert_status: Optional[str] = Query(None, description="Filter by alert status (ACTIVE, WATCH, ADVISORY, HISTORICAL_BASELINE)"),
    limit: Optional[int] = Query(None, description="Maximum number of events to return"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    \"\"\"
    Get all active and reference disaster alerts with multi-criteria filtering.
    Filters: disaster_type, severity, state_name, alert_status, limit.
    If field_id provided, calculates exact distance from user's farm field.
    \"\"\"
    field_lat = None
    field_lon = None
    if current_user and field_id:
        field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
        if field:
            field_lat = field.latitude
            field_lon = field.longitude

    # Default to user's first field if available
    if field_lat is None and current_user:
        first_field = db.query(Field).filter(Field.user_id == current_user.id).first()
        if first_field:
            field_lat = first_field.latitude
            field_lon = first_field.longitude

    events = DisasterService.get_all_disasters(
        user_lat=field_lat,
        user_lon=field_lon,
        db=db,
        disaster_type=disaster_type,
        severity=severity,
        state_name=state_name,
        alert_status=alert_status,
        limit=limit
    )
    return {
        "status": "success",
        "reference_location": {"lat": field_lat, "lon": field_lon} if field_lat else None,
        "filters_applied": {
            "disaster_type": disaster_type,
            "severity": severity,
            "state_name": state_name,
            "alert_status": alert_status,
            "limit": limit
        },
        "total_events": len(events),
        "events": events
    }"""

# Normalize CRLF for matching
router_code_norm = router_code.replace("\r\n", "\n")
old_list_norm = old_list_disasters.replace("\r\n", "\n")

if old_list_norm in router_code_norm:
    router_code_norm = router_code_norm.replace(old_list_norm, new_list_disasters.replace("\r\n", "\n"))
    with open("backend/app/routers/disaster.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(router_code_norm)
    print("SUCCESS: Updated backend/app/routers/disaster.py")
else:
    print("WARNING: Could not find exact old_list_disasters in disaster.py")
