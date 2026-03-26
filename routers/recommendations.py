"""
routers/recommendations.py
Роутер рекомендаций на основном бэке (:8000).
Собирает профили пользователей из БД и обращается к LLM-микросервису (:8001).
"""

import os

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth_users import get_current_user
from database import get_db
import models

load_dotenv()

# Адрес LLM-микросервиса (можно переопределить через .env)
LLM_SERVICE_URL = os.getenv("LLM_SERVICE_URL", "http://localhost:8001")

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


# ── Схемы ответа ──────────────────────────────────────────────────────────────

class RecommendedMovie(BaseModel):
    title:  str
    year:   int | None = None
    genres: list[str]  = []
    reason: str        = ""
    score:  float      = 0.0


class PersonalRecommendResponse(BaseModel):
    items: list[RecommendedMovie]


class GroupRecommendResponse(BaseModel):
    items:         list[RecommendedMovie]
    group_profile: str = ""


# ── Схема тела запроса для групповых рекомендаций ─────────────────────────────

class GroupRecommendRequest(BaseModel):
    group_id: int
    context:  dict | None = None   # опционально: {"time_of_day": "evening"}


# ── Вспомогательная функция ───────────────────────────────────────────────────

def _call_llm_service(payload: dict) -> dict:
    """
    Отправляет запрос к LLM-микросервису.
    Если сервис недоступен — возвращает 503.
    """
    try:
        resp = httpx.post(
            f"{LLM_SERVICE_URL}/recommend",
            json=payload,
            timeout=120,   # нейронка может думать долго
        )
        resp.raise_for_status()
        return resp.json()
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Сервис рекомендаций недоступен. Убедитесь, что recommender_service запущен.",
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка LLM-сервиса: {e.response.text}",
        )


# ── GET /recommendations/personal ─────────────────────────────────────────────

@router.get("/personal", response_model=PersonalRecommendResponse)
def personal_recommendations(
    limit: int = Query(5, ge=1, le=20, description="Сколько фильмов рекомендовать"),
    db:    Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Возвращает персональные рекомендации для текущего пользователя
    на основе его избранных фильмов.
    """
    # Собираем избранные фильмы пользователя из БД
    likes = (
        db.query(models.Like)
        .filter(models.Like.user_id == current_user.id)
        .all()
    )

    if not likes:
        raise HTTPException(
            status_code=400,
            detail="Добавьте хотя бы один фильм в избранное, чтобы получить рекомендации",
        )

    favorite_titles = [like.movie.namefilm for like in likes if like.movie]

    # Формируем запрос к LLM-микросервису
    payload = {
        "group": [
            {
                "user_id":        str(current_user.id),
                "favorite_movies": favorite_titles,
            }
        ],
        "count":    limit,
        "language": "ru",
    }

    data = _call_llm_service(payload)

    # Преобразуем ответ в нашу схему
    items = [
        RecommendedMovie(**rec)
        for rec in data.get("recommendations", [])
    ]
    return PersonalRecommendResponse(items=items)


# ── POST /recommendations/group ───────────────────────────────────────────────

@router.post("/group", response_model=GroupRecommendResponse)
def group_recommendations(
    body: GroupRecommendRequest,
    db:   Session     = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Возвращает рекомендации для всей группы.
    Агрегирует избранные фильмы всех участников и отправляет в LLM.
    """
    # Проверяем, что группа существует
    group = db.query(models.Group).filter(models.Group.id == body.group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    # Проверяем членство текущего пользователя
    membership = (
        db.query(models.UserGroup)
        .filter(
            models.UserGroup.group_id == body.group_id,
            models.UserGroup.user_id  == current_user.id,
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=403, detail="Доступ запрещён")

    # Собираем профили всех участников группы
    members = (
        db.query(models.UserGroup)
        .filter(models.UserGroup.group_id == body.group_id)
        .all()
    )

    group_profiles = []
    for m in members:
        user_likes = (
            db.query(models.Like)
            .filter(models.Like.user_id == m.user_id)
            .all()
        )
        favorite_titles = [like.movie.namefilm for like in user_likes if like.movie]

        # Пропускаем участников без избранного
        if not favorite_titles:
            continue

        group_profiles.append({
            "user_id":         str(m.user_id),
            "favorite_movies": favorite_titles,
        })

    if not group_profiles:
        raise HTTPException(
            status_code=400,
            detail="Ни один участник группы не добавил фильмы в избранное",
        )

    # Формируем запрос к LLM-микросервису
    payload = {
        "group":    group_profiles,
        "count":    5,
        "language": "ru",
    }

    data = _call_llm_service(payload)

    items = [
        RecommendedMovie(**rec)
        for rec in data.get("recommendations", [])
    ]
    return GroupRecommendResponse(
        items=items,
        group_profile=data.get("group_profile", ""),
    )
