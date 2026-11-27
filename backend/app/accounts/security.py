"""
Passwords and tokens.

Password:      we mix the password with the secret pepper (HMAC-SHA256), then hash that with
               bcrypt. Only the bcrypt hash is saved. Without the pepper, a stolen hash is useless.
Access token:  a JWT signed with TOKEN_SECRET. Inside: user id, role, sign-in id, expiry (15 min).
               The browser sends it on every request:  Authorization: Bearer <token>
Refresh token: a long random string, valid 7 days, used ONLY to get a new access token.
               We save just its SHA-256 hash. Each use gives a new one (the old one dies).
"""

import hashlib
import hmac
import secrets
from datetime import timedelta

import bcrypt
import jwt

from app.clock import now
from app.config import ACCESS_MINUTES, password_pepper, token_secret


def peppered(password: str) -> bytes:
    # HMAC with the pepper gives 64 hex characters, which also keeps us under bcrypt's 72-byte limit
    return hmac.new(password_pepper().encode(), password.encode(), hashlib.sha256).hexdigest().encode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(peppered(password), bcrypt.gensalt()).decode()


def check_password(password: str, saved_hash: str) -> bool:
    return bcrypt.checkpw(peppered(password), saved_hash.encode())


def new_access_token(user_id: int, role: str, sign_in_id: int) -> str:
    claims = {
        "sub": str(user_id),
        "role": role,
        "sid": sign_in_id,
        "exp": now() + timedelta(minutes=ACCESS_MINUTES),
    }
    return jwt.encode(claims, token_secret(), algorithm="HS256")


def read_access_token(token: str) -> dict:
    """Gives back the claims. Raises jwt.ExpiredSignatureError (too old) or jwt.InvalidTokenError (fake/changed)."""
    return jwt.decode(token, token_secret(), algorithms=["HS256"], options={"require": ["sub", "sid", "exp"]})


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
