import os
import re
import urllib.request
import urllib.parse
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.field import Field
from app.models.user import User
from app.services.satellite_service import SatelliteService

def send_alert_sms(phone_number: str, message: str):
    """Sends SMS using Fast2SMS gateway"""
    from dotenv import load_dotenv
    load_dotenv()
    
    fast2sms_key = os.getenv("FAST2SMS_API_KEY")
    if not fast2sms_key or not phone_number:
        return
        
    clean_10_digit = re.sub(r"\D", "", phone_number)[-10:]
    try:
        url = "https://www.fast2sms.com/dev/bulkV2"
        params = urllib.parse.urlencode({
            'authorization': fast2sms_key,
            'route': 'q',
            'message': message,
            'flash': 0,
            'numbers': clean_10_digit
        })
        req_sms = urllib.request.Request(f"{url}?{params}", headers={'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req_sms, timeout=10) as resp:
            pass # SMS Dispatched Successfully
    except Exception as e:
        print(f"Failed to send SMS Alert: {e}")

def run_anomaly_checks():
    """
    Scheduled task to loop through all farm fields, fetch REAL satellite data,
    and dispatch an alert to the farmer if a natural anomaly (flood/drought) is predicted.
    """
    db: Session = SessionLocal()
    try:
        fields = db.query(Field).all()
        for field in fields:
            # 1. Fetch REAL Sentinel-2 Satellite Data for the Field
            analysis = SatelliteService.analyze_satellite_field(field.latitude, field.longitude, compare_historical=True)
            
            # 2. Check for Natural Anomalies (Flooding or Severe Vegetation Drop)
            flood_status = analysis.get('flood_status')
            vegetation_pct = analysis.get('agricultural_land_percentage')
            
            anomaly_detected = False
            alert_message = ""
            
            if flood_status in ["Severe Flooding", "Completely Submerged"]:
                anomaly_detected = True
                alert_message = f"AgriGuard ALERT: Severe Flooding anomaly detected on your field '{field.name}'. Please take immediate action."
            
            elif vegetation_pct is not None and vegetation_pct < 10.0:
                anomaly_detected = True
                alert_message = f"AgriGuard ALERT: Critical drop in NDVI/Vegetation health detected on your field '{field.name}'. Drought risk."
                
            # 3. Dispatch Alerts
            if anomaly_detected:
                owner = db.query(User).filter(User.id == field.user_id).first()
                if owner and owner.email and getattr(owner, "notification_consent", True):
                    from app.services.email_service import send_disaster_alert_email
                    from app.models.disaster import DisasterAlertLog
                    from datetime import datetime, timedelta

                    disaster_name = "Flood & Waterlogging" if flood_status in ["Severe Flooding", "Completely Submerged"] else "Drought & Vegetation Stress"
                    risk_lvl = "CRITICAL / SEVERE" if flood_status == "Completely Submerged" else "HIGH"

                    # 30-min Cooldown check
                    recent_cutoff = datetime.utcnow() - timedelta(minutes=30)
                    existing_recent = (
                        db.query(DisasterAlertLog)
                        .filter(
                            DisasterAlertLog.field_id == field.id,
                            DisasterAlertLog.disaster_type == disaster_name,
                            DisasterAlertLog.status == "SENT",
                            DisasterAlertLog.created_at >= recent_cutoff
                        )
                        .first()
                    )
                    if not existing_recent:
                        sent_ok, send_msg = send_disaster_alert_email(
                            to_email=owner.email,
                            farmer_name=owner.full_name,
                            field_name=field.name,
                            location=field.location_name,
                            disaster_type=disaster_name,
                            risk_level=risk_lvl,
                            affected_pct=float(analysis.get("flood_percentage") or 35.0),
                            source="Automated Sentinel-2 STAC Telemetry Pass",
                            analysis_time=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                            action_points=[
                                "Inspect field drainage outlets immediately.",
                                "Isolate high-power electrical pump switchboards.",
                                "Document crop damage for PMFBY insurance claims."
                            ]
                        )
                        log_entry = DisasterAlertLog(
                            field_id=field.id,
                            user_id=owner.id,
                            disaster_type=disaster_name,
                            risk_level=risk_lvl,
                            affected_area_ha=round((float(analysis.get("flood_percentage") or 35.0) / 100.0) * float(field.area_hectares or 1.0), 2),
                            affected_percentage=float(analysis.get("flood_percentage") or 35.0),
                            source="Sentinel-2 Automated Satellite Scheduler",
                            status="SENT" if sent_ok else "FAILED",
                            recipient_email=owner.email,
                            email_subject=f"AgriGuard Advisory: {disaster_name} for {field.name}",
                            message_body=alert_message,
                            error_message=None if sent_ok else send_msg,
                            triggered_by="SYSTEM"
                        )
                        db.add(log_entry)
                        db.commit()

                if owner and getattr(owner, "phone_number", None):
                    send_alert_sms(owner.phone_number, alert_message)
                    
    finally:
        db.close()
