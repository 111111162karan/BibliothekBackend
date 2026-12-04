from typing import List

from fastapi import APIRouter, HTTPException, Response
from fastapi.params import Depends
from fastapi_restful.cbv import cbv
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import or_
from sqlalchemy.orm import Session

import models
from database import get_db
from routers.base import BaseAPI


class BookBase(BaseModel):
    isbn: str
    title: str = Field(min_length=1)
    author: str
    publisher: str | None = None
    publishedYear: int | None = None

    @field_validator("isbn")
    @classmethod
    def check_isbn(cls, v: str) -> str:
        if len(v.replace("-", "")) not in (10, 13):
            raise ValueError("ISBN muss 10 oder 13 Zeichen lang sein")
        return v


class CreateBookRequest(BookBase):
    id: int | None = None


class UpdateBookRequest(BookBase):
    pass


class Book(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    isbn: str
    title: str
    author: str
    publisher: str | None = None
    publishedYear: int | None = None
    isAvailable: bool


router = APIRouter(prefix="/books", tags=["Book"])


@cbv(router)
class BookAPI(BaseAPI):
    db: Session = Depends(get_db)

    @router.get("/", response_model=List[Book], status_code=200)
    def GetAllBooks(self, q: str | None = None):
        query = self.db.query(models.DBBook)
        if q:
            query = query.filter(or_(models.DBBook.title.ilike(f"%{q}%"),
                                     models.DBBook.author.ilike(f"%{q}%")))
        return query.all()

    @router.get("/{id}", response_model=Book, status_code=200)
    def GetBookById(self, id: int):
        return self.get_or_404(self.db, models.DBBook, id)

    @router.post("/", response_model=Book, status_code=201)
    def CreateBook(self, book: CreateBookRequest):
        if book.id is not None:
            raise HTTPException(status_code=400, detail="Die ID darf nicht vom Client gesetzt werden")
        db_book = models.DBBook(**book.model_dump(exclude={"id"}), isAvailable=True)
        self.db.add(db_book)
        self.db.commit()
        self.db.refresh(db_book)
        return db_book

    @router.put("/{id}", response_model=Book, status_code=200)
    def UpdateBook(self, id: int, book: UpdateBookRequest):
        db_book = self.get_or_404(self.db, models.DBBook, id)
        for key, value in book.model_dump().items():
            setattr(db_book, key, value)
        self.db.commit()
        self.db.refresh(db_book)
        return db_book

    @router.delete("/{id}", status_code=204)
    def DeleteBook(self, id: int):
        db_book = self.get_or_404(self.db, models.DBBook, id)
        if not db_book.isAvailable:
            raise HTTPException(status_code=409, detail="Das Buch ist aktuell verliehen und kann nicht gelöscht werden")
        self.db.delete(db_book)
        self.db.commit()
        return Response(status_code=204)
