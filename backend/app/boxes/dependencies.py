"""
Helpers FastAPI runs before a box route, using Depends(...).

  get_service -> a BoxService for the logged-in user (401 if not logged in)
  box_or_404  -> the box in the URL, if the user may see it (404 otherwise)
"""

import uuid

from fastapi import Depends
from sqlmodel import Session

from app.accounts.guards import current_user
from app.accounts.models import User
from app.boxes.models import Box
from app.boxes.repository import BoxRepository
from app.boxes.service import BoxService
from app.database import open_session


def get_service(user: User = Depends(current_user), session: Session = Depends(open_session)) -> BoxService:
    return BoxService(BoxRepository(session), user)


def box_or_404(box_id: uuid.UUID, service: BoxService = Depends(get_service)) -> Box:
    return service.get_box(box_id)
