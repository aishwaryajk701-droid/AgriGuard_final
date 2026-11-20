import os
import re
import smtplib
from email.message import EmailMessage
from typing import Optional, List, Tuple
from pathlib import Path
from dotenv import load_dotenv

# Search and load .env from all standard backend and root directories
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_LOCATIONS = [
    _BACKEND_DIR / ".env",
    _BACKEND_DIR.parent / ".env",
    Path.cwd() / ".env",
    Path.cwd() / "backend" / ".env"
]
for _env_path in _ENV_LOCATIONS:
    if _env_path.is_file():
        load_dotenv(_env_path, override=False)

def _clean_email(email_str: str) -> str:
    if not email_str:
        return ""
    return email_str.strip().lower()

def _get_smtp_credentials():
    # Ensure credentials are populated if environment was initialized late
    if not os.getenv("SMTP_EMAIL") or not os.getenv("SMTP_APP_PASSWORD"):
        for _env_path in _ENV_LOCATIONS:
            if _env_path.is_file():
                load_dotenv(_env_path, override=False)

    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    sender = os.getenv("SMTP_EMAIL", "").strip()
    password = os.getenv("SMTP_APP_PASSWORD", "").replace(" ", "").strip()
    return host, port, sender, password

def send_email(to_email: str, subject: str, body_text: str, body_html: Optional[str] = None) -> Tuple[bool, str]:
    """
    Sends an email using standard smtplib with STARTTLS.
    Returns (success: bool, message: str).
    Never exposes passwords or sensitive tokens.
    """
    cleaned_recipient = _clean_email(to_email)
    if not cleaned_recipient or "@" not in cleaned_recipient:
        return False, "Invalid recipient email address"

    # Automated testing / headless CI environment bypass to avoid requiring real SMTP credentials
    if os.getenv("AGRIGUARD_TESTING") == "1" or os.getenv("MOCK_EMAIL_DELIVERY") == "1":
        return True, "TEST_MODE_MOCKED: Automated test delivery simulated successfully"

    host, port, sender, password = _get_smtp_credentials()
    if not sender or not password:
        return False, "SMTP credentials are not configured in backend environment (.env)"

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"AgriGuard Advisory <{sender}>"
        msg["To"] = cleaned_recipient
        msg.set_content(body_text)

        if body_html:
            msg.add_alternative(body_html, subtype="html")

        # Connect with 15s timeout
        with smtplib.SMTP(host, port, timeout=60) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)
            server.send_message(msg)

        return True, "Email dispatched successfully via Gmail SMTP"
    except Exception as e:
        error_msg = str(e)
        # Sanitize error message to ensure password is never reflected
        if password and password in error_msg:
            error_msg = error_msg.replace(password, "******")
        return False, f"SMTP delivery failure: {error_msg}"

