"""Camada de acesso a dados: todas as queries SQL ficam aqui."""

from .database import conectar


def _escape_like(texto: str) -> str:
    """Escapa %, _ e \\ para que sejam buscados literalmente no LIKE."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def criar(user_id: str, content: str, category: str) -> dict:
    with conectar() as conn:
        cur = conn.execute(
            "INSERT INTO memories (user_id, content, category) VALUES (?, ?, ?)",
            (user_id, content, category),
        )
        row = conn.execute("SELECT * FROM memories WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def buscar(
    user_id: str,
    q: str = "",
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    sql = "SELECT * FROM memories WHERE user_id = ? AND content LIKE ? ESCAPE '\\'"
    params: list = [user_id, f"%{_escape_like(q)}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    with conectar() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def obter(user_id: str, memory_id: int) -> dict | None:
    with conectar() as conn:
        row = conn.execute(
            "SELECT * FROM memories WHERE id = ? AND user_id = ?", (memory_id, user_id)
        ).fetchone()
        return dict(row) if row else None


def atualizar(user_id: str, memory_id: int, content: str, category: str) -> dict | None:
    with conectar() as conn:
        cur = conn.execute(
            """UPDATE memories
               SET content = ?, category = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ? AND user_id = ?""",
            (content, category, memory_id, user_id),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return dict(row)


def excluir(user_id: str, memory_id: int) -> bool:
    with conectar() as conn:
        cur = conn.execute(
            "DELETE FROM memories WHERE id = ? AND user_id = ?", (memory_id, user_id)
        )
        return cur.rowcount > 0


def excluir_todas(user_id: str) -> int:
    """Apaga todas as memórias do usuário e devolve quantas foram removidas."""
    with conectar() as conn:
        cur = conn.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))
        return cur.rowcount


def listar_todas(user_id: str) -> list[dict]:
    """Retorna todas as memórias do usuário (sem limite de paginação) para exportação LGPD."""
    with conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM memories WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]