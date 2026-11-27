"""
Box routes. All of them need a login.

  GET    /api/v1/boxes                my boxes + my households' boxes
  POST   /api/v1/boxes                add a box (right: add_boxes; in a household also "add")
  GET    /api/v1/boxes/{id}           one box (404 if it is not mine or my household's)
  PATCH  /api/v1/boxes/{id}           change it ("edit")
  PUT    /api/v1/boxes/{id}/keeper    choose who looks after it ("assign")
  DELETE /api/v1/boxes/{id}           delete it ("delete")
"""

from fastapi import APIRouter, Depends, Request

from app.boxes.dependencies import box_or_404, get_service
from app.boxes.models import Box
from app.boxes.schemas import BoxChanges, BoxOut, KeeperChange, NewBox
from app.boxes.service import BoxService
from app.permissions import Right, needs

router = APIRouter(prefix="/api/v1/boxes", tags=["boxes"])


@router.get("", response_model=list[BoxOut])
def list_boxes(service: BoxService = Depends(get_service)):
    return service.list_boxes()


@router.post("", response_model=BoxOut, status_code=201, dependencies=[Depends(needs(Right.ADD_BOXES))])
def add_box(data: NewBox, service: BoxService = Depends(get_service)):
    return service.add_box(data)


@router.get("/{box_id}", response_model=BoxOut)
def get_box(box: Box = Depends(box_or_404), service: BoxService = Depends(get_service)):
    return service.with_rights(box)


@router.patch("/{box_id}", response_model=BoxOut)
def change_box(data: BoxChanges, box: Box = Depends(box_or_404), service: BoxService = Depends(get_service)):
    return service.change_box(box, data)


@router.put("/{box_id}/keeper", response_model=BoxOut)
def set_keeper(data: KeeperChange, box: Box = Depends(box_or_404), service: BoxService = Depends(get_service)):
    return service.set_keeper(box, data.keeper_id)


@router.delete("/{box_id}", status_code=204)
def delete_box(request: Request, box: Box = Depends(box_or_404), service: BoxService = Depends(get_service)):
    service.delete_box(box, request)
