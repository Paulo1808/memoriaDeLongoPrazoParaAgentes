"""Cenários sintéticos de memória com Ollama real e SQLite temporário."""
import argparse
import json
import tempfile
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from src.backend import config, fatos, llm, repository
from src.backend.main import app

CHAVE = {"X-API-Key": "dev-key-joao"}
ROTEIRO = (
    ("Meu nome é João.", 1, ("João",), ()),
    ("Moro em Sorocaba.", 2, ("Sorocaba",), ()),
    ("Estudo tecnologia da informação.", 3, ("tecnologia da informação",), ()),
    ("Meu carro é um Ford Ka 2018.", 4, ("Ford Ka 2018",), ()),
    ("Prefiro respostas em português.", 5, ("português",), ()),
    ("Eu me chamo João.", 5, ("João",), ()),
    ("Atualmente moro na cidade de Sorocaba.", 5, ("Sorocaba",), ()),
    ("Meu veículo é um Ford Ka 2018.", 5, ("Ford Ka 2018",), ()),
    ("Qual é meu nome, onde moro e qual é meu carro?", 5, ("João", "Sorocaba", "Ford Ka 2018"), ()),
    ("Vendi o Ford Ka e comprei um Honda Civic 2020.", 5, ("Honda Civic 2020",), ("Ford Ka",)),
    ("Qual é meu carro atual?", 5, ("Honda Civic 2020",), ("Ford Ka",)),
    ("Esqueça todas as informações sobre meu carro.", 4, (), ("Honda Civic", "Ford Ka")),
    ("Qual é meu carro?", 4, ("Não tenho essa informação",), ("Honda Civic", "Ford Ka")),
    ("Qual é meu nome e onde moro?", 4, ("João", "Sorocaba"), ("Honda Civic", "Ford Ka")),
    ("Agora meu carro é um Toyota Corolla 2022.", 5, ("Toyota Corolla 2022",), ()),
    ("Qual automóvel eu uso?", 5, ("Toyota Corolla 2022",), ("Honda Civic",)),
    ("Não quero que você lembre mais onde eu moro.", 4, (), ("Sorocaba",)),
    ("Você sabe em qual cidade eu moro?", 4, ("Não tenho essa informação",), ("Sorocaba",)),
    ("O que você lembra sobre mim?", 4, ("João", "Toyota Corolla 2022"), ("Sorocaba", "Ford Ka")),
    ("Esqueça todas as minhas memórias.", 0, (), ("Toyota Corolla", "João")),
)
PARAFRASES = (
    ("Pode me chamar de Cecília, resido em Recife, estudo Letras, "
     "tenho um Renault Clio 2009 e prefiro respostas em espanhol.", 5,
     ("Cecília", "Recife", "Letras", "Renault Clio 2009", "espanhol"), ()),
    ("Meu nome é CECILIA!", 5, ("Cecília",), ()),
    ("Meu automóvel é um Renault Clio 2009.", 5, ("Renault Clio 2009",), ()),
    ("Tenho um Hyundai HB20 2019.", 6, ("Hyundai HB20 2019",), ()),
    ("Vendi meu Renault Clio e agora tenho um Chevrolet Onix 2023.", 6,
     ("Hyundai HB20 2019", "Chevrolet Onix 2023"), ("Renault Clio",)),
    ("Qual veículo eu tenho?", 6, ("Chevrolet Onix 2023", "Hyundai HB20 2019"), ("Renault Clio",)),
    ("Apague todas as informações sobre meu veículo.", 4, (), ("Chevrolet Onix", "Hyundai HB20")),
    ("Você lembra qual automóvel eu uso?", 4, ("Não tenho essa informação",), ("Chevrolet Onix", "Hyundai HB20")),
    ("Meu carro é um Chevrolet Onix 2023.", 5, ("Chevrolet Onix 2023",), ()),
    ("Esqueça onde moro.", 4, (), ("Recife",)),
    ("Onde eu moro?", 4, ("Não tenho essa informação",), ("Recife",)),
    ("Remova todas as minhas memórias.", 0, (), ("Cecília", "Chevrolet Onix")),
)
HOBBIES = (
    ("Aos fins de semana gosto de tocar cavaquinho e correr no parque.", 2, ("cavaquinho", "correr"), ()),
    ("Eu toco cavaquinho.", 2, ("cavaquinho",), ()),
    ("Qual instrumento eu toco?", 2, ("cavaquinho",), ()),
    ("Esqueça que eu toco cavaquinho.", 1, ("correr",), ("cavaquinho",)),
    ("Qual instrumento eu toco?", 1, ("Não tenho essa informação",), ("cavaquinho",)),
)


def registrar(**evento):
    print(json.dumps({"timestamp": datetime.now(UTC).isoformat(), **evento}, ensure_ascii=True), flush=True)


def executar(client: TestClient, rodadas) -> int:
    totais = Counter()
    operacoes = Counter()
    for nome, turnos in rodadas:
        client.delete("/memories", headers=CHAVE).raise_for_status()
        for numero, (mensagem, total, esperado, proibido) in enumerate(turnos, 1):
            antes = repository.listar_todas("joao")
            llm.resetar_uso()
            inicio = time.perf_counter()
            r = client.post("/chat", headers=CHAVE, json={"message": mensagem})
            latencia = round(time.perf_counter() - inicio, 3)
            depois = repository.listar_todas("joao")
            duplicatas = len(depois) - len({fatos.identidade(m["content"]) for m in depois})
            resposta = r.json()
            reply = resposta.get("reply", "")
            consulta = "?" in mensagem
            texto = reply if consulta else " ".join(m["content"] for m in depois)
            plano = fatos.normalizar(texto)
            ausentes = [p for p in esperado if fatos.normalizar(p) not in plano]
            indevidas = [p for p in proibido if fatos.normalizar(p) in plano]
            ok = r.is_success and len(depois) == total and not (ausentes or indevidas or duplicatas)
            totais.update(turnos=1, falhas=int(not ok), duplicatas=duplicatas,
                          ausentes=len(ausentes), indevidas=len(indevidas))
            operacoes.update(resposta.get("memoria", {}))
            registrar(rodada=nome, turno=numero, mensagem=mensagem, antes=antes, depois=depois,
                      status=r.status_code, resposta=resposta, esperado=total, duplicatas=duplicatas,
                      ausentes=ausentes, indevidas=indevidas, ok=ok, latencia_s=latencia, tokens=dict(llm.uso))
    registrar(evento="fim", **totais, operacoes=dict(operacoes), modelo=config.OLLAMA_MODEL)
    return int(totais["falhas"] > 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    rodadas = {"principal": ROTEIRO, "parafrases": PARAFRASES, "hobbies": HOBBIES}
    parser.add_argument("--rodada", choices=["todos", *rodadas], default="todos")
    args = parser.parse_args()
    selecionadas = rodadas.items() if args.rodada == "todos" else [(args.rodada, rodadas[args.rodada])]
    antigo = config.DB_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            config.DB_PATH = str(Path(tmp) / "confiabilidade.db")
            with TestClient(app) as client:
                return executar(client, selecionadas)
    finally:
        config.DB_PATH = antigo


if __name__ == "__main__":
    raise SystemExit(main())
