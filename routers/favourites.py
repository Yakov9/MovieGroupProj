from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from auth_users import get_current_user
import models
import schemas

router = APIRouter(prefix="/movies/favourites", tags=["favourites"])


@router.get("", response_model=schemas.FavouriteListResponse)
def list_favourites(
    page:  int         = Query(1, ge=1),
    limit: int         = Query(20, ge=1, le=100),
    genre: str | None  = Query(None),
    db:    Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = (
        db.query(models.Movie)
        .join(models.Like, models.Like.movie_id == models.Movie.id)
        .filter(models.Like.user_id == current_user.id)
    )

    if genre:
        query = (
            query
            .join(models.MovieGenre, models.Movie.id == models.MovieGenre.movie_id)
            .join(models.Genre,      models.MovieGenre.genre_id == models.Genre.id)
            .filter(models.Genre.nameg.ilike(f"%{genre}%"))
        )

    total  = query.count()
    movies = query.offset((page - 1) * limit).limit(limit).all()

    items = [
        schemas.MovieShort(id=m.id, title=m.namefilm, year=m.year)
        for m in movies
    ]
    return schemas.FavouriteListResponse(items=items, total=total, page=page)


@router.post("/add")
def add_favourite(
    body: schemas.FavouriteAdd,
    db:   Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Проверяем, существует ли фильм
    movie = db.query(models.Movie).filter(models.Movie.id == body.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    # Проверяем, не добавлен ли уже
    existing = (
        db.query(models.Like)
        .filter(models.Like.user_id == current_user.id, models.Like.movie_id == body.movie_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Фильм уже в избранном")

    like = models.Like(user_id=current_user.id, movie_id=body.movie_id)
    db.add(like)
    db.commit()
    return {"detail": "Добавлено в избранное"}


@router.delete("/delete")
def remove_favourite(
    body: schemas.FavouriteAdd,
    db:   Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    like = (
        db.query(models.Like)
        .filter(models.Like.user_id == current_user.id, models.Like.movie_id == body.movie_id)
        .first()
    )
    if not like:
        raise HTTPException(status_code=404, detail="Фильм не найден в избранном")

    db.delete(like)
    db.commit()
    return {"detail": "Удалено из избранного"}
