"""Correção automática das respostas e agregação das métricas (sem depender do LLM)."""
import unicodedata
from collections import defaultdict


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")


def corrigir(resposta: str, esperado: list[str], proibido: list[str]) -> dict:
    """Acerto = todos os termos `esperado` aparecem e nenhum `proibido` aparece.

    `desatualizado` = a resposta trouxe um termo proibido (fato antigo ou apagado).
    """
    r = normalizar(resposta)
    faltando = [t for t in esperado if normalizar(t) not in r]
    vazou = [t for t in proibido if normalizar(t) in r]
    return {"acerto": not faltando and not vazou, "desatualizado": bool(vazou)}


def resumir(linhas: list[dict]) -> dict:
    """Agrupa por condição e por tipo de pergunta."""
    grupos: dict[tuple, list[dict]] = defaultdict(list)
    for linha in linhas:
        grupos[(linha["condicao"], "todos")].append(linha)
        grupos[(linha["condicao"], linha["tipo"])].append(linha)
    resumo = {}
    for (condicao, tipo), itens in sorted(grupos.items()):
        n = len(itens)
        tokens_sessao_medios = [
            (i.get("tokens_sessao_total", i["tokens_prompt"]) / max(i.get("num_sessoes", 1), 1))
            for i in itens
        ]
        resumo[f"{condicao}/{tipo}"] = {
            "n": n,
            "acerto": round(sum(i["acerto"] for i in itens) / n, 3),
            "desatualizado": round(sum(i["desatualizado"] for i in itens) / n, 3),
            "tokens_prompt_medio": round(sum(i["tokens_prompt"] for i in itens) / n, 1),
            "tokens_sessao_medio": round(sum(tokens_sessao_medios) / n, 1),
            "latencia_media_s": round(sum(i["latencia_s"] for i in itens) / n, 2),
        }
    return resumo