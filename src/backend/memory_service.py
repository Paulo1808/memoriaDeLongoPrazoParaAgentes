"""Aprendizado: o llama3.2 decide o que lembrar, e este módulo aplica no SQLite."""
import json
import logging
import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, ValidationError

from . import llm, repository

# Usa o logger do uvicorn para que as mensagens INFO apareçam no terminal do servidor.
log = logging.getLogger("uvicorn.error")

class Operacao(BaseModel):
    acao: Literal["add", "update", "delete"]
    id: int | None = None
    content: str | None = None
    category: str | None = None


PROMPT_EXTRACAO = """Você gerencia a memória de longo prazo de um assistente.
Leia a MENSAGEM DO USUÁRIO e decida o que deve ser lembrado sobre ele.

Regras:
- Guarde apenas fatos duradouros ditos PELO USUÁRIO sobre si: nome, onde mora, trabalho, \
estudos, preferências, projetos, família, rotina.
- NÃO guarde perguntas, cumprimentos, opiniões do assistente, nem fatos passageiros.
- Escreva cada memória em uma frase curta, em português, na terceira pessoa \
(ex.: "O usuário mora em Campinas.").
- Se a mensagem corrige ou muda algo que já existe na lista de MEMÓRIAS EXISTENTES, use \
"update" com o id dessa memória. Se o usuário pede para esquecer algo, use "delete" com o id.
- Não repita uma memória que já existe.
- Se não há nada a guardar, devolva {"operacoes": []}.

- Em "update" e "delete", use o id EXATO da memória a que o usuário se refere e mexa \
apenas nela. Nunca altere ou apague outras memórias.

Categorias: "pessoal", "trabalho", "estudos", "preferencias", "geral".

Responda SOMENTE com JSON. Exemplos:

MEMÓRIAS EXISTENTES: (nenhuma)
MENSAGEM: Oi, sou a Ana e trabalho como designer.
{"operacoes": [
  {"acao": "add", "content": "O usuário se chama Ana.", "category": "pessoal"},
  {"acao": "add", "content": "O usuário trabalha como designer.", "category": "trabalho"}
]}

MEMÓRIAS EXISTENTES:
[id=3] O usuário mora em Atibaia.
[id=4] O usuário estuda Python.
MENSAGEM: Me mudei para Campinas.
{"operacoes": [
  {"acao": "update", "id": 3, "content": "O usuário mora em Campinas.", "category": "pessoal"}
]}

MEMÓRIAS EXISTENTES:
[id=3] O usuário mora em Campinas.
[id=4] O usuário estuda Python.
MENSAGEM: Esqueça que eu estudo Python.
{"operacoes": [
  {"acao": "delete", "id": 4}
]}

MEMÓRIAS EXISTENTES:
[id=3] O usuário mora em Campinas.
MENSAGEM: Qual é a capital da França?
{"operacoes": []}
"""


def _parse_operacoes(texto: str) -> list[Operacao]:
    """Lê o JSON do modelo. Qualquer coisa fora do formato vira lista vazia."""
    try:
        dados = json.loads(texto)
        brutas = dados["operacoes"] if isinstance(dados, dict) else dados
        if not isinstance(brutas, list):
            return []
    except (ValueError, KeyError, TypeError):
        return []
    ops: list[Operacao] = []
    for bruta in brutas:
        try:
            ops.append(Operacao.model_validate(bruta))
        except ValidationError:
            continue  # descarta a operação malformada e aproveita as outras
    return ops


def extrair(mensagem: str, existentes: list[dict]) -> list[Operacao]:
    """2ª chamada ao modelo: pergunta o que salvar/atualizar/esquecer."""
    if existentes:
        lista = "\n".join(f"[id={m['id']}] {m['content']}" for m in existentes)
    else:
        lista = "(nenhuma)"
    pedido = f"MEMÓRIAS EXISTENTES:\n{lista}\n\nMENSAGEM DO USUÁRIO:\n{mensagem}"
    texto = llm.chat(
        [{"role": "system", "content": PROMPT_EXTRACAO}, {"role": "user", "content": pedido}],
        json_mode=True,
        temperature=0.0,
    )
    log.info("Extração - saída bruta do modelo: %s", texto)
    return _parse_operacoes(texto)


_GATILHOS_ESQUECER = ("esque", "apag", "remov", "delet", "exclu", "retir", "não lembre", "nao lembre")
_STOPWORDS = {
    "usuario",
    "sobre",
    "para",
    "pelo",
    "pela",
    "como",
    "onde",
    "qual",
    "quais",
    "quem",
    "quando",
    "porque",
    "isso",
    "isto",
    "esse",
    "essa",
    "este",
    "esta",
    "pode",
    "meu",
    "minha",
    "meus",
    "minhas",
    "seu",
    "sua",
    "seus",
    "suas",
    "que",
    "com",
    "sem",
    "nao",
    "sim",
    "uma",
    "uns",
    "umas",
    "das",
    "dos",
    "nas",
    "nos",
    "por",
    "pra",
    "pro",
    "voce",
    "agora",
    "hoje",
    "ainda",
    "mais",
    "menos",
}


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")


def _tokens(texto: str) -> list[str]:
    return [
        t for t in re.findall(r"[a-z0-9]{2,}", _normalizar(texto)) if t not in _STOPWORDS
    ]


def _chaves_busca(texto: str) -> set[str]:
    chaves: set[str] = set()
    for t in _tokens(texto):
        chaves.add(t if len(t) < 4 else t[:4])
    return chaves


def _pede_para_esquecer(mensagem: str) -> bool:
    m = _normalizar(mensagem)
    return any(g in m for g in _GATILHOS_ESQUECER)


