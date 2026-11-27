"""All database queries about users and sign-ins."""

from sqlmodel import Session, select

from app.accounts.models import SignIn, User
from app.clock import now


class AccountRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, row):
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def user_by_email(self, email: str) -> User | None:
        return self.db.exec(select(User).where(User.email == email)).first()

    def user_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def sign_in_by_refresh_hash(self, refresh_hash: str) -> SignIn | None:
        return self.db.exec(select(SignIn).where(SignIn.refresh_hash == refresh_hash)).first()

    def open_sign_ins(self, user_id: int) -> list[SignIn]:
        query = (
            select(SignIn)
            .where(SignIn.user_id == user_id, SignIn.ended_at == None, SignIn.expires_at > now())  # noqa: E711
            .order_by(SignIn.last_used_at.desc())
        )
        return list(self.db.exec(query))

    def end_all_sign_ins(self, user_id: int, except_id: int | None = None) -> int:
        ended = 0
        for sign_in in self.open_sign_ins(user_id):
            if sign_in.id != except_id:
                sign_in.ended_at = now()
                self.db.add(sign_in)
                ended += 1
        self.db.commit()
        return ended
