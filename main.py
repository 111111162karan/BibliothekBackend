import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
from fastapi import FastAPI

import models
from database import engine
from routers import book, loan

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Bibliothek API",
    description="Bibliothek API",
    version="1.0.0",
)
app.include_router(book.router)
app.include_router(loan.router)


@app.get("/")
def root():
    return {"message": "Hello to my World\n Besuche /docs für die Swagger-UI"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
