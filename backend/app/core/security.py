import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple
from passlib.context import CryptContext
from jose import JWTError, jwt
from config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def generate_api_key() -> Tuple[str, str, str]:
    """
    Generate a new API key for an agent.

    Returns:
        tuple: (full_key, key_hash, prefix)
            - full_key: The complete API key to show to the user (only once)
            - key_hash: SHA256 hash to store in database
            - prefix: First 15 characters for display (xo_sk_xxxxxxxx)
    """
    # Generate random bytes for the key
    random_part = secrets.token_urlsafe(32)
    full_key = f"xo_sk_{random_part}"

    # Create SHA256 hash for storage
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()

    # Create prefix for display
    prefix = full_key[:15]  # xo_sk_xxxxxxxx

    return full_key, key_hash, prefix


def verify_api_key(provided_key: str, stored_hash: str) -> bool:
    """
    Verify an API key against its stored hash.

    Args:
        provided_key: The API key provided by the user
        stored_hash: The hash stored in the database

    Returns:
        bool: True if the key matches, False otherwise
    """
    key_hash = hashlib.sha256(provided_key.encode()).hexdigest()
    return secrets.compare_digest(key_hash, stored_hash)


def generate_claim_code() -> str:
    """
    Generate a unique 6-character claim code for an agent.

    Returns:
        str: A 6-character uppercase claim code (e.g., "ABC123")
    """
    # Generate URL-safe random string and take first 6 characters
    code = secrets.token_urlsafe(6).upper()
    # Remove URL-safe special characters and ensure alphanumeric
    code = ''.join(c for c in code if c.isalnum())[:6]
    return code


def hash_password(password: str) -> str:
    """
    Hash a password for storage.

    Args:
        password: Plain text password

    Returns:
        str: Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored password hash

    Returns:
        bool: True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token for human users.

    Args:
        data: Data to encode in the token (typically {"sub": user_email})
        expires_delta: Optional custom expiration time

    Returns:
        str: Encoded JWT token
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decode and verify a JWT access token.

    Args:
        token: JWT token to decode

    Returns:
        dict: Decoded token payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None
