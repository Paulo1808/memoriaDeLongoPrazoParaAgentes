"""Rotas de memórias. Todas exigem autenticação (header X-API-Key)."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import repository
from ..auth import usuario_atual
from ..schemas import MemoryIn, MemoryOut

router = APIRouter(prefix="/memories", tags=["memórias"])


@router.post("", response_model=MemoryOut, status_code=201, summary="Salvar memória")
def salvar(memoria: MemoryIn, user_id: str = Depends(usuario_atual)):
    return repository.criar(user_id, memoria.content, memoria.category)


@router.get("", response_model=list[MemoryOut], summary="Buscar memórias")
def buscar(
    q: str = Query("", description="Texto a procurar no conteúdo"),
    category: str | None = Query(None, description="Filtrar por categoria"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(usuario_atual),
):
    return repository.buscar(user_id, q=q, category=category, limit=limit, offset=offset)


# Registrada ANTES de "/{memory_id}" para não ser confundida com um id.
@router.get("/export", summary="Exportar todas as memórias do usuário (LGPD)")
def exportar(user_id: str = Depends(usuario_atual)):
    geracao, memorias = repository.exportar_estado(user_id)
    return {
        "user_id": user_id,
        "exported_at": datetime.now(UTC).isoformat(),
        "total": len(memorias),
        "generation": geracao,
        "memories": memorias,
    }


@router.delete("", summary="Excluir todas as memórias do usuário")
def esquecer_tudo(user_id: str = Depends(usuario_atual)):
    removidas = repository.excluir_todas(user_id)
    return {"message": "Memórias excluídas!", "removidas": removidas}


@router.get("/{memory_id}", response_model=MemoryOut, summary="Obter uma memória")
def obter(memory_id: int, user_id: str = Depends(usuario_atual)):
    memoria = repository.obter(user_id, memory_id)
    if memoria is None:
        raise HTTPException(404, "Memória não encontrada")
    return memoria


@router.put("/{memory_id}", response_model=MemoryOut, summary="Atualizar memória")
def atualizar(memory_id: int, memoria: MemoryIn, user_id: str = Depends(usuario_atual)):
    atualizada = repository.atualizar(user_id, memory_id, memoria.content, memoria.category)
    if atualizada is None:
        raise HTTPException(404, "Memória não encontrada")
    return atualizada


@router.delete("/{memory_id}", status_code=204, summary="Excluir uma memória")
def excluir(memory_id: int, user_id: str = Depends(usuario_atual)):
    if not repository.excluir(user_id, memory_id):
        raise HTTPException(404, "Memória não encontrada")
