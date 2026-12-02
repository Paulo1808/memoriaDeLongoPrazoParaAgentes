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


def ler_csv(pasta: Path) -> list[dict]:
    with (pasta / "resultados.csv").open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def chave(linha: dict) -> tuple[str, str, str]:
    return linha["conversa"], linha["condicao"], linha["pergunta"]


def recompor(base: Path, reteste: Path, destino: Path) -> list[dict]:
    originais = ler_csv(base)
    reexecutadas = ler_csv(reteste)
    novas = {chave(linha): linha for linha in reexecutadas}
    chaves_originais = {chave(linha) for linha in originais}
    if len(novas) != len(reexecutadas) or not novas.keys() <= chaves_originais or not novas:
        raise ValueError("Reteste vazio ou com perguntas que não correspondem ao replay completo.")
    revisadas = [novas.get(chave(linha), linha) for linha in originais]
    destino.mkdir(parents=True, exist_ok=True)
    with (destino / "resultados.csv").open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(revisadas[0]))
        escritor.writeheader()
        escritor.writerows(revisadas)
    proveniencia = {"replay": base.as_posix(), "reteste": reteste.as_posix(),
                    "linhas_reutilizadas": len(originais) - len(novas),
                    "linhas_substituidas": list(novas)}
    (destino / "proveniencia.json").write_text(
        json.dumps(proveniencia, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return revisadas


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
    ap.add_argument("--reteste", type=Path)
    ap.add_argument("--destino", type=Path)
    args = ap.parse_args()
    if bool(args.reteste) != bool(args.destino):
        ap.error("Para recompor, informe --reteste e --destino juntos.")
    pasta = args.destino or args.pasta
    if args.reteste and pasta.resolve() in (args.pasta.resolve(), args.reteste.resolve()):
        ap.error("Use uma pasta nova para preservar os resultados brutos.")
    linhas = recompor(args.pasta, args.reteste, pasta) if args.reteste else ler_csv(pasta)
    for linha in linhas:
        for campo in ("acerto", "desatualizado"):
            linha[campo] = linha[campo] == "True"
        for campo in ("num_sessoes", "tokens_sessao_total", "tokens_prompt"):
            linha[campo] = int(linha[campo])
        linha["latencia_s"] = float(linha["latencia_s"])

    secoes = ["# Resultados da avaliação"]
    if args.reteste:
        secoes.append("\nRelatório recomposto com o reteste indicado em `proveniencia.json`.")
        (pasta / "resumo.json").write_text(
            json.dumps(resumir(linhas), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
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
