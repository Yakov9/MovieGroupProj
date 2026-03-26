import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# create_engine — создаёт пул соединений с БД
engine = create_engine(DATABASE_URL)

# SessionLocal — фабрика сессий. Каждый запрос получит свою сессию.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Базовый класс для всех моделей
class Base(DeclarativeBase):
    pass


# Dependency — зависимость для FastAPI.
# Открывает сессию на время запроса, закрывает после.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
