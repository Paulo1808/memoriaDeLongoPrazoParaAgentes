"""Transforma a saída CSV de uma avaliação em tabelas Markdown e gráficos SVG."""
import argparse
import csv
import json
from pathlib import Path

from eval.scoring import resumir

METRICAS = (
    ("acerto", "Acerto (%)", 100),
    ("desatualizado", "Termo proibido (%)", 100),
    ("tokens_sessao_medio", "Tokens por sessão", 1),
)
CONDICOES = {"A_memoria": "MemoryAI", "B_historico": "Histórico completo"}


def grafico(resumo: dict) -> str:
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="410" '
              'viewBox="0 0 680 410" role="img" aria-label="Comparação no split teste">',
              '<rect width="680" height="410" fill="white"/>',
              '<g font-family="Arial" font-size="15" fill="#162133">']
    for indice, (campo, titulo, escala) in enumerate(METRICAS):
        valores = [resumo[f"{c}/todos"][campo] * escala for c in CONDICOES]
        maximo = 100 if escala == 100 else max(max(valores), 1)
        y = 35 + indice * 125
        partes.append(f'<text x="18" y="{y}" font-weight="bold">{titulo}</text>')
        for linha, (nome, valor, cor) in enumerate(zip(
            CONDICOES.values(), valores, ("#156080", "#754f94"), strict=True
        )):
            topo = y + 10 + linha * 31
            largura = 415 * valor / maximo
            partes.extend([
                f'<text x="18" y="{topo + 17}">{nome}</text>',
                f'<rect x="157" y="{topo}" width="{largura:.1f}" height="22" fill="{cor}"/>',
                f'<text x="{164 + largura:.1f}" y="{topo + 17}">{valor:.1f}</text>',
            ])
    return "\n".join([*partes, "</g></svg>"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pasta", type=Path)
    pasta = ap.parse_args().pasta
    with (pasta / "resultados.csv").open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    for linha in linhas:
        for campo in ("acerto", "desatualizado"):
            linha[campo] = linha[campo] == "True"
        for campo in ("num_sessoes", "tokens_sessao_total", "tokens_prompt"):
            linha[campo] = int(linha[campo])
        linha["latencia_s"] = float(linha["latencia_s"])

    secoes = ["# Resultados da avaliação"]
    revisado = bool(linhas and "esperado" in linhas[0])
    if not revisado:
        secoes.append(
            "\nExecução exploratória. A condição A contou todas as sessões e B apenas a "
            "consulta final. Os custos por sessão têm denominadores de trabalho distintos."
        )
    for split in ("teste", "ajuste"):
        resumo = resumir([linha for linha in linhas if linha["split"] == split])
        if not resumo:
            continue
        (pasta / f"resumo-{split}.json").write_text(
            json.dumps(resumo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        secoes.extend([
            f"\n## {split.title()}\n",
            "| Condição e tipo | N | Acerto | Termo proibido | Tokens/sessão | Latência (s) |",
            "|---|---:|---:|---:|---:|---:|",
        ])
        for grupo, m in resumo.items():
            secoes.append(
                f"| {grupo} | {m['n']} | {m['acerto']:.1%} | {m['desatualizado']:.1%} "
                f"| {m['tokens_sessao_medio']} | {m['latencia_media_s']} |"
            )
        if split == "teste" and revisado and all(f"{c}/todos" in resumo for c in CONDICOES):
            (pasta / "comparacao-teste.svg").write_text(grafico(resumo), encoding="utf-8")
    (pasta / "tabelas.md").write_text("\n".join(secoes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
