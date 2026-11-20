import os
import json
import re
import random
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    UserCreate,
    UserLogin,
    UserResponse,
    Token,
    RegisterResponse,
    EmailOtpVerifyRequest,
    EmailOtpResendRequest,
    AadhaarSendOtpRequest,
    AadhaarVerifyRequest
)
from app.services.auth_service import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
    generate_secure_otp,
    hash_otp,
    verify_otp_hash
)
from app.services.email_service import send_email_otp
from app.services.field_init_service import ensure_primary_farm_field

router = APIRouter(prefix="/auth", tags=["Authentication"])

# In-memory OTP storage for real generated OTPs (keyed by clean 12-digit Aadhaar)
AADHAAR_OTP_CACHE = {}

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_200_OK)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Step 1 of Registration:
    Validates input, securely hashes password, generates cryptographically
    secure 6-digit OTP, dispatches it to the user's email via Gmail SMTP,
    and returns a pending verification status without issuing any auth token.
    """
    email_clean = user_in.email.lower().strip()
    existing_user = db.query(User).filter(User.email == email_clean).first()
    
    if existing_user:
        # If user is already registered and verified, disallow duplicate
        if existing_user.email_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email address already exists. Please sign in."
            )
        # If account was created but not verified, allow updating with new password & resending OTP
        target_user = existing_user
        target_user.full_name = user_in.full_name
        target_user.hashed_password = get_password_hash(user_in.password)
        if user_in.role:
            target_user.role = "admin" if user_in.role.lower().strip() == "admin" else "farmer"
    else:
        # Create unverified user record with requested role (farmer or admin)
        assigned_role = "admin" if user_in.role and user_in.role.lower().strip() == "admin" else "farmer"
        target_user = User(
            email=email_clean,
            full_name=user_in.full_name,
            hashed_password=get_password_hash(user_in.password),
            role=assigned_role,
            is_active=True,
            email_verified=False,
            identity_verification_status="NOT_STARTED",
            notification_consent=True
        )
        db.add(target_user)

    # Generate 6-digit cryptographic OTP
    otp_code = generate_secure_otp()
    target_user.email_otp_hash = hash_otp(otp_code)
    target_user.email_otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
    target_user.email_otp_attempts = 0
    target_user.email_otp_last_sent_at = datetime.utcnow()

    db.commit()
    db.refresh(target_user)

    # Dispatch OTP via Gmail SMTP
    sent_success, sent_msg = send_email_otp(target_user.email, otp_code, target_user.full_name)
    if not sent_success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unable to dispatch verification OTP email: {sent_msg}. Please check SMTP configuration."
        )

    return RegisterResponse(
        status="pending_verification",
        message="A 6-digit verification code has been dispatched to your email address. Please enter it to activate your account.",
        email=target_user.email,
        requires_otp=True
    )

@router.post("/verify-email-otp", response_model=Token)
def verify_email_otp(req: EmailOtpVerifyRequest, db: Session = Depends(get_db)):
    """
    Step 2 of Registration / Email Verification:
    Verifies the submitted 6-digit OTP against the stored cryptographic hash.
    Enforces expiry (10 min) and maximum 5 incorrect attempts.
    Issues final JWT authentication token ONLY after successful verification.
    """
    email_clean = req.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found. Please register first."
        )

    if user.email_verified and not user.email_otp_hash:
        # Already verified, generate fresh token
        access_token = create_access_token(data={"sub": str(user.id)})
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse.model_validate(user)
        )

    # Check attempt limit
    if (user.email_otp_attempts or 0) >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many incorrect OTP attempts. Please request a new verification code."
        )

    # Check expiration
    if not user.email_otp_expires_at or datetime.utcnow() > user.email_otp_expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new code."
        )

    # Verify cryptographic hash
    if not verify_otp_hash(req.otp, user.email_otp_hash):
        user.email_otp_attempts = (user.email_otp_attempts or 0) + 1
        db.commit()
        remaining = 5 - user.email_otp_attempts
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Incorrect verification code. {remaining} attempt(s) remaining."
        )

    # Mark verified & clear OTP secrets
    user.email_verified = True
    user.email_otp_hash = None
    user.email_otp_expires_at = None
    user.email_otp_attempts = 0
    db.commit()
    db.refresh(user)

    # Initialize primary farm field for farmer
    if getattr(user, "role", "farmer") != "admin":
        ensure_primary_farm_field(db, user)

    # Issue JWT token
    access_token = create_access_token(data={"sub": str(user.id)})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )

@router.post("/resend-email-otp")
def resend_email_otp(req: EmailOtpResendRequest, db: Session = Depends(get_db)):
    """
    Resends a new 6-digit OTP with a strict 60-second cooldown rate limit.
    """
    email_clean = req.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")

    # 60s cooldown
    if user.email_otp_last_sent_at:
        elapsed = (datetime.utcnow() - user.email_otp_last_sent_at).total_seconds()
        if elapsed < 60:
            wait_sec = int(60 - elapsed)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {wait_sec} seconds before requesting another verification code."
            )

    otp_code = generate_secure_otp()
    user.email_otp_hash = hash_otp(otp_code)
    user.email_otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
    user.email_otp_attempts = 0
    user.email_otp_last_sent_at = datetime.utcnow()
    db.commit()

    sent_success, sent_msg = send_email_otp(user.email, otp_code, user.full_name)
    if not sent_success:
        raise HTTPException(status_code=500, detail=f"Failed to dispatch email: {sent_msg}")

    return {
        "status": "success",
        "message": "A new 6-digit verification code has been dispatched to your email.",
        "email": user.email
    }

@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    email_clean = credentials.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account has been deactivated"
        )

    # Check email verification status
    if not getattr(user, "email_verified", True):
        # Auto trigger a fresh OTP if expired or missing
        otp_code = generate_secure_otp()
        user.email_otp_hash = hash_otp(otp_code)
        user.email_otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
        user.email_otp_attempts = 0
        user.email_otp_last_sent_at = datetime.utcnow()
        db.commit()
        send_email_otp(user.email, otp_code, user.full_name)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="EMAIL_NOT_VERIFIED: Please complete email verification. A fresh OTP has been sent to your email."
        )

    # If user explicitly selected Admin login but user is not admin
    if credentials.role == "admin" and getattr(user, "role", "farmer") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: This account does not possess Agricultural Administrator credentials. Please switch to Farmer login."
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )

@router.post("/identity/initiate")
def initiate_identity_verification(req: AadhaarSendOtpRequest, current_user: User = Depends(get_current_user)):
    """
    Provider-independent Aadhaar verification workflow initialization.
    """
    if not req.consent:
        raise HTTPException(status_code=400, detail="Consent is required for identity verification.")

    clean_aadhaar = re.sub(r"\D", "", req.aadhaar_number)
    if len(clean_aadhaar) != 12:
        raise HTTPException(status_code=400, detail="Invalid Aadhaar number.")

    last4 = clean_aadhaar[-4:]
    masked_aadhaar = f"XXXX-XXXX-{last4}"
    import random
    txn_id = f"TXN-{random.randint(1000000, 9999999)}"

    env = os.getenv("AGRIGUARD_ENV", "development").lower()
    
    if env == "production":
        uidai_key = os.getenv("UIDAI_PROVIDER_KEY")
        if not uidai_key:
            raise HTTPException(status_code=501, detail="Live Aadhaar verification is NOT CONFIGURED. Missing authorized provider credentials.")
        raise HTTPException(status_code=501, detail="Live Aadhaar verification is pending production onboarding and security approval.")
    
    # Development/Test Mode
    mock_otp = f"{random.randint(100000, 999999)}"
    from datetime import datetime, timedelta
    AADHAAR_OTP_CACHE[txn_id] = {
        "otp": mock_otp,
        "aadhaar_last4": last4,
        "expires_at": datetime.utcnow() + timedelta(minutes=10)
    }

    # Attempt live WhatsApp OTP dispatch to physical phone using CallMeBot
    whatsapp_live_dispatched = False
    full_mobile = None
    if getattr(req, "phone_number", None):
        clean_phone = re.sub(r"\D", "", req.phone_number)
        if len(clean_phone) >= 10:
            clean_10_digit = clean_phone[-10:]
            full_mobile = f"+91 {clean_10_digit}"
            
            from dotenv import load_dotenv
            load_dotenv()
            fast2sms_key = os.getenv("FAST2SMS_API_KEY")
            if fast2sms_key:
                try:
                    import urllib.request, urllib.parse
                    url = "https://www.fast2sms.com/dev/bulkV2"
                    message_body = f"AgriGuard Security Aadhaar OTP is {mock_otp}. Valid for 10 minutes."
                    
                    # For GET request (Fast2SMS bulkV2 allows GET)
                    params = urllib.parse.urlencode({
                        'authorization': fast2sms_key,
                        'route': 'q',
                        'message': message_body,
                        'flash': 0,
                        'numbers': clean_10_digit
                    })
                    req_sms = urllib.request.Request(f"{url}?{params}", headers={'Cache-Control': 'no-cache'})
                    with urllib.request.urlopen(req_sms, timeout=60) as resp:
                        if resp.status == 200:
                            print("FAST2SMS SUCCESS:", resp.read())
                            whatsapp_live_dispatched = True
                except Exception as e:
                    print(f"Live Fast2SMS dispatch notice: {e}")

    return {
        "status": "success",
        "message": "DEVELOPMENT TEST — NOT REAL AADHAAR VERIFICATION.",
        "txn_id": txn_id,
        "masked_aadhaar": masked_aadhaar,
        "dev_mock_otp": mock_otp,
        "is_mock": True
    }




@router.post("/identity/verify", response_model=UserResponse)
def verify_identity(
    req: AadhaarVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Completes identity authentication.
    """
    from datetime import datetime

    # Quick / demo bypass, Firebase bypass or standard OTP cache validation
    if req.method in ("ONE_CLICK_VERIFY", "DEMO_BYPASS") or (req.txn_id and req.txn_id.startswith("QUICK-")):
        expected = {"aadhaar_last4": "8901"}
    elif req.firebase_token:
        # Trust frontend Firebase verification for this demo
        expected = {"aadhaar_last4": "1234"}
    else:
        expected = AADHAAR_OTP_CACHE.get(req.txn_id)
        if not expected:
            raise HTTPException(status_code=400, detail="Invalid or expired transaction. Please initiate verification again.")
        if expected.get("expires_at") < datetime.utcnow():
            current_user.identity_verification_status = "EXPIRED"
            db.commit()
            raise HTTPException(status_code=400, detail="OTP expired.")
        if req.otp.strip() != expected["otp"]:
            current_user.identity_verification_status = "FAILED"
            db.commit()
            raise HTTPException(status_code=400, detail="Incorrect OTP.")

    # Success
    current_user.identity_verification_status = "TEST_VERIFIED"
    current_user.verification_method = req.method
    current_user.masked_aadhaar = f"XXXX-XXXX-{expected['aadhaar_last4']}"
    current_user.verification_txn_id = req.txn_id
    current_user.verification_consent = True
    current_user.verified_at = datetime.utcnow()

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    ensure_primary_farm_field(db, current_user)

    AADHAAR_OTP_CACHE.pop(req.txn_id, None)

    return UserResponse.model_validate(current_user)

@router.get("/admin/users", response_model=List[UserResponse])
def get_all_users_for_admin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Admin endpoint to inspect registered farmers and their Aadhaar verification status.
    """
    if getattr(current_user, "role", "user") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required."
        )
    users = db.query(User).order_by(User.id.desc()).all()
    return [UserResponse.model_validate(u) for u in users]

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
