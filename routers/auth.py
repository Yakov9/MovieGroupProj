from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from auth_users import hash_password, verify_password, create_access_token
import models
import schemas

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.RegisterResponse, status_code=201)
def register(body: schemas.RegisterRequest, db: Session = Depends(get_db)):
    # Проверяем, не занят ли email
    existing = db.query(models.User).filter(models.User.email == body.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже существует",
        )

    user = models.User(
        surname  = body.surname,
        name     = body.name,
        email    = body.email,
        password = hash_password(body.password),
        datareg  = date.today(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return schemas.RegisterResponse(
        user_id = user.id,
        email   = user.email,
        name    = user.name,
        surname = user.surname,
    )


@router.post("/login", response_model=schemas.LoginResponse)
def login(body: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == body.email).first()

    if not user or not verify_password(body.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
        )

    token = create_access_token(user.id)
    return schemas.LoginResponse(access_token=token, user_id=user.id)
