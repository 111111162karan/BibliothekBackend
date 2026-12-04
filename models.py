import enum

from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class LoanStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"


class DBBook(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    isbn = Column(String, unique=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)
    publisher = Column(String, nullable=True)
    publishedYear = Column(Integer, nullable=True)
    isAvailable = Column(Boolean, default=True)

    loans = relationship("DBLoan", back_populates="book", cascade="all, delete-orphan")


class DBLoan(Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True)
    bookId = Column(Integer, ForeignKey("books.id"), nullable=False)
    userId = Column(Integer, nullable=False)
    borrowedAt = Column(DateTime, nullable=False)
    dueDate = Column(DateTime, nullable=False)
    returnedAt = Column(DateTime, nullable=True)
    status = Column(String, default=LoanStatus.ACTIVE.value)

    book = relationship("DBBook", back_populates="loans")