def _compartilham_palavra(a: str, b: str) -> bool:
    """True se os textos compartilham palavra normalizada (prefixo de 4 letras ou termo curto)."""
    return bool(_chaves_busca(a) & _chaves_busca(b))


def aplicar(user_id: str, ops: list[Operacao], existentes: list[dict], mensagem: str = "") -> None:
    """Grava no banco. update/delete só valem para ids que foram mostrados ao modelo.

    Um delete só é feito se a mensagem pede para esquecer E cita algo que aparece na
    memória apagada: o modelo pequeno às vezes erra o id, e é melhor não apagar do que
    apagar a memória errada.
    """
    por_id = {m["id"]: m for m in existentes}
    for op in ops:
        conteudo = (op.content or "").strip()
        categoria = (op.category or "geral").strip()[:50] or "geral"
        if op.acao == "add" and conteudo:
            repository.criar(user_id, conteudo[:5000], categoria)
            log.info("Memória adicionada: %s", conteudo)
        elif op.acao == "update" and op.id in por_id and conteudo:
            repository.atualizar(user_id, op.id, conteudo[:5000], categoria)
            log.info("Memória %s atualizada: %s", op.id, conteudo)
        elif op.acao == "delete" and op.id in por_id:
            alvo = por_id[op.id]["content"]
            if _pede_para_esquecer(mensagem) and _compartilham_palavra(mensagem, alvo):
                repository.excluir(user_id, op.id)
                log.info("Memória %s apagada: %s", op.id, alvo)
            else:
                log.warning("Delete BLOQUEADO (id=%s, '%s'): não bate com o pedido do usuário", op.id, alvo)
        else:
            log.warning("Operação ignorada: %s", op.model_dump())


_GRUPOS_CONCEITO: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("_moradia", ("mor", "mud", "resid", "cidad", "enderec", "casa", "apart", "bairro", "viv")),
    ("_trabalho", ("trab", "empr", "prof", "carg", "carre", "atua", "atuo", "empresa", "area")),
    ("_estudos", ("estu", "apre", "curs", "facu", "unive", "escola", "aula", "idiom", "ling")),
    ("_preferencia", ("gost", "pref", "ador", "favor", "odei", "detes", "hob", "toc", "instrum")),
    ("_saude", ("aler", "saud", "remed", "medic", "doen", "restric", "diet")),
    ("_pet", ("pet", "cach", "gat", "anim", "bich")),
)


def _conceitos(tokens: set[str]) -> set[str]:
    encontrados: set[str] = set()
    for nome, prefixos in _GRUPOS_CONCEITO:
        if any(t.startswith(p) for t in tokens for p in prefixos):
            encontrados.add(nome)
    return encontrados


def _pontuar_relevancia(
    tokens_msg: set[str],
    stems4_msg: set[str],
    stems3_msg: set[str],
    conceitos_msg: set[str],
    mem: dict,
) -> int:
    tokens_mem = set(_tokens(f"{mem.get('content', '')} {mem.get('category', '')}"))
    if not tokens_mem:
        return 0
    stems4_mem = {t[:4] for t in tokens_mem if len(t) >= 4}
    stems3_mem = {t[:3] for t in tokens_mem if len(t) >= 3}
    conceitos_mem = _conceitos(tokens_mem)
    return (
        3 * len(tokens_msg & tokens_mem)
        + 2 * len(stems4_msg & stems4_mem)
        + len(stems3_msg & stems3_mem)
        + 2 * len(conceitos_msg & conceitos_mem)
    )


def recuperar_memorias(user_id: str, mensagem: str = "", limite: int = 20) -> list[dict]:
    """Recupera memórias relevantes para a mensagem, completando com as mais recentes.

    Garante que fatos antigos relevantes continuem acessíveis mesmo acima de 20 memórias.
    """
    candidatas = repository.buscar(user_id, limit=500)
    if len(candidatas) <= limite or not mensagem.strip():
        return candidatas[:limite]

    tokens_msg = set(_tokens(mensagem))
    if not tokens_msg:
        return candidatas[:limite]
    stems4_msg = {t[:4] for t in tokens_msg if len(t) >= 4}
    stems3_msg = {t[:3] for t in tokens_msg if len(t) >= 3}
    conceitos_msg = _conceitos(tokens_msg)

    pontuadas = [
        (
            _pontuar_relevancia(tokens_msg, stems4_msg, stems3_msg, conceitos_msg, m),
            m,
        )
        for m in candidatas
    ]
    pontuadas.sort(key=lambda item: item[0], reverse=True)
    relevantes = [m for score, m in pontuadas if score > 0]
    cota_relevantes = max(limite - 4, 1)
    selecionadas = relevantes[:cota_relevantes]
    ids_selecionados = {m["id"] for m in selecionadas}
    for m in candidatas:
        if len(selecionadas) >= limite:
            break
        if m["id"] not in ids_selecionados:
            selecionadas.append(m)
            ids_selecionados.add(m["id"])
    return selecionadas


def montar_contexto(memorias: list[dict]) -> str:
    """Transforma as memórias em um bloco de texto para o prompt do sistema."""
    if not memorias:
        return ""
    linhas = "\n".join(f"- {m['content']}" for m in memorias)
    return (
        "\n\nO que você já sabe sobre o usuário (memória de longo prazo):\n"
        f"{linhas}\n"
        "Use essas informações quando forem relevantes para a pergunta. "
        "Se a resposta não estiver nelas, não invente."
    )


def aprender(user_id: str, mensagem: str) -> None:
    """Roda DEPOIS da resposta. Qualquer falha aqui é só registrada em log."""
    try:
        existentes = recuperar_memorias(user_id, mensagem, limite=25)
        aplicar(user_id, extrair(mensagem, existentes), existentes, mensagem)
    except Exception:
        log.exception("Falha ao extrair/salvar memórias")