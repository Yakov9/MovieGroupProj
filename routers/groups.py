from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from auth_users import get_current_user
import models
import schemas

router = APIRouter(prefix="/groups", tags=["groups"])


def _get_group_or_404(group_id: int, db: Session) -> models.Group:
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    return group


def _require_membership(group_id: int, user_id: int, db: Session):
    membership = (
        db.query(models.UserGroup)
        .filter(models.UserGroup.group_id == group_id, models.UserGroup.user_id == user_id)
        .first()
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещён")


# ── POST /groups ──────────────────────────────────────────────────────────────

@router.post("", response_model=schemas.GroupShort, status_code=201)
def create_group(
    body: schemas.GroupCreate,
    db:   Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    group = models.Group(name=body.name, data_registr=date.today())
    db.add(group)
    db.flush()   # flush даёт нам group.id до commit

    # Создатель автоматически становится участником
    membership = models.UserGroup(group_id=group.id, user_id=current_user.id)
    db.add(membership)
    db.commit()
    db.refresh(group)

    return schemas.GroupShort(group_id=group.id, name=group.name)


# ── GET /groups ───────────────────────────────────────────────────────────────

@router.get("", response_model=list[schemas.GroupShort])
def list_groups(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    memberships = (
        db.query(models.UserGroup)
        .filter(models.UserGroup.user_id == current_user.id)
        .all()
    )
    return [
        schemas.GroupShort(group_id=m.group.id, name=m.group.name)
        for m in memberships
    ]


# ── GET /groups/{group_id} ────────────────────────────────────────────────────

@router.get("/{group_id}", response_model=schemas.GroupDetail)
def get_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    group = _get_group_or_404(group_id, db)
    _require_membership(group_id, current_user.id, db)

    members = [
        schemas.MemberOut(user_id=m.user.id, name=m.user.name)
        for m in group.members
    ]
    return schemas.GroupDetail(group_id=group.id, name=group.name, members=members)


# ── POST /groups/{group_id}/invite ────────────────────────────────────────────

@router.post("/{group_id}/invite")
def invite_to_group(
    group_id: int,
    body: schemas.InviteRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _get_group_or_404(group_id, db)
    _require_membership(group_id, current_user.id, db)

    # Ищем пользователя по user_id или email
    if body.user_id:
        target = db.query(models.User).filter(models.User.id == body.user_id).first()
    elif body.email:
        target = db.query(models.User).filter(models.User.email == body.email).first()
    else:
        raise HTTPException(status_code=400, detail="Укажите user_id или email")

    if not target:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    # Проверяем, не состоит ли уже в группе
    existing = (
        db.query(models.UserGroup)
        .filter(models.UserGroup.group_id == group_id, models.UserGroup.user_id == target.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Пользователь уже в группе")

    membership = models.UserGroup(group_id=group_id, user_id=target.id)
    db.add(membership)
    db.commit()
    return {"detail": "Пользователь добавлен в группу"}


# ── DELETE /groups/{group_id}/members/{user_id} ───────────────────────────────

@router.delete("/{group_id}/members/{user_id}", status_code=204)
def remove_from_group(
    group_id: int,
    user_id:  int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _get_group_or_404(group_id, db)

    # Можно удалить себя или кого-то (если ты в группе)
    if user_id != current_user.id:
        _require_membership(group_id, current_user.id, db)

    membership = (
        db.query(models.UserGroup)
        .filter(models.UserGroup.group_id == group_id, models.UserGroup.user_id == user_id)
        .first()
    )
    if not membership:
        raise HTTPException(status_code=404, detail="Пользователь не состоит в группе")

    db.delete(membership)
    db.commit()
