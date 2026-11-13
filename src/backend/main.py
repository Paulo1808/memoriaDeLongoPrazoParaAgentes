"""Ponto de entrada da API MemoryAI.

Rodar:  uvicorn src.backend.main:app --reload
Docs:   http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import init_db
from .routers import chat, memories


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="MemoryAI",
    description="API de memórias para assistentes de IA (protótipo com SQLite).",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(memories.router)
app.include_router(chat.router)


@app.get("/health", tags=["sistema"])
def health():
    return {"status": "ok"}