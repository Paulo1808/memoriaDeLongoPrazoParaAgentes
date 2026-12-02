"""Regressões determinísticas. A avaliação real fica em eval/confiabilidade.py."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event

import pytest
from fastapi.testclient import TestClient

from src.backend import database, llm, manter_memorias, repository
from src.backend.main import app
from src.backend.manter_memorias import duplicatas

JOAO = {"X-API-Key": "dev-key-joao"}
MARIA = {"X-API-Key": "dev-key-maria"}


@pytest.fixture(autouse=True)
def modelo(monkeypatch):
    def responder(mensagens, json_mode=False, temperature=0.7):
        return '{"operacoes":[]}' if json_mode else "Você mora em Marte e possui um Celta."

    monkeypatch.setattr(llm, "chat", responder)


def enviar(client, texto, headers=JOAO):
    return client.post("/chat", json={"message": texto}, headers=headers).raise_for_status().json()


def conteudos(usuario="joao"):
    return [r["content"] for r in repository.listar_todas(usuario)]


def test_fatos_atomicos_parafrases_e_acentos(client):
    r = enviar(client, "Meu nome é João, moro em Sorocaba, estudo tecnologia da informação, "
               "tenho um Ford Ka 2018 e prefiro respostas em português.")
    assert r["memoria"] == {"adicionadas": 5}
    for frase in ("Meu nome é João.", "Eu me chamo JOAO!!", "Pode me chamar de João.",
                  "Já te falei que meu nome é João.", "Estudo TI.",
                  "Atualmente moro na cidade de Sorocaba.", "Meu veículo é um Ford Ka 2018."):
        assert enviar(client, frase)["memoria"] == {"repetidas": 1}
    assert len(conteudos()) == 5
    resposta = enviar(client, "Qual é meu nome, onde moro e qual é meu carro?")["reply"]
    assert all(p in resposta for p in ("João", "Sorocaba", "Ford Ka 2018"))
    assert "Marte" not in resposta


def test_atualizacao_especifica_preserva_fatos_e_persiste(client):
    for entrada in ("Meu carro é um Ford Ka 2018.", "Tenho um Renault Kwid 2023.",
                    "Moro em Itu.", "Trabalho na Padaria Azul.", "Estudo Direito.",
                    "Estudo Espanhol.", "Prefiro respostas em francês."):
        enviar(client, entrada)
    for entrada in ("Vendi meu Ford Ka e agora tenho um Honda Civic 2020.",
                    "Me mudei de Itu para Santos.", "Agora trabalho na Oficina Central.",
                    "Troquei o curso de Direito por Letras.", "Prefiro respostas em português."):
        assert enviar(client, entrada)["memoria"] == {"atualizadas": 1}
    assert enviar(client, "Meu automóvel é um Honda Civic 2020.")["memoria"] == {"repetidas": 1}
    with TestClient(app) as reiniciado:
        resposta = enviar(reiniciado, "Qual veículo eu tenho?")["reply"]
    assert "Honda Civic 2020" in resposta and "Renault Kwid 2023" in resposta
    assert "Ford Ka" not in resposta
    textos = " ".join(conteudos())
    assert all(p in textos for p in ("Santos", "Oficina Central", "Letras", "Espanhol", "português"))
    assert all(p not in textos for p in ("Itu", "Padaria Azul", "Direito", "francês"))


def test_correcao_e_negacao_explicitas(client):
    enviar(client, "Meu carro é um Fiat Uno 2001.")
    assert enviar(client, "Corrigindo, meu automóvel é um Fiat Uno 2002.")["memoria"] == {"atualizadas": 1}
    enviar(client, "Gosto de leite.")
    assert enviar(client, "Não gosto mais de leite.")["memoria"] == {"removidas": 1}
    assert len(conteudos()) == 1 and "2002" in conteudos()[0]


def test_esquecimento_legado_sem_reinserir_e_reaprendizado(client):
    with database.conectar() as conn:
        conn.executemany("INSERT INTO memories(user_id,content,category) VALUES (?, ?, ?)", [
            ("joao", "O usuário gosta de tocar bateria e correr no parque.", "preferencias"),
            ("joao", "Toco bateria.", "geral"),
            ("maria", "Toco bateria.", "geral"),
        ])
    enviar(client, "Moro em Sorocaba.")
    assert enviar(client, "Esqueça que toco bateria.")["memoria"] == {"removidas": 2}
    assert all("bateria" not in p for p in conteudos())
    assert any("correr" in p for p in conteudos())
    assert "bateria" not in enviar(client, "Você lembra qual instrumento eu toco?")["reply"]
    assert "bateria" not in enviar(client, "O que você lembra sobre mim?")["reply"]
    assert conteudos("maria") == ["Toco bateria."]
    assert enviar(client, "Toco bateria.")["memoria"] == {"adicionadas": 1}
    assert "bateria" in enviar(client, "Qual instrumento eu toco?")["reply"]


def test_esquecimento_escopo_categoria_ambiguidade_e_total(client):
    enviar(client, "Meu carro é um Fiat Uno 2001, estudo francês e moro em Santos.")
    assert "Qual fato" in enviar(client, "Esqueça meu carro ou a cidade.")["reply"]
    assert len(conteudos()) == 3
    assert enviar(client, "Apague todas as informações sobre meu veículo.")["memoria"] == {"removidas": 1}
    assert enviar(client, "Remova todas as minhas memórias de estudos.")["memoria"] == {"removidas": 1}
    assert conteudos() == ["O usuário mora em Santos."]
    assert enviar(client, "Remova todas as minhas memórias.")["memoria"] == {"removidas": 1}
    assert conteudos() == []


@pytest.mark.parametrize("entrada", ["Qual carro eu tenho?", "Se eu tiver um Ford Ka 2018, e daí?",
    "Meu amigo mora em Santos.", "Hoje trabalho em casa.", "Exemplo: moro em Santos."])
def test_nao_aprende_hipoteses_perguntas_ou_terceiros(client, monkeypatch, entrada):
    def modelo_inventa(mensagens, json_mode=False, temperature=0.7):
        return ('{"operacoes":[{"acao":"add","content":"O usuário mora em Santos."}]}'
                if json_mode else "Você mora em Santos.")

    monkeypatch.setattr(llm, "chat", modelo_inventa)
    r = enviar(client, entrada)
    assert conteudos() == []
    if entrada.startswith("Qual"):
        assert "Santos" not in r["reply"] and "Não tenho" in r["reply"]


def test_esquecimento_invalida_turno_ja_em_extracao(client, monkeypatch):
    iniciou, liberar = Event(), Event()

    def atrasar(mensagens, json_mode=False, temperature=0.7):
        if json_mode:
            iniciou.set()
            assert liberar.wait(4)
            return '{"operacoes":[]}'
        return "Resposta do turno antigo."

    monkeypatch.setattr(llm, "chat", atrasar)
    with ThreadPoolExecutor(1) as executor:
        turno = executor.submit(enviar, client, "Meu carro é um Fiat Uno 2001.")
        try:
            assert iniciou.wait(4)
            assert enviar(client, "Esqueça tudo.")["memoria"] == {"removidas": 0}
        finally:
            liberar.set()
        assert turno.result()["memoria"] == {"cancelada": True}
    assert conteudos() == []


def test_escritas_concorrentes_unicas_e_isoladas(client):
    with ThreadPoolExecutor(8) as executor:
        registros = list(executor.map(lambda _: repository.criar("joao", "Eu me chamo Ana.", "geral"), range(20)))
    assert len({m["id"] for m in registros}) == 1
    enviar(client, "Meu nome é Ana.", headers=MARIA)
    assert len(conteudos()) == len(conteudos("maria")) == 1


def test_saida_invalida_tenta_duas_vezes_e_exibe_resultado_parcial(client, monkeypatch):
    chamadas = []

    def invalido(mensagens, json_mode=False, temperature=0.7):
        chamadas.append(json_mode)
        return "{erro" if json_mode else "Já salvei sua memória."

    monkeypatch.setattr(llm, "chat", invalido)
    r = enviar(client, "Moro em Santos.")
    assert chamadas == [False, True, True]
    assert r["memoria"] == {"adicionadas": 1, "extracao_incompleta": True}
    assert "Já salvei" not in r["reply"] and conteudos() == ["O usuário mora em Santos."]


def test_previa_de_duplicatas_preserva_dados_e_separa_contas(client):
    with database.conectar() as conn:
        conn.executemany("INSERT INTO memories(user_id,content) VALUES (?,?)", [
            ("joao", "Meu nome é Ana."), ("joao", "Eu me chamo Ana!"), ("maria", "Meu nome é Ana."),
        ])
        assert duplicatas(conn) == {2: [1]}
    assert len(conteudos()) == 2 and len(conteudos("maria")) == 1


def test_manutencao_exige_backup_e_preserva_original(client, db_path, monkeypatch, tmp_path, capsys):
    with database.conectar() as conn:
        conn.executemany("INSERT INTO memories(user_id,content) VALUES (?,?)", [
            ("joao", "Meu nome é Ana."), ("joao", "Eu me chamo Ana."), ("maria", "Meu nome é Ana."),
        ])
    monkeypatch.setattr("sys.argv", ["manter_memorias", db_path])
    manter_memorias.main()
    assert json.loads(capsys.readouterr().out) == {"grupos": {"2": [1]}, "duplicatas": 1}
    monkeypatch.setattr("sys.argv", ["manter_memorias", db_path, "--aplicar"])
    with pytest.raises(SystemExit):
        manter_memorias.main()
    assert len(conteudos()) == 2

    backup = tmp_path / "backup.db"
    monkeypatch.setattr("sys.argv", ["manter_memorias", db_path, "--aplicar", "--backup", str(backup)])
    manter_memorias.main()
    with closing(sqlite3.connect(backup)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0] == 3
    assert len(conteudos()) == len(conteudos("maria")) == 1
    manter_memorias.main()
    assert len(conteudos()) == 1


def test_historico_enviado_por_cliente_nunca_entra_no_prompt(client, monkeypatch):
    enviar(client, "Meu carro é um Fiat Uno 2001.")
    enviar(client, "Esqueça meu carro.")

    def examinar(mensagens, json_mode=False, temperature=0.7):
        assert all("Fiat Uno" not in m["content"] for m in mensagens)
        return '{"operacoes":[]}' if json_mode else "Não sei."

    monkeypatch.setattr(llm, "chat", examinar)
    corpo = {"message": "Qual veículo eu uso?", "history": [{"role": "user", "content": "Meu Fiat Uno"}]}
    r = client.post("/chat", json=corpo, headers=JOAO).raise_for_status().json()
    assert "Não tenho essa informação" in r["reply"] and conteudos() == []


def test_pergunta_pessoal_funciona_com_ollama_indisponivel(client, monkeypatch):
    enviar(client, "Moro em Santos.")

    def quebra(*a, **k):
        raise llm.LLMError("Ollama offline")

    monkeypatch.setattr(llm, "chat", quebra)
    r = enviar(client, "Onde eu moro?")
    assert "Santos" in r["reply"] and r["memoria"] == {"extracao_incompleta": True}


def test_candidato_aberto_precisa_de_evidencia_na_mensagem_atual(client, monkeypatch):
    def sugerir(mensagens, json_mode=False, temperature=0.7):
        if not json_mode:
            return "Entendi."
        return json.dumps({"operacoes": [
            {"acao": "add", "content": "O projeto do usuário se chama Farol.", "category": "geral"},
            {"acao": "add", "content": "O usuário viajou para Salvador.", "category": "geral"},
        ]})

    monkeypatch.setattr(llm, "chat", sugerir)
    assert enviar(client, "Meu projeto se chama Farol.")["memoria"] == {"adicionadas": 1}
    assert conteudos() == ["O projeto do usuário se chama Farol."]
    assert "Farol" in enviar(client, "Você sabe sobre meu projeto?")["reply"]
    assert "Não tenho" in enviar(client, "Qual é o nome da minha cachorra?")["reply"]


@pytest.mark.parametrize("pedido", ["Esqueça", "Esqueça o que eu falei", "Esqueça meu carro e minha cidade"])
def test_pedidos_sem_alvo_univoco_preservam_memorias(client, pedido):
    enviar(client, "Moro em Santos e tenho um Fiat Uno 2001.")
    assert enviar(client, pedido)["reply"] == "Qual fato ou assunto você quer esquecer?"
    assert len(conteudos()) == 2


def test_termo_comum_em_dois_assuntos_pede_esclarecimento(client):
    enviar(client, "Trabalho na Ford e tenho um Ford Ka 2018.")
    assert "Qual fato" in enviar(client, "Esqueça Ford.")["reply"]
    assert len(conteudos()) == 2


def test_mensagem_mista_preserva_declaracao_independente(client):
    assert enviar(client, "Hoje tomei chá. Moro em Santos. Você acha a cidade bonita?")["memoria"] == {
        "adicionadas": 1,
    }
    assert conteudos() == ["O usuário mora em Santos."]


def test_frequencia_habitual_preserva_atividades_independentes(client):
    r = enviar(client, "No meu tempo livre gosto de tocar pandeiro e nadar.")
    assert r["memoria"] == {"adicionadas": 2}
    assert enviar(client, "Toco pandeiro.")["memoria"] == {"repetidas": 1}
    assert enviar(client, "Esqueça que toco pandeiro.")["memoria"] == {"removidas": 1}
    assert conteudos() == ["O usuário prefere nadar no meu tempo livre."]
