"""Relata duplicatas por usuário. A aplicação explícita exige uma cópia do SQLite."""
import argparse
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from .fatos import identidade


def duplicatas(conn: sqlite3.Connection) -> dict[int, list[int]]:
    grupos = defaultdict(list)
    for mid, usuario, conteudo in conn.execute(
        "SELECT id, user_id, content FROM memories ORDER BY updated_at DESC, id DESC"
    ):
        grupos[(usuario, identidade(conteudo))].append(mid)
    return {ids[0]: ids[1:] for ids in grupos.values() if len(ids) > 1}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("banco", type=Path)
    parser.add_argument("--aplicar", action="store_true")
    parser.add_argument("--backup", type=Path)
    args = parser.parse_args()
    if args.aplicar and not args.backup:
        parser.error("--aplicar exige --backup com caminho novo e a aplicação parada")
    banco = args.banco.resolve(strict=True).as_uri()
    modo = "rw" if args.aplicar else "ro"
    with closing(sqlite3.connect(f"{banco}?mode={modo}", uri=True)) as conn:
        plano = duplicatas(conn)
        print(json.dumps({"grupos": plano, "duplicatas": sum(map(len, plano.values()))}, indent=2))
        if not args.aplicar or not plano:
            return
        with args.backup.open("xb"), closing(sqlite3.connect(args.backup)) as copia:
            conn.backup(copia)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if duplicatas(conn) != plano:
                raise RuntimeError("O banco mudou. Pare a aplicação e gere uma prévia nova.")
            conn.executemany("DELETE FROM memories WHERE id=?", ((mid,) for ids in plano.values()
                                                                for mid in ids))


if __name__ == "__main__":
    main()
