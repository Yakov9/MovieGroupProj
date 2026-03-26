from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "user"
    __table_args__ = {"schema": "public"}

    id       = Column(Integer, primary_key=True, index=True)
    surname  = Column(String)
    name     = Column(String)
    email    = Column(String, unique=True, index=True)
    password = Column(String)          # хранится bcrypt-хэш
    datareg  = Column(Date)

    likes    = relationship("Like", back_populates="user")
    groups   = relationship("UserGroup", back_populates="user")


class Movie(Base):
    __tablename__ = "movie"
    __table_args__ = {"schema": "public"}

    id          = Column(Integer, primary_key=True, index=True)
    namefilm    = Column(String)
    year        = Column(Integer)
    description = Column(String)

    genres = relationship("MovieGenre", back_populates="movie")
    likes  = relationship("Like", back_populates="movie")


class Genre(Base):
    __tablename__ = "genre"
    __table_args__ = {"schema": "public"}

    id    = Column(Integer, primary_key=True, index=True)
    nameg = Column(String)

    movies = relationship("MovieGenre", back_populates="genre")


class MovieGenre(Base):
    __tablename__ = "moviegenre"
    __table_args__ = {"schema": "public"}

    id       = Column(Integer, primary_key=True, index=True)
    movie_id = Column(Integer, ForeignKey("public.movie.id"))
    genre_id = Column(Integer, ForeignKey("public.genre.id"))

    movie = relationship("Movie", back_populates="genres")
    genre = relationship("Genre", back_populates="movies")


class Like(Base):
    __tablename__ = "like"
    __table_args__ = {"schema": "public"}

    id       = Column(Integer, primary_key=True, index=True)
    user_id  = Column(Integer, ForeignKey("public.user.id"))
    movie_id = Column(Integer, ForeignKey("public.movie.id"))

    user  = relationship("User", back_populates="likes")
    movie = relationship("Movie", back_populates="likes")


class Group(Base):
    __tablename__ = "group"
    __table_args__ = {"schema": "public"}

    id           = Column(Integer, primary_key=True, index=True)
    name         = Column(String)
    data_registr = Column(Date)

    members = relationship("UserGroup", back_populates="group")


class UserGroup(Base):
    __tablename__ = "usergroup"
    __table_args__ = {"schema": "public"}

    id       = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("public.group.id"))
    user_id  = Column(Integer, ForeignKey("public.user.id"))

    group = relationship("Group", back_populates="members")
    user  = relationship("User", back_populates="groups")
