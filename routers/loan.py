from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from fastapi_restful.cbv import cbv
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

import models
from database import get_db
from models import LoanStatus
from routers.base import BaseAPI, utcnow

LOAN_DAYS = 28

router = APIRouter(prefix="/loans", tags=["Loan"])


class Loan(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bookId: int
    userId: int
    borrowedAt: datetime
    dueDate: datetime
    returnedAt: datetime | None = None
    status: LoanStatus


class CreateLoanRequest(BaseModel):
    bookId: int
    userId: int


class UpdateLoanRequest(BaseModel):
    status: LoanStatus


@cbv(router)
class LoanAPI(BaseAPI):
    db: Session = Depends(get_db)

    @router.get("/", response_model=List[Loan], status_code=200)
    def GetAllLoans(self, active: bool | None = None):
        query = self.db.query(models.DBLoan)
        if active:
            query = query.filter(models.DBLoan.returnedAt.is_(None))
        return query.all()

    @router.post("/", response_model=Loan, status_code=201)
    def CreateLoan(self, data: CreateLoanRequest):
        book = self.get_or_404(self.db, models.DBBook, data.bookId)
        if not book.isAvailable:
            raise HTTPException(status_code=409, detail=f"Das Buch '{book.title}' ist nicht verfügbar")

        now = utcnow()
        loan = models.DBLoan(
            bookId=book.id,
            userId=data.userId,
            borrowedAt=now,
            dueDate=now + timedelta(days=LOAN_DAYS),
            status=LoanStatus.ACTIVE.value,
        )
        book.isAvailable = False
        self.db.add(loan)
        self.db.commit()
        self.db.refresh(loan)
        return loan

    @router.patch("/{id}", response_model=Loan, status_code=200)
    def UpdateLoan(self, id: int, data: UpdateLoanRequest):
        loan = self.get_or_404(self.db, models.DBLoan, id)
        if loan.returnedAt is not None:
            raise HTTPException(status_code=409, detail="Das Buch wurde bereits zurückgegeben")
        if data.status != LoanStatus.RETURNED:
            raise HTTPException(status_code=400, detail="Status kann nur auf 'RETURNED' gesetzt werden")

        loan.status = LoanStatus.RETURNED.value
        loan.returnedAt = utcnow()
        loan.book.isAvailable = True
        self.db.commit()
        self.db.refresh(loan)
        return loan
