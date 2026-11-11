import pytest
from fastapi.testclient import TestClient

from src.backend import config
from src.backend.main import app

JOAO = {"X-API-Key": "dev-key-joao"}
MARIA = {"X-API-Key": "dev-key-maria"}


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Banco SQLite isolado e temporário para cada teste."""
    caminho = str(tmp_path / "teste.db")
    monkeypatch.setattr(config, "DB_PATH", caminho)
    return caminho


@pytest.fixture
def client(db_path):
    # `with` dispara o lifespan, que cria as tabelas no banco temporário
    with TestClient(app) as c:
        yield c
