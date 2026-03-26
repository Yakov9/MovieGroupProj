from pydantic import BaseModel, EmailStr
from typing import Optional


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    surname: str
    name: str
    email: EmailStr
    password: str


class RegisterResponse(BaseModel):
    user_id: int
    email: str
    name: str
    surname: str

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int


# ── Users ─────────────────────────────────────────────────────────────────────

class UserProfile(BaseModel):
    user_id: int
    email: str
    name: str
    surname: str

    model_config = {"from_attributes": True}


class UpdateProfileRequest(BaseModel):
    name:     Optional[str] = None
    surname:  Optional[str] = None
    password: Optional[str] = None


# ── Movies ────────────────────────────────────────────────────────────────────

class GenreOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class MovieShort(BaseModel):
    id: int
    title: str
    year: Optional[int]

    model_config = {"from_attributes": True}


class MovieDetail(BaseModel):
    id: int
    title: str
    year: Optional[int]
    description: Optional[str]
    genres: list[GenreOut] = []

    model_config = {"from_attributes": True}


class MovieListResponse(BaseModel):
    items: list[MovieShort]
    total: int
    page: int


# ── Favourites ────────────────────────────────────────────────────────────────

class FavouriteAdd(BaseModel):
    movie_id: int


class FavouriteListResponse(BaseModel):
    items: list[MovieShort]
    total: int
    page: int


# ── Groups ────────────────────────────────────────────────────────────────────

class GroupCreate(BaseModel):
    name: str


class GroupShort(BaseModel):
    group_id: int
    name: str

    model_config = {"from_attributes": True}


class MemberOut(BaseModel):
    user_id: int
    name: str

    model_config = {"from_attributes": True}


class GroupDetail(BaseModel):
    group_id: int
    name: str
    members: list[MemberOut] = []

    model_config = {"from_attributes": True}


class InviteRequest(BaseModel):
    user_id:  Optional[int]   = None
    email:    Optional[EmailStr] = None
