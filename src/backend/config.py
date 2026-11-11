"""Configurações da aplicação, lidas de variáveis de ambiente."""
import os

# Caminho do arquivo SQLite. Nos testes é trocado por um arquivo temporário.
DB_PATH = os.getenv("MEMORYAI_DB_PATH", "memorias.db")

# Chaves de API no formato "chave1:usuario1,chave2:usuario2".
# A chave padrão serve APENAS para desenvolvimento local.
# Em qualquer ambiente real, defina MEMORYAI_API_KEYS.
_DEV_KEYS = "dev-key-joao:joao,dev-key-maria:maria"


def carregar_api_keys() -> dict[str, str]:
    bruto = os.getenv("MEMORYAI_API_KEYS", _DEV_KEYS)
    chaves: dict[str, str] = {}
    for par in bruto.split(","):
        par = par.strip()
        if not par:
            continue
        chave, _, usuario = par.partition(":")
        if chave and usuario:
            chaves[chave.strip()] = usuario.strip()
    return chaves
