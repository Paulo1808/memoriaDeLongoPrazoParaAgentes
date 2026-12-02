"""Camada de acesso a dados: todas as queries SQL ficam aqui."""

from .database import conectar
from .fatos import identidade

COLUNAS = "id, user_id, content, category, created_at, updated_at"


def linhas_usuario(conn, user_id: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        f"SELECT {COLUNAS} FROM memories WHERE user_id = ? ORDER BY id DESC", (user_id,)
    )]


def _geracao(conn, user_id: str) -> int:
    row = conn.execute("SELECT generation FROM memory_generation WHERE user_id = ?", (user_id,)).fetchone()
    return row[0] if row else 0


def geracao(user_id: str) -> int:
    with conectar() as conn:
        return _geracao(conn, user_id)


def _invalidar(conn, user_id: str) -> None:
    conn.execute("INSERT INTO memory_generation VALUES (?, 1) "
                 "ON CONFLICT(user_id) DO UPDATE SET generation = generation + 1", (user_id,))


def _por_id(conn, user_id: str, memory_id: int) -> dict | None:
    row = conn.execute(f"SELECT {COLUNAS} FROM memories WHERE id = ? AND user_id = ?",
                       (memory_id, user_id)).fetchone()
    return dict(row) if row else None


def gravar(conn, user_id: str, content: str, category: str,
           substituir: set[int] | None = None) -> tuple[dict, str]:
    chave = identidade(content)
    atuais = linhas_usuario(conn, user_id)
    equivalentes = [m for m in atuais if identidade(m["content"]) == chave]
    if substituir:
        alvos = [m for m in atuais if m["id"] in substituir]
        if alvos:
            alvo = alvos[-1]
            redundantes = {m["id"] for m in [*alvos, *equivalentes]} - {alvo["id"]}
            remover(conn, user_id, redundantes)
            conn.execute("UPDATE memories SET content=?, category=?, identity=?, "
                         "updated_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",
                         (content, category, chave, alvo["id"], user_id))
            return _por_id(conn, user_id, alvo["id"]), "atualizadas"
    if equivalentes:
        return equivalentes[0], "repetidas"
    cur = conn.execute("INSERT INTO memories (user_id, content, category, identity) VALUES (?, ?, ?, ?)",
                       (user_id, content, category, chave))
    return _por_id(conn, user_id, cur.lastrowid), "adicionadas"


def remover(conn, user_id: str, ids: set[int]) -> int:
    return sum(conn.execute("DELETE FROM memories WHERE id=? AND user_id=?", (mid, user_id)).rowcount
               for mid in ids)


def transacao_memoria(user_id: str, esperada: int, operacao):
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _geracao(conn, user_id) != esperada:
            return None
        return operacao(conn)


def _escape_like(texto: str) -> str:
    """Escapa %, _ e \\ para que sejam buscados literalmente no LIKE."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def criar(user_id: str, content: str, category: str) -> dict:
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        return gravar(conn, user_id, content, category)[0]


def buscar(
    user_id: str,
    q: str = "",
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    sql = f"SELECT {COLUNAS} FROM memories WHERE user_id = ? AND content LIKE ? ESCAPE '\\'"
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
        return _por_id(conn, user_id, memory_id)


def atualizar(user_id: str, memory_id: int, content: str, category: str) -> dict | None:
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _por_id(conn, user_id, memory_id) is None:
            return None
        _invalidar(conn, user_id)
        return gravar(conn, user_id, content, category, {memory_id})[0]


def excluir(user_id: str, memory_id: int) -> bool:
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        alvo = _por_id(conn, user_id, memory_id)
        if alvo is None:
            return False
        chave = identidade(alvo["content"])
        ids = {m["id"] for m in linhas_usuario(conn, user_id) if identidade(m["content"]) == chave}
        _invalidar(conn, user_id)
        return remover(conn, user_id, ids) > 0


def excluir_todas(user_id: str) -> int:
    """Apaga todas as memórias do usuário e devolve quantas foram removidas."""
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        _invalidar(conn, user_id)
        cur = conn.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))
        return cur.rowcount


def excluir_relacionadas(user_id: str, selecionar, preservar=None, validar=None) -> int | None:
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        alvos = [m for m in linhas_usuario(conn, user_id) if selecionar(m)]
        if validar and not validar(alvos):
            return None
        _invalidar(conn, user_id)
        removidas = remover(conn, user_id, {m["id"] for m in alvos})
        if preservar:
            for m in alvos:
                for trecho in preservar(m):
                    gravar(conn, user_id, trecho, m["category"])
        return removidas


def listar_todas(user_id: str) -> list[dict]:
    """Retorna todas as memórias do usuário (sem limite de paginação) para exportação LGPD."""
    with conectar() as conn:
        rows = conn.execute(
            f"SELECT {COLUNAS} FROM memories WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def exportar_estado(user_id: str) -> tuple[int, list[dict]]:
    with conectar() as conn:
        conn.execute("BEGIN")
        return _geracao(conn, user_id), linhas_usuario(conn, user_id)
