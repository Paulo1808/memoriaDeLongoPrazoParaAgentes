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
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

from eval.scoring import corrigir, resumir
from src.backend import config, database, llm
from src.backend.main import app

DADOS = Path(__file__).parent / "data" / "conversas.json"
CHAVE = {"X-API-Key": "eval-key"}
SISTEMA = "Você é um assistente prestativo e responde em português do Brasil."


def condicao_memoria(client: TestClient, conversa: dict, pergunta: str) -> str:
    """A: o sistema real. Cada mensagem passa por /chat (aprende em background)."""
    client.delete("/memories", headers=CHAVE)
    for sessao in conversa["sessoes"]:
        for mensagem in sessao:
            client.post("/chat", json={"message": mensagem}, headers=CHAVE)
    llm.resetar_uso()  # só conta o custo da pergunta
    r = client.post("/chat", json={"message": pergunta}, headers=CHAVE)
    return r.json().get("reply", "") if r.status_code == 200 else f"[erro {r.status_code}]"


def condicao_historico(conversa: dict, pergunta: str) -> str:
    """B (baseline): todas as mensagens do usuário vão no prompt, sem memória."""
    historico = "\n".join(
        f"[sessão {i}] {m}" for i, s in enumerate(conversa["sessoes"], 1) for m in s
    )
    sistema = f"{SISTEMA}\n\nHistórico das conversas anteriores com o usuário:\n{historico}"
    llm.resetar_uso()
    return llm.chat([{"role": "system", "content": sistema}, {"role": "user", "content": pergunta}])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="teste", choices=["ajuste", "teste", "todos"])
    ap.add_argument("--out", default="eval/results")
    args = ap.parse_args()

    conversas = json.loads(DADOS.read_text(encoding="utf-8"))
    if args.split != "todos":
        conversas = [c for c in conversas if c["split"] == args.split]

    os.environ["MEMORYAI_API_KEYS"] = "eval-key:eval"
    config.DB_PATH = tempfile.mktemp(suffix=".db")
    database.init_db()

    linhas: list[dict] = []
    with TestClient(app) as client:
        for conversa in conversas:
            for p in conversa["perguntas"]:
                for condicao in ("A_memoria", "B_historico"):
                    t0 = time.perf_counter()
                    if condicao == "A_memoria":
                        resposta = condicao_memoria(client, conversa, p["pergunta"])
                    else:
                        resposta = condicao_historico(conversa, p["pergunta"])
                    latencia = time.perf_counter() - t0
                    nota = corrigir(resposta, p["esperado"], p["proibido"])
                    linhas.append({
                        "conversa": conversa["id"], "split": conversa["split"],
                        "tipo": p["tipo"], "condicao": condicao, "pergunta": p["pergunta"],
                        "resposta": resposta.replace("\n", " "), **nota,
                        "tokens_prompt": llm.uso["prompt_tokens"],
                        "tokens_resposta": llm.uso["completion_tokens"],
                        "latencia_s": round(latencia, 2),
                    })
                    print(f"{conversa['id']} {condicao:12} {p['tipo']:12} acerto={nota['acerto']}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    resumo = resumir(linhas)
    (out / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(resumo, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()