import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    confirm_password: str
    role: Optional[str] = "farmer"  # "farmer" or "admin"

    @field_validator("full_name")
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Full name must be at least 2 characters long")
        return v

    @field_validator("password")
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain at least one number")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\/`~]", v):
            raise ValueError("Password must contain at least one special character")
        return v

    @field_validator("confirm_password")
    def passwords_match(cls, v: str, info) -> str:
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    role: Optional[str] = "farmer"  # Target role check if provided

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str = "farmer"
    is_active: bool
    email_verified: bool = False
    notification_consent: bool = True
    identity_verification_status: str = "NOT_STARTED"
    verification_method: Optional[str] = None
    masked_aadhaar: Optional[str] = None
    verification_txn_id: Optional[str] = None
    verification_consent: bool = False
    verified_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class RegisterResponse(BaseModel):
    status: str
    message: str
    email: str
    requires_otp: bool = True

class EmailOtpVerifyRequest(BaseModel):
    email: EmailStr
    otp: str

class EmailOtpResendRequest(BaseModel):
    email: EmailStr

class AadhaarSendOtpRequest(BaseModel):
    aadhaar_number: str
    phone_number: Optional[str] = None
    consent: bool

class AadhaarVerifyRequest(BaseModel):
    txn_id: str
    otp: str
    method: str = "AADHAAR_OTP"
    firebase_token: Optional[str] = None
