"""Rota de chat. Passo 3: responde com o llama3.2 e aprende com a conversa."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from .. import llm, memory_service
from ..auth import usuario_atual
from ..schemas import ChatIn, ChatOut

router = APIRouter(prefix="/chat", tags=["chat"])

SISTEMA = "Você é um assistente prestativo e responde em português do Brasil."


@router.post("", response_model=ChatOut, summary="Conversar com o assistente")
def conversar(
    corpo: ChatIn, background: BackgroundTasks, user_id: str = Depends(usuario_atual)
):
    mensagens = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": corpo.message},
    ]
    try:
        resposta = llm.chat(mensagens)
    except llm.LLMError as e:
        raise HTTPException(status_code=503, detail=str(e))

    # Aprender DEPOIS de responder: o usuário não espera a segunda chamada ao modelo.
    background.add_task(memory_service.aprender, user_id, corpo.message)
    return ChatOut(reply=resposta)