def send_email_otp(to_email: str, otp_code: str, farmer_name: str = "Farmer") -> Tuple[bool, str]:
    """
    Sends a time-limited 6-digit verification OTP to the registering user.
    """
    subject = f"AgriGuard - Your Account Verification OTP: {otp_code}"
    
    body_text = f"""Hello {farmer_name},

Thank you for registering on AgriGuard — Intelligent Agricultural Multi-Hazard & Soil Platform.

Your One-Time Password (OTP) for account verification is:

>>> {otp_code} <<<

This code is valid for 10 minutes. Please enter this OTP in the application to complete your email verification.
For your security:
- Never share this OTP with anyone. AgriGuard administrators will never ask for your OTP.
- If you did not request this verification, please ignore this email.

Warm regards,
AgriGuard Security Team
Official Portal: https://agriguard.in
"""

    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #0f172a; color: #f8fafc; padding: 20px; }}
        .card {{ max-width: 520px; margin: 0 auto; background-color: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 32px; }}
        .badge {{ background-color: #065f46; color: #34d399; padding: 4px 12px; border-radius: 9999px; font-size: 12px; font-weight: bold; display: inline-block; }}
        .otp-box {{ background-color: #0f172a; border: 2px dashed #10b981; border-radius: 12px; padding: 18px; text-align: center; margin: 24px 0; }}
        .otp-code {{ font-size: 36px; font-weight: 800; letter-spacing: 8px; color: #34d399; font-family: monospace; }}
        .footer {{ font-size: 11px; color: #94a3b8; border-top: 1px solid #334155; margin-top: 24px; padding-top: 16px; line-height: 1.5; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="badge">AgriGuard Security</span>
        <h2 style="color: #ffffff; margin-top: 12px; margin-bottom: 8px;">Verify Your Email Address</h2>
        <p style="color: #cbd5e1; font-size: 14px; line-height: 1.5;">Hello <strong>{farmer_name}</strong>,<br>Use the verification code below to verify your email and activate your AgriGuard account.</p>
        
        <div class="otp-box">
          <div style="font-size: 11px; color: #94a3b8; text-transform: uppercase; margin-bottom: 6px; letter-spacing: 1px;">One-Time Verification Code</div>
          <div class="otp-code">{otp_code}</div>
          <div style="font-size: 11px; color: #cbd5e1; margin-top: 6px;">Expires in 10 minutes</div>
        </div>

        <p style="font-size: 12px; color: #94a3b8; line-height: 1.5;">
          If you did not initiate this registration, no action is needed. Do not share this OTP with anyone.
        </p>

        <div class="footer">
          AgriGuard Agricultural Intelligence Platform • European Space Agency & Open-Meteo Integration<br>
          This is an automated security transmission. Please do not reply directly to this email.
        </div>
      </div>
    </body>
    </html>
    """

    return send_email(to_email, subject, body_text, body_html)

def send_disaster_alert_email(
    to_email: str,
    farmer_name: str,
    field_name: str,
    location: str,
    disaster_type: str,
    risk_level: str,
    affected_pct: float,
    source: str,
    analysis_time: str,
    action_points: Optional[List[str]] = None,
    confidence_level: str = "High (Satellite Observation Pass)",
    is_admin_triggered: bool = False
) -> Tuple[bool, str]:
    """
    Sends an official advisory alert to the farmer with full context and required disclaimer.
    """
    subject = f"⚠️ [AgriGuard Advisory] {disaster_type.upper()} Alert for field '{field_name}' ({risk_level})"

    actions_formatted = ""
    if action_points:
        actions_formatted = "\nRecommended Immediate Actions:\n" + "\n".join([f"- {a}" for a in action_points])

    body_text = f"""AgriGuard Agricultural Early Warning Alert
======================================================
Recipient: {farmer_name}
Field Name: {field_name}
Location: {location}

DISASTER ADVISORY DETAILS:
- Hazard / Risk Type: {disaster_type}
- Calculated Risk Level: {risk_level}
- Estimated Affected Area: {affected_pct:.1f}% of registered field boundary
- Telemetry Source: {source}
- Confidence / Assessment: {confidence_level}
- Observation / Analysis Time: {analysis_time}
{actions_formatted}

IMPORTANT NOTICE & ADVISORY DISCLAIMER:
This alert is an automated agricultural telemetry advisory generated by AgriGuard. It is provided for farm management and precautionary preparation, and is not an absolute guarantee that a disaster event will occur. Always follow instructions from local district emergency response officers, SDMA, and official authorities.

Warm regards,
AgriGuard Disaster Intelligence Team
Portal: https://agriguard.in
"""

    actions_html = ""
    if action_points:
        actions_items = "".join([f"<li style='margin-bottom: 6px;'>{a}</li>" for a in action_points])
        actions_html = f"""
        <div style="background-color: #0f172a; border-left: 4px solid #f59e0b; padding: 14px; border-radius: 8px; margin: 16px 0;">
          <strong style="color: #f59e0b; font-size: 13px;">Recommended Precautionary Actions:</strong>
          <ul style="color: #cbd5e1; font-size: 12px; margin: 8px 0 0 16px; padding: 0;">
            {actions_items}
          </ul>
        </div>
        """

    badge_color = "#ef4444" if "HIGH" in risk_level.upper() or "SEVERE" in risk_level.upper() else "#f59e0b"

    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #0f172a; color: #f8fafc; padding: 20px; }}
        .card {{ max-width: 560px; margin: 0 auto; background-color: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 32px; }}
        .alert-badge {{ background-color: {badge_color}; color: #ffffff; padding: 6px 14px; border-radius: 9999px; font-size: 12px; font-weight: 800; display: inline-block; text-transform: uppercase; letter-spacing: 1px; }}
        .info-table {{ width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 13px; }}
        .info-table td {{ padding: 8px 10px; border-bottom: 1px solid #334155; }}
        .label {{ color: #94a3b8; font-weight: 600; width: 40%; }}
        .val {{ color: #ffffff; font-weight: 700; }}
        .disclaimer {{ background-color: rgba(239, 68, 68, 0.08); border: 1px solid rgba(239, 68, 68, 0.2); border-radius: 8px; padding: 12px; font-size: 11px; color: #fca5a5; line-height: 1.5; margin-top: 18px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="alert-badge">{disaster_type} Advisory • {risk_level}</span>
        <h2 style="color: #ffffff; margin-top: 14px; margin-bottom: 4px;">Early Warning Telemetry Notice</h2>
        <p style="color: #94a3b8; font-size: 12px; margin-top: 0;">Dispatched to landholder: <strong>{farmer_name}</strong></p>

        <table class="info-table">
          <tr>
            <td class="label">Affected Field:</td>
            <td class="val">{field_name} ({location})</td>
          </tr>
          <tr>
            <td class="label">Hazard Type:</td>
            <td class="val" style="color: #f87171;">{disaster_type}</td>
          </tr>
          <tr>
            <td class="label">Calculated Impact:</td>
            <td class="val">{affected_pct:.1f}% of plot area</td>
          </tr>
          <tr>
            <td class="label">Data Source:</td>
            <td class="val" style="font-family: monospace; font-size: 11px;">{source}</td>
          </tr>
          <tr>
            <td class="label">Confidence / Model:</td>
            <td class="val">{confidence_level}</td>
          </tr>
          <tr>
            <td class="label">Telemetry Timestamp:</td>
            <td class="val" style="font-family: monospace; font-size: 11px;">{analysis_time}</td>
          </tr>
        </table>

        {actions_html}

        <div class="disclaimer">
          <strong>Official Advisory Notice:</strong><br>
          This alert is an advisory generated by AgriGuard based on satellite and meteorological telemetry. It is not an absolute prediction of loss. Please follow all official guidelines issued by local Revenue Department, State Disaster Management Authority (SDMA), and agricultural extension officers.
        </div>
      </div>
    </body>
    </html>
    """

    return send_email(to_email, subject, body_text, body_html)

def send_scheme_status_email(
    to_email: str,
    farmer_name: str,
    scheme_name: str,
    application_ref: str,
    status: str,
    admin_notes: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Sends an update notification to the farmer regarding their government scheme application status.
    """
    subject = f"AgriGuard - Scheme Application Status Update: {scheme_name} [{status}]"
    
    notes_formatted = f"\nAdministrative Comments: {admin_notes}\n" if admin_notes else ""

    body_text = f"""Hello {farmer_name},

Your relief application under '{scheme_name}' (Reference: {application_ref}) has been updated by the Agriculture Administration.

NEW STATUS: {status}
{notes_formatted}
You can log in to your AgriGuard dashboard under '🏛 Gov Support' to view complete details and download your official verification packet.

Warm regards,
AgriGuard Scheme Assistance Division
"""

    status_color = "#10b981" if status == "APPROVED" else ("#ef4444" if status == "REJECTED" else "#f59e0b")

    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #0f172a; color: #f8fafc; padding: 20px; }}
        .card {{ max-width: 520px; margin: 0 auto; background-color: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 32px; }}
        .status-badge {{ background-color: {status_color}; color: #ffffff; padding: 6px 14px; border-radius: 9999px; font-size: 12px; font-weight: bold; display: inline-block; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="status-badge">Application Status: {status}</span>
        <h2 style="color: #ffffff; margin-top: 14px; margin-bottom: 8px;">{scheme_name}</h2>
        <p style="color: #94a3b8; font-size: 13px;">Application Reference: <strong style="font-family: monospace; color: #38bdf8;">{application_ref}</strong></p>

        <p style="color: #cbd5e1; font-size: 14px; line-height: 1.5;">
          Dear <strong>{farmer_name}</strong>,<br>
          Your relief assistance application has been reviewed by the administrative desk.
        </p>

        {f'<div style="background-color: #0f172a; border-left: 3px solid #38bdf8; padding: 12px; border-radius: 6px; font-size: 13px; color: #e2e8f0; margin: 16px 0;"><strong>Administrator Notes:</strong><br>{admin_notes}</div>' if admin_notes else ''}

        <p style="font-size: 12px; color: #94a3b8; margin-top: 20px;">
          Log in to your AgriGuard account to review submitted documentation and access official scheme forms.
        </p>
      </div>
    </body>
    </html>
    """

    return send_email(to_email, subject, body_text, body_html)
