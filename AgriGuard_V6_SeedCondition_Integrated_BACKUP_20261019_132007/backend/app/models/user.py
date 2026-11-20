from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="farmer", nullable=False)  # "farmer" or "admin"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Secure Identity & Email Verification
    identity_verification_status = Column(String(50), default="NOT_STARTED", nullable=False)
    verification_method = Column(String(50), nullable=True)
    masked_aadhaar = Column(String(50), nullable=True)
    verification_txn_id = Column(String(100), nullable=True)
    verification_consent = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)

    # Email Verification & Notification Preferences
    email_verified = Column(Boolean, default=False, nullable=False)
    email_otp_hash = Column(String(255), nullable=True)
    email_otp_expires_at = Column(DateTime, nullable=True)
    email_otp_attempts = Column(Integer, default=0)
    email_otp_last_sent_at = Column(DateTime, nullable=True)
    notification_consent = Column(Boolean, default=True, nullable=False)

    # Relationships
    fields = relationship("Field", back_populates="owner", cascade="all, delete-orphan")
    images = relationship("Image", back_populates="owner", cascade="all, delete-orphan")
    analyses = relationship("FieldAnalysis", back_populates="owner", cascade="all, delete-orphan")
    seed_analyses = relationship("SeedAnalysis", back_populates="owner", cascade="all, delete-orphan")
