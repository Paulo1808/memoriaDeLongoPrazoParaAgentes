"""Autenticação por chave de API.

O user_id nunca vem do cliente: é derivado da chave enviada no header
`X-API-Key`. Isso impede que um usuário acesse memórias de outro.

Para produção, troque por JWT/OAuth mantendo a mesma dependência
`usuario_atual`, e nenhuma rota precisa mudar.
"""
import hmac

from fastapi import Header, HTTPException

from . import config


def usuario_atual(x_api_key: str = Header(..., description="Chave de API")) -> str:
    for chave, usuario in config.carregar_api_keys().items():
        # compare_digest evita ataques de timing na comparação da chave
        if hmac.compare_digest(chave.encode(), x_api_key.encode()):
            return usuario
    raise HTTPException(status_code=401, detail="Chave de API inválida")
