"""Rota de chat: lembra do usuário (memórias no prompt), responde e aprende com a conversa."""
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from .. import llm, memory_service
from ..auth import usuario_atual
from ..schemas import ChatIn, ChatOut

router = APIRouter(prefix="/chat", tags=["chat"])
log = logging.getLogger("uvicorn.error")

SISTEMA = "Você é um assistente prestativo e responde em português do Brasil."


@router.post("", response_model=ChatOut, summary="Conversar com o assistente")
def conversar(
    corpo: ChatIn, background: BackgroundTasks, user_id: str = Depends(usuario_atual)
):
    # Lembrar: coloca as memórias do usuário no prompt. Se falhar, o chat segue sem elas.
    try:
        memorias = memory_service.recuperar_memorias(user_id, corpo.message)
    except Exception:
        log.exception("Falha ao recuperar memórias; respondendo sem contexto")
        memorias = []

    mensagens = [
        {"role": "system", "content": SISTEMA + memory_service.montar_contexto(memorias)},
        {"role": "user", "content": corpo.message},
    ]
    try:
        resposta = llm.chat(mensagens)
    except llm.LLMError as e:
        raise HTTPException(status_code=503, detail=str(e))

    # Aprender DEPOIS de responder: o usuário não espera a segunda chamada ao modelo.
    background.add_task(memory_service.aprender, user_id, corpo.message)
    return ChatOut(reply=resposta)