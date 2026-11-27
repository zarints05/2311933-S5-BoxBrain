"""
Account routes.

POST   /api/v1/auth/register        make an account (and log in)
POST   /api/v1/auth/login           log in -> access token + refresh token
POST   /api/v1/auth/refresh         refresh token -> a NEW access token + a NEW refresh token
POST   /api/v1/auth/logout          end this sign-in (the refresh token stops working)
GET    /api/v1/me                   my account
PATCH  /api/v1/me                   change my name
POST   /api/v1/me/password          change my password (old password needed)
GET    /api/v1/me/sign-ins          where I am logged in
DELETE /api/v1/me/sign-ins/{id}     log one of them out
"""

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from app.accounts.guards import current_user, who_is_calling
from app.accounts.models import SignIn, User
from app.accounts.repository import AccountRepository
from app.accounts.schemas import Login, NameChange, PasswordChange, RefreshBody, Register, SignInOut, Tokens, UserOut
from app.accounts.service import AccountService
from app.database import open_session

router = APIRouter(prefix="/api/v1", tags=["accounts"])


def account_service(request: Request, db: Session = Depends(open_session)) -> AccountService:
    return AccountService(AccountRepository(db), request)


@router.post("/auth/register", response_model=Tokens, status_code=201)
def register(data: Register, service: AccountService = Depends(account_service)):
    return service.register(data)


@router.post("/auth/login", response_model=Tokens)
def login(data: Login, service: AccountService = Depends(account_service)):
    return service.login(data)


@router.post("/auth/refresh", response_model=Tokens)
def refresh(data: RefreshBody, service: AccountService = Depends(account_service)):
    return service.refresh(data.refresh_token)


@router.post("/auth/logout", status_code=204)
def logout(data: RefreshBody, service: AccountService = Depends(account_service)):
    service.logout(data.refresh_token)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def change_name(data: NameChange, user: User = Depends(current_user), service: AccountService = Depends(account_service)):
    return service.change_name(user, data)


@router.post("/me/password", status_code=204)
def change_password(
    data: PasswordChange,
    caller: tuple[User, SignIn] = Depends(who_is_calling),
    service: AccountService = Depends(account_service),
):
    service.change_password(caller[0], caller[1], data)


@router.get("/me/sign-ins", response_model=list[SignInOut])
def my_sign_ins(caller: tuple[User, SignIn] = Depends(who_is_calling), service: AccountService = Depends(account_service)):
    return service.my_sign_ins(caller[0], caller[1])


@router.delete("/me/sign-ins/{sign_in_id}", status_code=204)
def end_sign_in(sign_in_id: int, user: User = Depends(current_user), service: AccountService = Depends(account_service)):
    service.end_sign_in(user, sign_in_id)
