"""Rota de chat: lembra do usuário (memórias no prompt), responde e aprende com a conversa."""
import logging
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException

from .. import fatos, llm, memory_service, repository
from ..auth import usuario_atual
from ..schemas import ChatIn, ChatOut

router = APIRouter(prefix="/chat", tags=["chat"])
log = logging.getLogger("uvicorn.error")

SISTEMA = "Você é um assistente prestativo e responde em português do Brasil."
_TURNOS = tuple(Lock() for _ in range(64))


@router.post("", response_model=ChatOut, response_model_exclude_none=True,
             summary="Conversar com o assistente")
def conversar(corpo: ChatIn, user_id: str = Depends(usuario_atual)):
    alvo = fatos.pedido_esquecimento(corpo.message)
    if alvo is not None:
        removidas = memory_service.esquecer(user_id, alvo)
        if removidas is None:
            return ChatOut(reply="Qual fato ou assunto você quer esquecer?")
        return ChatOut(reply=f"Removi {removidas} memória(s).", memoria={"removidas": removidas})

    geracao = repository.geracao(user_id)
    with _TURNOS[hash(user_id) % len(_TURNOS)]:
        return _responder(corpo.message, user_id, geracao)


def _responder(mensagem: str, user_id: str, geracao: int) -> ChatOut:
    cancelada = ChatOut(reply="A memória mudou durante este turno. Envie sua mensagem novamente.",
                        memoria={"cancelada": True})
    if repository.geracao(user_id) != geracao:
        return cancelada
    # Lembrar: coloca as memórias do usuário no prompt. Se falhar, o chat segue sem elas.
    try:
        memorias = memory_service.recuperar_memorias(user_id, mensagem)
    except Exception:
        log.exception("Falha ao recuperar memórias; respondendo sem contexto")
        memorias = []

    mensagens = [
        {"role": "system", "content": SISTEMA + memory_service.montar_contexto(memorias)},
        {"role": "user", "content": mensagem},
    ]
    pessoal = memory_service.resposta_pessoal(mensagem, memorias)
    try:
        resposta = llm.chat(mensagens)
    except llm.LLMError as e:
        if pessoal is None:
            raise HTTPException(status_code=503, detail=str(e)) from e
        resposta = pessoal
    try:
        resultado = memory_service.aprender(user_id, mensagem, geracao)
    except Exception:
        log.exception("Falha ao aplicar operações de memória")
        resultado = {"extracao_incompleta": True}
    if resultado.get("cancelada") or repository.geracao(user_id) != geracao:
        return cancelada
    # A resposta foi gerada antes de aprender: se um fato mudou ou o modelo alega ter salvo algo,
    # ela pode contradizer o banco. Nesses casos troca-se por um aviso neutro.
    alegou = any(t in fatos.normalizar(resposta) for t in (
        "salvei", "salvo", "armazenei", "memorizei", "esqueci", "vou lembrar", "vou guardar",
        "vou memorizar"))
    if alegou or resultado.get("atualizadas"):
        resposta = "Entendi sua mensagem. Confira o estado da memória no painel."
    return ChatOut(reply=pessoal or resposta, memoria=resultado or None)
