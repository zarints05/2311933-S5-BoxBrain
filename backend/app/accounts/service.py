"""
Account rules.

- One account per email. Everyone starts with the role "user".
- 5 wrong passwords in a row lock the account for 15 minutes.
- A banned user can't log in or refresh.
- A refresh token works once: refreshing gives a new pair and ends the old token.
- Changing the password ends every other sign-in.
"""

from datetime import timedelta

from fastapi import HTTPException, Request

from app.accounts.models import SignIn, User
from app.accounts.repository import AccountRepository
from app.accounts.schemas import Login, NameChange, PasswordChange, Register
from app.accounts.security import check_password, hash_password, new_access_token, new_refresh_token, sha256
from app.clock import browser_of, ip_of, now, utc
from app.config import LOCK_AFTER_FAILS, LOCK_MINUTES, REFRESH_DAYS, token_secret
from app.events.log import write_event


class AccountService:
    def __init__(self, repo: AccountRepository, request: Request):
        self.repo = repo
        self.request = request

    def log(self, kind: str, user: User | None = None, email: str | None = None, note: str = ""):
        write_event(self.repo.db, self.request, kind, user=user, email=email, note=note)

    def start_sign_in(self, user: User) -> dict:
        """A new sign-in for this device, with a fresh pair of tokens."""
        refresh_token = new_refresh_token()
        sign_in = self.repo.save(
            SignIn(
                user_id=user.id,
                refresh_hash=sha256(refresh_token),
                ip=ip_of(self.request),
                browser=browser_of(self.request),
                expires_at=now() + timedelta(days=REFRESH_DAYS),
            )
        )
        return {
            "access_token": new_access_token(user.id, user.role, sign_in.id),
            "refresh_token": refresh_token,
            "user": user,
        }

    def register(self, data: Register) -> dict:
        token_secret()  # stop before saving anything if the server has no secret
        if self.repo.user_by_email(data.email):
            raise HTTPException(409, "This email already has an account")
        user = self.repo.save(User(name=data.name, email=data.email, password_hash=hash_password(data.password)))
        self.log("signup", user)
        return self.start_sign_in(user)

    def login(self, data: Login) -> dict:
        user = self.repo.user_by_email(data.email)
        if user is None:
            self.log("login_failed", email=data.email, note="unknown email")
            raise HTTPException(401, "Wrong email or password")

        if user.locked_until and utc(user.locked_until) > now():
            self.log("login_failed", user, note="account locked")
            raise HTTPException(429, "Too many wrong passwords. Try again in 15 minutes.")

        if not check_password(data.password, user.password_hash):
            user.failed_logins += 1
            if user.failed_logins >= LOCK_AFTER_FAILS:
                user.failed_logins = 0
                user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
            self.repo.save(user)
            self.log("login_failed", user, note="wrong password")
            raise HTTPException(401, "Wrong email or password")

        if user.banned:
            self.log("login_failed", user, note="banned")
            raise HTTPException(403, f"This account is banned: {user.ban_reason}")

        user.failed_logins = 0
        user.locked_until = None
        self.repo.save(user)
        self.log("login", user)
        return self.start_sign_in(user)

    def refresh(self, refresh_token: str) -> dict:
        sign_in = self.repo.sign_in_by_refresh_hash(sha256(refresh_token))
        if sign_in is None or sign_in.ended_at is not None or utc(sign_in.expires_at) < now():
            raise HTTPException(401, "Please log in again")
        user = self.repo.user_by_id(sign_in.user_id)
        if user.banned:
            raise HTTPException(403, f"This account is banned: {user.ban_reason}")

        # Rotation: replace the hash, so the old refresh token stops working
        refresh_token = new_refresh_token()
        sign_in.refresh_hash = sha256(refresh_token)
        sign_in.last_used_at = now()
        self.repo.save(sign_in)
        return {
            "access_token": new_access_token(user.id, user.role, sign_in.id),
            "refresh_token": refresh_token,
            "user": user,
        }

    def logout(self, refresh_token: str) -> None:
        sign_in = self.repo.sign_in_by_refresh_hash(sha256(refresh_token))
        if sign_in and sign_in.ended_at is None:
            sign_in.ended_at = now()
            self.repo.save(sign_in)
            self.log("logout", self.repo.user_by_id(sign_in.user_id))

    def change_name(self, user: User, data: NameChange) -> User:
        user.name = data.name
        self.log("profile_changed", user, note=f"new name: {data.name}")
        return self.repo.save(user)

    def change_password(self, user: User, this_sign_in: SignIn, data: PasswordChange) -> None:
        if not check_password(data.old_password, user.password_hash):
            self.log("password_change_failed", user)
            raise HTTPException(400, "The old password is wrong")
        user.password_hash = hash_password(data.new_password)
        self.repo.save(user)
        ended = self.repo.end_all_sign_ins(user.id, except_id=this_sign_in.id)
        self.log("password_changed", user, note=f"{ended} other sign-in(s) ended")

    def my_sign_ins(self, user: User, this_sign_in: SignIn) -> list[dict]:
        return [{**s.model_dump(), "this_device": s.id == this_sign_in.id} for s in self.repo.open_sign_ins(user.id)]

    def end_sign_in(self, user: User, sign_in_id: int) -> None:
        sign_in = self.repo.db.get(SignIn, sign_in_id)
        if sign_in is None or sign_in.user_id != user.id:
            raise HTTPException(404, "No such sign-in")
        sign_in.ended_at = now()
        self.repo.save(sign_in)
        self.log("sign_in_ended", user, note=f"{sign_in.browser} {sign_in.ip}")
