from fastapi.testclient import TestClient

from src.backend.main import app

JOAO = {"X-API-Key": "dev-key-joao"}
MARIA = {"X-API-Key": "dev-key-maria"}

def criar(client, content="Gosto de café", category="geral", headers=JOAO):
    return client.post("/memories", json={"content": content, "category": category}, headers=headers)


# --- Salvar -----------------------------------------------------------------
def test_salvar_retorna_201_e_campos(client):
    r = criar(client)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["content"] == "Gosto de café"
    assert body["category"] == "geral"
    assert body["created_at"] and body["updated_at"]


def test_categoria_padrao_e_geral(client):
    r = client.post("/memories", json={"content": "algo"}, headers=JOAO)
    assert r.json()["category"] == "geral"


def test_validacao_conteudo_vazio_ou_so_espacos(client):
    assert client.post("/memories", json={"content": ""}, headers=JOAO).status_code == 422
    assert client.post("/memories", json={"content": "   "}, headers=JOAO).status_code == 422


def test_validacao_conteudo_gigante(client):
    r = client.post("/memories", json={"content": "x" * 5001}, headers=JOAO)
    assert r.status_code == 422


# --- Buscar -----------------------------------------------------------------
def test_buscar_por_texto(client):
    criar(client, "Gosto de café")
    criar(client, "Moro em Atibaia")
    r = client.get("/memories", params={"q": "café"}, headers=JOAO)
    assert [m["content"] for m in r.json()] == ["Gosto de café"]


def test_buscar_sem_q_lista_tudo_mais_recente_primeiro(client):
    criar(client, "primeira")
    criar(client, "segunda")
    r = client.get("/memories", headers=JOAO)
    assert [m["content"] for m in r.json()] == ["segunda", "primeira"]


def test_buscar_por_categoria(client):
    criar(client, "a", "trabalho")
    criar(client, "b", "pessoal")
    r = client.get("/memories", params={"category": "trabalho"}, headers=JOAO)
    assert [m["content"] for m in r.json()] == ["a"]


def test_curingas_like_sao_literais(client):
    criar(client, "desconto de 50% hoje")
    criar(client, "outra coisa")
    r = client.get("/memories", params={"q": "%"}, headers=JOAO)
    assert [m["content"] for m in r.json()] == ["desconto de 50% hoje"]
    r = client.get("/memories", params={"q": "_"}, headers=JOAO)
    assert r.json() == []


def test_paginacao(client):
    for i in range(5):
        criar(client, f"m{i}")
    r = client.get("/memories", params={"limit": 2, "offset": 2}, headers=JOAO)
    assert [m["content"] for m in r.json()] == ["m2", "m1"]


def test_limit_invalido(client):
    assert client.get("/memories", params={"limit": 0}, headers=JOAO).status_code == 422
    assert client.get("/memories", params={"limit": 101}, headers=JOAO).status_code == 422


def test_obter_por_id(client):
    mid = criar(client).json()["id"]
    assert client.get(f"/memories/{mid}", headers=JOAO).json()["content"] == "Gosto de café"
    assert client.get("/memories/999", headers=JOAO).status_code == 404


# --- Atualizar --------------------------------------------------------------
def test_atualizar(client):
    mid = criar(client).json()["id"]
    r = client.put(f"/memories/{mid}", json={"content": "Gosto de chá", "category": "pessoal"}, headers=JOAO)
    assert r.status_code == 200
    assert r.json()["content"] == "Gosto de chá"
    assert r.json()["category"] == "pessoal"


def test_atualizar_inexistente_404(client):
    r = client.put("/memories/999", json={"content": "x"}, headers=JOAO)
    assert r.status_code == 404


# --- Excluir ----------------------------------------------------------------
def test_excluir(client):
    mid = criar(client).json()["id"]
    assert client.delete(f"/memories/{mid}", headers=JOAO).status_code == 204
    assert client.get(f"/memories/{mid}", headers=JOAO).status_code == 404
    assert client.delete(f"/memories/{mid}", headers=JOAO).status_code == 404


def test_esquecer_tudo(client):
    criar(client, "a")
    criar(client, "b")
    criar(client, "da maria", headers=MARIA)
    r = client.delete("/memories", headers=JOAO)
    assert r.status_code == 200
    assert r.json()["removidas"] == 2
    assert client.get("/memories", headers=JOAO).json() == []
    # memórias de outro usuário não são afetadas
    assert len(client.get("/memories", headers=MARIA).json()) == 1


# --- Isolamento e autenticação ---------------------------------------------
def test_usuarios_nao_enxergam_memorias_um_do_outro(client):
    mid = criar(client, "segredo do joão", headers=JOAO).json()["id"]
    assert client.get("/memories", headers=MARIA).json() == []
    assert client.get(f"/memories/{mid}", headers=MARIA).status_code == 404
    assert client.put(f"/memories/{mid}", json={"content": "hack"}, headers=MARIA).status_code == 404
    assert client.delete(f"/memories/{mid}", headers=MARIA).status_code == 404
    # continua intacta para o dono
    assert client.get(f"/memories/{mid}", headers=JOAO).json()["content"] == "segredo do joão"


def test_sem_chave_retorna_422_e_chave_invalida_401(client):
    assert client.get("/memories").status_code == 422  # header obrigatório ausente
    r = client.get("/memories", headers={"X-API-Key": "errada"})
    assert r.status_code == 401


# --- Persistência -----------------------------------------------------------
def test_dados_persistem_apos_reiniciar_o_servidor(db_path):
    with TestClient(app) as c1:
        c1.post("/memories", json={"content": "persistente"}, headers=JOAO)
    # novo TestClient = servidor "reiniciado", mesmo arquivo de banco
    with TestClient(app) as c2:
        r = c2.get("/memories", headers=JOAO)
        assert [m["content"] for m in r.json()] == ["persistente"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}



# --- LGPD: direito ao esquecimento -------------------------------------------
def test_esquecer_tudo_remove_todas_as_linhas_do_usuario_no_banco(client):
    import sqlite3

    from src.backend import config

    for i in range(3):
        criar(client, f"fato {i}", "pessoal")
    criar(client, "da maria", headers=MARIA)

    assert client.delete("/memories", headers=JOAO).status_code == 200

    conn = sqlite3.connect(config.DB_PATH)
    n_joao = conn.execute("SELECT COUNT(*) FROM memories WHERE user_id='joao'").fetchone()[0]
    n_maria = conn.execute("SELECT COUNT(*) FROM memories WHERE user_id='maria'").fetchone()[0]
    conn.close()
    assert n_joao == 0  # nada sobra no banco, não só na API
    assert n_maria == 1  # e outro usuário não é afetado


def test_exportar_memorias_lgpd_respeita_isolamento(client):
    criar(client, "fato do joao", "pessoal", headers=JOAO)
    criar(client, "fato da maria", "pessoal", headers=MARIA)
    r = client.get("/memories/export", headers=JOAO)
    assert r.status_code == 200
    body = r.json()
    assert body["user_id"] == "joao"
    assert body["total"] == 1
    assert [m["content"] for m in body["memories"]] == ["fato do joao"]

def test_esquecer_ignora_explicacao_depois_da_virgula(client):
    from src.backend import memory_service, repository
    repository.criar("joao", "O usuário pratica bateria nos fins de semana.", "preferencias")
    repository.criar("joao", "O usuário mora em Recife.", "pessoal")
    removidas = memory_service.esquecer(
        "joao", "que eu toco bateria, vendi o instrumento e parei de praticar")
    assert removidas == 1
    assert [m["content"] for m in repository.listar_todas("joao")] == ["O usuário mora em Recife."]
