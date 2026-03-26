from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from auth_users import get_current_user
import models
import schemas

router = APIRouter(prefix="/movies", tags=["movies"])


@router.get("", response_model=schemas.MovieListResponse)
def list_movies(
    page:     int            = Query(1, ge=1),
    limit:    int            = Query(20, ge=1, le=100),
    genre:    str | None     = Query(None, description="Название жанра для фильтрации"),
    db:       Session        = Depends(get_db),
    _:        models.User    = Depends(get_current_user),   # просто проверяем авторизацию
):
    query = db.query(models.Movie)

    # Если передан жанр — фильтруем через связанные таблицы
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
        schemas.MovieDetail(id=m.id, title=m.namefilm, year=m.year, description=m.description,
            genres=[
            schemas.GenreOut(
                id=mg.genre.id,
                name=mg.genre.nameg
            )
            for mg in m.genres if mg.genre
        ])
        for m in movies
    ]
    print("1323412")
    return schemas.MovieListResponse(items=items, total=total, page=page)


@router.get("/{movie_id}", response_model=schemas.MovieDetail)
def get_movie(
    movie_id: int,
    db:       Session     = Depends(get_db),
    _:        models.User = Depends(get_current_user),
):
    movie = db.query(models.Movie).filter(models.Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    genres = [
        schemas.GenreOut(id=mg.genre.id, name=mg.genre.nameg)
        for mg in movie.genres
        if mg.genre
    ]

    return schemas.MovieDetail(
        id          = movie.id,
        title       = movie.namefilm,
        year        = movie.year,
        description = movie.description,
        genres      = genres,
    )
