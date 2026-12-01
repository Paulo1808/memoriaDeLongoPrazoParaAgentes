"""Acesso ao SQLite: conexão, schema e inicialização."""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'geral',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_memories_user ON memories(user_id);
CREATE INDEX IF NOT EXISTS idx_memories_user_category ON memories(user_id, category);
CREATE TABLE IF NOT EXISTS memory_generation (
    user_id TEXT PRIMARY KEY,
    generation INTEGER NOT NULL
);
"""


@contextmanager
def conectar() -> Iterator[sqlite3.Connection]:
    """Abre uma conexão, faz commit/rollback e FECHA ao final.

    (O `with sqlite3.connect()` padrão só faz commit/rollback e não fecha.)
    """
    conn = sqlite3.connect(config.DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with conectar() as conn:
        conn.executescript(SCHEMA)
        conn.execute("BEGIN IMMEDIATE")
        colunas = {r["name"] for r in conn.execute("PRAGMA table_info(memories)")}
        if "identity" not in colunas:
            conn.execute("ALTER TABLE memories ADD COLUMN identity TEXT")
        # Registros existentes mantêm sua forma original. As escritas novas são únicas.
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_memories_identity "
                     "ON memories(user_id, identity) WHERE identity IS NOT NULL")
