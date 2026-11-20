from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
import bcrypt
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    if str(user_id_str).isdigit():
        user = db.query(User).filter(User.id == int(user_id_str), User.is_active == True).first()
    else:
        user = db.query(User).filter(User.email == str(user_id_str), User.is_active == True).first()
    if user is None:
        raise credentials_exception
    return user

def get_current_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """
    Enforces that the authenticated user possesses Administrator authorization.
    Rejects any non-admin (farmer/regular user) requests with HTTP 403 Forbidden.
    """
    if getattr(current_user, "role", "farmer") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Agricultural Administrator privileges are required to access this endpoint."
        )
    return current_user

oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False)

def get_optional_current_user(token: Optional[str] = Depends(oauth2_scheme_optional), db: Session = Depends(get_db)) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            return None
        return db.query(User).filter(User.id == int(user_id_str), User.is_active == True).first()
    except Exception:
        return None

def generate_secure_otp() -> str:
    """
    Generates a cryptographically secure 6-digit numeric OTP.
    Never uses static defaults or fallbacks.
    """
    import secrets
    return f"{secrets.randbelow(900000) + 100000}"

def hash_otp(otp_code: str) -> str:
    """
    Computes a cryptographic SHA-256 hash of the OTP salted with the application secret key.
    Ensures raw OTP codes are never stored in plaintext in the database.
    """
    import hashlib
    salt = settings.SECRET_KEY
    return hashlib.sha256(f"{otp_code}:{salt}".encode("utf-8")).hexdigest()

def verify_otp_hash(plain_otp: str, hashed_otp: str) -> bool:
    """
    Verifies that the submitted OTP matches the stored hash in constant time.
    """
    import hmac
    if not plain_otp or not hashed_otp:
        return False
    computed = hash_otp(plain_otp.strip())
    return hmac.compare_digest(computed, hashed_otp)


