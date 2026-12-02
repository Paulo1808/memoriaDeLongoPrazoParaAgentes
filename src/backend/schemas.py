"""Modelos Pydantic de entrada e saída."""
from pydantic import BaseModel, Field, field_validator


class MemoryIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000, description="Texto da memória")
    category: str = Field(default="geral", min_length=1, max_length=50)

    @field_validator("content", "category")
    @classmethod
    def sem_apenas_espacos(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("não pode ser vazio")
        return v


class MemoryOut(BaseModel):
    id: int
    content: str
    category: str
    created_at: str
    updated_at: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def mensagem_nao_vazia(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("não pode ser vazio")
        return v


class ChatOut(BaseModel):
    reply: str
    memoria: dict[str, int | bool] | None = None
