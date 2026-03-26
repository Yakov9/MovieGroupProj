from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from auth_users import get_current_user, hash_password
import models
import schemas

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=schemas.UserProfile)
def get_me(current_user: models.User = Depends(get_current_user)):
    return schemas.UserProfile(
        user_id = current_user.id,
        email   = current_user.email,
        name    = current_user.name,
        surname = current_user.surname,
    )


@router.put("/me", response_model=schemas.UserProfile)
def update_me(
    body: schemas.UpdateProfileRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if body.name is not None:
        current_user.name = body.name
    if body.surname is not None:
        current_user.surname = body.surname
    if body.password is not None:
        current_user.password = hash_password(body.password)

    db.commit()
    db.refresh(current_user)

    return schemas.UserProfile(
        user_id = current_user.id,
        email   = current_user.email,
        name    = current_user.name,
        surname = current_user.surname,
    )
