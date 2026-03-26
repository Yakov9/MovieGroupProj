from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from routers import auth, users, movies, favourites, groups, recommendations

app = FastAPI(
    title="Movie Recommendations API",
    version="1.0.0",
)

# Подключаем все роутеры под единым префиксом /api/v1
PREFIX = "/api/v1"
app.include_router(auth.router,        prefix=PREFIX)
app.include_router(users.router,       prefix=PREFIX)
app.include_router(favourites.router,  prefix=PREFIX)
app.include_router(movies.router,      prefix=PREFIX)
app.include_router(groups.router,      prefix=PREFIX)
app.include_router(recommendations.router, prefix=PREFIX)


# Глобальный обработчик непойманных исключений
@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера", "code": 500},
    )


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}
