"""
Household routes. All need a login.

  GET    /api/v1/households                         my households
  POST   /api/v1/households                         start one (I become the owner)
  GET    /api/v1/households/{id}                    one household with its members
  PATCH  /api/v1/households/{id}                    rename                    (owner)
  DELETE /api/v1/households/{id}                    delete                    (owner)
  POST   /api/v1/households/{id}/members            add a member by email     (owner)
  PATCH  /api/v1/households/{id}/members/{user_id}  change their switches     (owner)
  DELETE /api/v1/households/{id}/members/{user_id}  remove them               (owner, or they leave)
"""

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from app.accounts.guards import current_user
from app.accounts.models import User
from app.database import open_session
from app.households.repository import HouseholdRepository
from app.households.schemas import HouseholdName, HouseholdOut, NewMember, Switches
from app.households.service import HouseholdService
from app.permissions import Right, needs

router = APIRouter(prefix="/api/v1/households", tags=["households"])


def household_service(user: User = Depends(current_user), db: Session = Depends(open_session)) -> HouseholdService:
    return HouseholdService(HouseholdRepository(db), user)


@router.get("", response_model=list[HouseholdOut])
def my_households(service: HouseholdService = Depends(household_service)):
    return service.my_households()


@router.post("", response_model=HouseholdOut, status_code=201, dependencies=[Depends(needs(Right.MAKE_HOUSEHOLDS))])
def create(data: HouseholdName, service: HouseholdService = Depends(household_service)):
    return service.create(data)


@router.get("/{household_id}", response_model=HouseholdOut)
def one(household_id: int, service: HouseholdService = Depends(household_service)):
    return service.describe(service.find_or_404(household_id))


@router.patch("/{household_id}", response_model=HouseholdOut)
def rename(household_id: int, data: HouseholdName, service: HouseholdService = Depends(household_service)):
    return service.rename(service.find_or_404(household_id), data)


@router.delete("/{household_id}", status_code=204)
def delete(household_id: int, request: Request, service: HouseholdService = Depends(household_service)):
    service.delete(service.find_or_404(household_id), request)


@router.post("/{household_id}/members", response_model=HouseholdOut, status_code=201)
def add_member(household_id: int, data: NewMember, service: HouseholdService = Depends(household_service)):
    return service.add_member(service.find_or_404(household_id), data)


@router.patch("/{household_id}/members/{user_id}", response_model=HouseholdOut)
def change_member(household_id: int, user_id: int, data: Switches, service: HouseholdService = Depends(household_service)):
    return service.change_member(service.find_or_404(household_id), user_id, data)


@router.delete("/{household_id}/members/{user_id}", status_code=204)
def remove_member(household_id: int, user_id: int, service: HouseholdService = Depends(household_service)):
    service.remove_member(service.find_or_404(household_id), user_id)
