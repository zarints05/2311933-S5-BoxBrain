"""
Who is calling? These run before a route, through Depends(...).

who_is_calling   reads "Authorization: Bearer <access token>" and checks:
                   missing / fake / changed / expired token  -> 401
                   the user is banned                        -> 403 (works on the very next request)
                   the sign-in was ended (logout, revoke)    -> 401
                 It gives back (user, sign_in). The role is read from the DATABASE, not the token.
current_user     just the user, for routes that need a login.
"""

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.accounts.models import SignIn, User
from app.accounts.security import read_access_token
from app.clock import now, utc
from app.database import open_session

bearer = HTTPBearer(auto_error=False)


def who_is_calling(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(open_session),
) -> tuple[User, SignIn]:
    if creds is None:
        raise HTTPException(401, "Log in first")
    try:
        claims = read_access_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Token not valid")

    user = db.get(User, int(claims["sub"]))
    if user is None:
        raise HTTPException(401, "Token not valid")
    if user.banned:
        raise HTTPException(403, f"This account is banned: {user.ban_reason}")

    sign_in = db.get(SignIn, claims["sid"])
    if sign_in is None or sign_in.user_id != user.id or sign_in.ended_at is not None or utc(sign_in.expires_at) < now():
        raise HTTPException(401, "You were logged out. Please log in again.")
    return user, sign_in


def current_user(caller: tuple[User, SignIn] = Depends(who_is_calling)) -> User:
    return caller[0]
