"""Avaliação experimental: memória extraída (A) x histórico completo no prompt (B).

Uso (com o Ollama rodando):
    python -m eval.run_eval --split teste

Gera eval/results/resultados.csv e eval/results/resumo.json.
Roda o sistema em processo (TestClient + banco temporário), então não exige a API no ar.
"""
import argparse
import csv
import json
import os
import shutil
import sqlite3
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from eval.scoring import corrigir, resumir
from src.backend import config, database, llm
from src.backend.main import app
from src.backend.routers.chat import SISTEMA

DADOS = Path(__file__).parent / "data" / "conversas.json"
CHAVE = {"X-API-Key": "eval-key"}


def log(evento: str, **dados) -> None:
    print(json.dumps({"timestamp": datetime.now(UTC).isoformat(), "evento": evento, **dados},
                     ensure_ascii=True), flush=True)


def total_tokens(uso: dict) -> int:
    return uso["prompt_tokens"] + uso["completion_tokens"]


def _checkpoint_sqlite(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()


def _limpar_wal(db_path: Path) -> None:
    for sufixo in ("-wal", "-shm"):
        aux = Path(f"{db_path}{sufixo}")
        if aux.exists():
            aux.unlink()


def preparar_memoria(
    client: TestClient, conversa: dict, db_path: Path, snapshot_path: Path
) -> tuple[dict, float]:
    """Executa as sessões de aprendizado uma única vez por conversa e salva snapshot do banco."""
    client.delete("/memories", headers=CHAVE).raise_for_status()
    llm.resetar_uso()
    t0 = time.perf_counter()
    for numero, sessao in enumerate(conversa["sessoes"], 1):
        inicio = total_tokens(llm.uso)
        respostas = []
        operacoes = []
        for mensagem in sessao:
            r = client.post("/chat", json={"message": mensagem}, headers=CHAVE)
            dados = r.raise_for_status().json()
            respostas.append(dados["reply"])
            operacoes.append(dados.get("memoria", {}))
        memorias = client.get("/memories", headers=CHAVE).raise_for_status().json()
        log("sessao", conversa=conversa["id"], condicao="A_memoria", numero=numero,
            entradas=sessao, respostas=respostas, memorias=memorias, operacoes=operacoes,
            tokens=total_tokens(llm.uso) - inicio)
    latencia_aprendizado = time.perf_counter() - t0
    uso_aprendizado = dict(llm.uso)
    _checkpoint_sqlite(db_path)
    shutil.copy2(db_path, snapshot_path)
    return uso_aprendizado, latencia_aprendizado


def consultar_memoria(
    client: TestClient,
    pergunta: str,
    uso_aprendizado: dict,
    db_path: Path,
    snapshot_path: Path,
) -> tuple[str, dict]:
    """Restaura o snapshot pós-sessões e faz a pergunta mantendo isolamento entre perguntas."""
    _limpar_wal(db_path)
    shutil.copy2(snapshot_path, db_path)
    llm.resetar_uso()
    r = client.post("/chat", json={"message": pergunta}, headers=CHAVE)
    uso_pergunta = dict(llm.uso)
    resposta = r.raise_for_status().json()["reply"]
    metricas_uso = {
        "tokens_prompt": uso_pergunta["prompt_tokens"],
        "tokens_resposta": uso_pergunta["completion_tokens"],
        "tokens_sessao_total": (
            uso_aprendizado["prompt_tokens"]
            + uso_aprendizado["completion_tokens"]
            + uso_pergunta["prompt_tokens"]
            + uso_pergunta["completion_tokens"]
        ),
    }
    return resposta, metricas_uso


def preparar_historico(conversa: dict) -> tuple[list[dict], int]:
    historico = [{"role": "system", "content": SISTEMA}]
    llm.resetar_uso()
    for numero, sessao in enumerate(conversa["sessoes"], 1):
        inicio = total_tokens(llm.uso)
        respostas = []
        for mensagem in sessao:
            historico.append({"role": "user", "content": mensagem})
            resposta = llm.chat(historico)
            historico.append({"role": "assistant", "content": resposta})
            respostas.append(resposta)
        log("sessao", conversa=conversa["id"], condicao="B_historico", numero=numero,
            entradas=sessao, respostas=respostas, tokens=total_tokens(llm.uso) - inicio)
    return historico, total_tokens(llm.uso)


def condicao_historico(historico: list[dict], tokens_anteriores: int,
                       pergunta: str) -> tuple[str, dict]:
    llm.resetar_uso()
    resposta = llm.chat([*historico, {"role": "user", "content": pergunta}])
    metricas_uso = {
        "tokens_prompt": llm.uso["prompt_tokens"],
        "tokens_resposta": llm.uso["completion_tokens"],
        "tokens_sessao_total": tokens_anteriores + total_tokens(llm.uso),
    }
    return resposta, metricas_uso


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="teste", choices=["ajuste", "teste", "todos"])
    ap.add_argument("--out", default="eval/results")
    ap.add_argument("--conversa", help="Executa uma conversa isoladamente para reprodução de falhas")
    ap.add_argument("--condicao", choices=["A_memoria", "B_historico"],
                    help="Executa apenas uma das condições na reprodução de falhas")
    args = ap.parse_args()
    condicoes = (args.condicao,) if args.condicao else ("A_memoria", "B_historico")
    log("inicio", split=args.split, modelo=config.OLLAMA_MODEL,
        conversa=args.conversa, condicoes=condicoes)

    conversas = json.loads(DADOS.read_text(encoding="utf-8"))
    if args.split != "todos":
        conversas = [c for c in conversas if c["split"] == args.split]
    if args.conversa:
        conversas = [c for c in conversas if c["id"] == args.conversa]

    if not conversas:
        print("Nenhuma conversa encontrada para o split informado.")
        return

    db_anterior = config.DB_PATH
    chaves_anteriores = os.environ.get("MEMORYAI_API_KEYS")
    linhas: list[dict] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "eval.db"
        snapshot_path = Path(tmpdir) / "eval_snapshot.db"
        try:
            os.environ["MEMORYAI_API_KEYS"] = "eval-key:eval"
            config.DB_PATH = str(db_path)
            database.init_db()

            with TestClient(app) as client:
                for conversa in conversas:
                    num_sessoes = len(conversa["sessoes"])
                    if "A_memoria" in condicoes:
                        uso_aprendizado, _ = preparar_memoria(client, conversa, db_path, snapshot_path)
                    if "B_historico" in condicoes:
                        historico, tokens_anteriores = preparar_historico(conversa)
                    for p in conversa["perguntas"]:
                        for condicao in condicoes:
                            t0 = time.perf_counter()
                            if condicao == "A_memoria":
                                resposta, uso = consultar_memoria(
                                    client,
                                    p["pergunta"],
                                    uso_aprendizado,
                                    db_path,
                                    snapshot_path,
                                )
                            else:
                                resposta, uso = condicao_historico(
                                    historico, tokens_anteriores, p["pergunta"]
                                )
                            latencia = time.perf_counter() - t0
                            nota = corrigir(resposta, p["esperado"], p["proibido"])
                            linhas.append({
                                "conversa": conversa["id"],
                                "split": conversa["split"],
                                "num_sessoes": num_sessoes + 1,
                                "tipo": p["tipo"],
                                "condicao": condicao,
                                "pergunta": p["pergunta"],
                                "resposta": resposta.replace("\n", " "),
                                "esperado": json.dumps(p["esperado"], ensure_ascii=False),
                                "proibido": json.dumps(p["proibido"], ensure_ascii=False),
                                **nota,
                                **uso,
                                "latencia_s": round(latencia, 2),
                            })
                            log("consulta", **linhas[-1])
        finally:
            config.DB_PATH = db_anterior
            if chaves_anteriores is None:
                os.environ.pop("MEMORYAI_API_KEYS", None)
            else:
                os.environ["MEMORYAI_API_KEYS"] = chaves_anteriores

    if not linhas:
        print("Nenhuma pergunta avaliada.")
        return

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    resumo = resumir(linhas)
    (out / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), "utf-8")
    log("fim", perguntas=len(linhas), out=str(out))


if __name__ == "__main__":
    main()
