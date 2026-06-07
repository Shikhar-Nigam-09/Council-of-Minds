from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import jwt
from app.core.config import settings
from app.core.exceptions import AuthenticationException

ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours
ALGORITHM = settings.JWT_ALGORITHM

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generates a secure JWT token for session authorization."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.APP_SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_access_token(token: str) -> Dict[str, Any]:
    """Decodes and validates a JWT session token."""
    try:
        payload = jwt.decode(
            token, 
            settings.APP_SECRET_KEY, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Authentication: Token has expired")
        raise AuthenticationException("Session has expired")
    except jwt.InvalidTokenError as e:
        logger.warning(f"Authentication: Invalid token provided: {e}")
        raise AuthenticationException("Invalid authentication token")

def hash_password(password: str) -> str:
    """Hashes a password using PBKDF2 with SHA-256."""
    import hashlib
    import os
    salt = os.urandom(16)
    db_val = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt.hex() + ":" + db_val.hex()

def verify_password(password: str, hashed_password: str) -> bool:
    """Verifies a password against its PBKDF2 hash."""
    import hashlib
    try:
        salt_hex, key_hex = hashed_password.split(":")
        salt = bytes.fromhex(salt_hex)
        key = bytes.fromhex(key_hex)
        new_key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return new_key == key
    except Exception:
        return False

