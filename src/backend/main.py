import sqlite3
from contextlib import contextmanager
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="MemoryAI")

DB_PATH = "memorias.db"


@contextmanager
def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()  # agora fecha de verdade


def init_db():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'geral',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_user ON memories(user_id)"
        )


init_db()


# --- Autenticação -----------------------------------------------------------
# Exemplo simples. Em produção use JWT/OAuth e derive o user_id do token.
API_KEYS = {"chave-secreta-do-joao": "joao"}  # troque por banco/env


def usuario_atual(x_api_key: str = Header(...)) -> str:
    user_id = API_KEYS.get(x_api_key)
    if not user_id:
        raise HTTPException(401, "Chave de API inválida")
    return user_id


# --- Schemas ----------------------------------------------------------------
class MemoryIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    category: str = Field(default="geral", min_length=1, max_length=50)


class MemoryOut(MemoryIn):
    id: int
    created_at: str
    updated_at: str


def escape_like(texto: str) -> str:
    return (texto.replace("\\", "\\\\")
                 .replace("%", "\\%")
                 .replace("_", "\\_"))


# --- Rotas ------------------------------------------------------------------
@app.post("/memories", response_model=MemoryOut, status_code=201)
def salvar(memoria: MemoryIn, user_id: str = Depends(usuario_atual)):
    with conectar() as conn:
        cur = conn.execute(
            "INSERT INTO memories (user_id, content, category) VALUES (?, ?, ?)",
            (user_id, memoria.content, memoria.category),
        )
        row = conn.execute(
            "SELECT * FROM memories WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


@app.get("/memories", response_model=list[MemoryOut])
def buscar(
    q: str = "",
    category: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(usuario_atual),
):
    sql = "SELECT * FROM memories WHERE user_id = ? AND content LIKE ? ESCAPE '\\'"
    params: list = [user_id, f"%{escape_like(q)}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"
    params += [limit, offset]

    with conectar() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


@app.put("/memories/{memory_id}", response_model=MemoryOut)
def atualizar(memory_id: int, memoria: MemoryIn,
              user_id: str = Depends(usuario_atual)):
    with conectar() as conn:
        cur = conn.execute(
            """UPDATE memories
               SET content = ?, category = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ? AND user_id = ?""",
            (memoria.content, memoria.category, memory_id, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Memória não encontrada")
        row = conn.execute(
            "SELECT * FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        return dict(row)


@app.delete("/memories/{memory_id}", status_code=204)
def excluir(memory_id: int, user_id: str = Depends(usuario_atual)):
    with conectar() as conn:
        cur = conn.execute(
            "DELETE FROM memories WHERE id = ? AND user_id = ?",
            (memory_id, user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Memória não encontrada")


@app.delete("/memories", status_code=204)
def esquecer_tudo(user_id: str = Depends(usuario_atual)):
    with conectar() as conn:
        conn.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))