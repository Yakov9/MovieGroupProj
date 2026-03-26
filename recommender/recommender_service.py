"""
recommender_service.py
Запускать отдельно: uvicorn recommender_service:app --port 8001

Микросервис принимает POST /recommend с профилями пользователей
и возвращает список рекомендованных фильмов от Qwen3 через OpenRouter.
"""

import json
import os
import re
import sys
from typing import Any

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

load_dotenv()

# ── Конфигурация ──────────────────────────────────────────────────────────────

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL     = "https://openrouter.ai/api/v1/chat/completions"
MODEL              = "qwen/qwen3-8b"
DEFAULT_COUNT      = 5

# ── Pydantic-схемы запроса/ответа ─────────────────────────────────────────────

class UserPreferences(BaseModel):
    user_id: str | int
    favorite_movies: list[str]


class RecommendRequest(BaseModel):
    group: list[UserPreferences]
    count: int = DEFAULT_COUNT
    language: str = "ru"   # "ru" | "en"


class MovieRecommendation(BaseModel):
    title: str
    year:  int | None  = None
    genres: list[str]  = []
    reason: str        = ""
    score:  float      = 0.0


class RecommendResponse(BaseModel):
    recommendations: list[MovieRecommendation]
    group_profile:   str  = ""
    meta:            dict = {}


# ── Вспомогательные функции ───────────────────────────────────────────────────

OUTPUT_SCHEMA = """
{
  "recommendations": [
    {
      "title": "...",
      "year": 2024,
      "genres": ["..."],
      "reason": "...",
      "score": 0.95
    }
  ],
  "group_profile": "...",
  "meta": {}
}
"""


def build_prompt(group: list[UserPreferences], count: int, language: str) -> str:
    users_block = ""
    for user in group:
        movies = ", ".join(user.favorite_movies)
        users_block += f"- user {user.user_id}: {movies}\n"

    lang_instruction = (
        "ОТВЕЧАЙ ТОЛЬКО НА РУССКОМ ЯЗЫКЕ"
        if language == "ru"
        else "Reply ONLY in English."
    )

    return f"""You are an expert movie recommendation system for groups.

A group of people wants to watch a movie together. Here are their favorite movies:

{users_block}
Your task:
1. Analyze the tastes of ALL group members.
2. Find common patterns: genres, directors, themes, mood.
3. Recommend exactly {count} movies that the WHOLE GROUP would enjoy.
4. Do NOT recommend movies already listed by any user.
5. {lang_instruction}

Respond ONLY with valid JSON (no markdown, no code blocks, no extra text):
{OUTPUT_SCHEMA}

"score" must reflect how well the recommendation fits the ENTIRE group (0.0–1.0).
ОТВЕЧАЙ ТОЛЬКО НА РУССКОМ!!!
"""


def call_openrouter(prompt: str) -> str:
    """Отправляет промпт в OpenRouter, возвращает сырой текст ответа."""
    if not OPENROUTER_API_KEY:
        raise EnvironmentError("OPENROUTER_API_KEY не задан в .env")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://movie-group-recommender.local",
        "X-Title": "Movie Group Recommender",
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "extra_body": {"thinking": {"type": "disabled"}},
        "temperature": 0.7,
        "max_tokens": 2048,
    }

    resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=90)
    if resp.status_code != 200:
        raise RuntimeError(f"OpenRouter error {resp.status_code}: {resp.text}")

    try:
        return resp.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Неожиданный формат ответа: {resp.json()}") from e


def parse_json_response(raw: str) -> dict:
    """Вытаскивает JSON из ответа модели, даже если он обёрнут в markdown."""
    cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()
    match   = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError(f"JSON не найден в ответе: {raw[:300]}")
    return json.loads(match.group())


# ── FastAPI приложение ────────────────────────────────────────────────────────

app = FastAPI(title="LLM Recommender Microservice", version="1.0.0")


@app.post("/recommend", response_model=RecommendResponse)
def recommend(req: RecommendRequest):
    """
    Принимает группу пользователей с их любимыми фильмами,
    возвращает список рекомендаций от Qwen3.
    """
    if not req.group:
        raise HTTPException(status_code=400, detail="Группа не может быть пустой")

    for user in req.group:
        if not user.favorite_movies:
            raise HTTPException(
                status_code=400,
                detail=f"У пользователя {user.user_id} нет фильмов в списке"
            )

    total_movies = sum(len(u.favorite_movies) for u in req.group)
    print(
        f"[INFO] Группа: {len(req.group)} чел., фильмов: {total_movies}, "
        f"запрос к {MODEL}...",
        file=sys.stderr,
    )

    try:
        prompt      = build_prompt(req.group, req.count, req.language)
        raw         = call_openrouter(prompt)
        parsed      = parse_json_response(raw)
    except EnvironmentError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=f"Ошибка LLM: {e}")

    # Добавляем мета
    parsed.setdefault("meta", {})
    parsed["meta"].update({
        "users_count":        len(req.group),
        "total_input_movies": total_movies,
        "model":              MODEL,
    })

    return parsed


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL}
