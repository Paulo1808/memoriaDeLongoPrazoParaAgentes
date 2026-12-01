# Documentação Técnica — MemoryAI

Documentação técnica de instalação, arquitetura, decisões de engenharia, avaliação, segurança e operação do **MemoryAI** (Tema 11 — Memória de longo prazo para agentes).

---

## 1. Visão Geral e Arquitetura

O MemoryAI é composto por três blocos principais executados localmente a custo zero:
1. **Frontend (`src/frontend/app.py`):** interface web em Streamlit para chat, seleção de usuário, busca/criação/exclusão de memórias e exportação LGPD.
2. **Backend API (`src/backend/`):** serviço FastAPI com autenticação via `X-API-Key`, persistência em SQLite (modo WAL), recuperação de memórias por relevância/recência e extração assíncrona via `BackgroundTasks`.
3. **Motor de LLM Local (Ollama):** serve o modelo aberto `llama3.2` via HTTP (`/api/chat`) tanto para responder ao usuário quanto para extrair operações estruturadas de memória em JSON (`add`, `update`, `delete`).

```mermaid
flowchart LR
    U["Usuário (Navegador)"] -->|"HTTP :8501"| FE["Frontend Streamlit (app.py)"]
    FE -->|"POST /chat, CRUD /memories (X-API-Key)"| API["Backend FastAPI (main.py)"]
    API --> AUTH["Autenticação (auth.py)"]
    API --> MS["Serviço de Memória (memory_service.py)"]
    MS -->|"1. Recupera memórias relevantes"| REPO["Repositório SQL (repository.py)"]
    REPO <-->|"SQLite WAL"| DB[("memorias.db")]
    MS -->|"2. Prompt + memórias"| LLM["Cliente Ollama (llm.py)"]
    LLM <-->|"POST /api/chat :11434"| OLL["Ollama (llama3.2)"]
    API -->|"3. BackgroundTask: aprender()"| MS
```

### Fluxo de Dados do Endpoint `POST /chat`

1. `usuario_atual()` valida o header `X-API-Key` com `hmac.compare_digest` e resolve o `user_id`.
2. `memory_service.recuperar_memorias(user_id, message)` carrega até 500 memórias do usuário e seleciona as mais relevantes (tokens normalizados + prefixos + grupos conceituais) combinadas com as mais recentes.
3. `memory_service.montar_contexto()` formata as memórias no prompt de sistema e `llm.chat()` obtém a resposta do Ollama.
4. A resposta é devolvida imediatamente ao cliente; em `BackgroundTasks`, `memory_service.aprender()` chama novamente `llm.chat(..., json_mode=True, temperature=0.0)` comparando a mensagem às memórias existentes (`[id=N] ...`) e aplica `add`, `update` ou `delete` (este último protegido por verificação lexical na mensagem).

---

## 2. Instalação e Execução

### Pré-requisitos
- **Python 3.12** (ambiente de desenvolvimento e CI).
- **Ollama** instalado e em execução (`ollama serve`), com o modelo `llama3.2` baixado (`ollama pull llama3.2`).
- *(Opcional)* **Docker** e **Docker Compose** para execução conteinerizada em 1 comando.

### Variáveis de Ambiente

| Variável | Padrão | Obrigatória em produção |
|---|---|---|
| `MEMORYAI_DB_PATH` | `memorias.db` | Não (recomenda-se volume persistente `/data/memorias.db`) |
| `MEMORYAI_API_KEYS` | `dev-key-joao:joao,dev-key-maria:maria` | **Sim** (nunca reutilizar chaves de desenvolvimento) |
| `OLLAMA_URL` | `http://localhost:11434` | Não |
| `OLLAMA_MODEL` | `llama3.2` | Não |
| `OLLAMA_TIMEOUT` | `180` | Não |
| `API_URL` | `http://127.0.0.1:8000` | Não (no Docker Compose aponta para `http://api:8000`) |

### Execução Local

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-frontend.txt

uvicorn src.backend.main:app --reload
streamlit run src/frontend/app.py
```

### Execução via Docker Compose

```bash
docker compose up --build
```

O `docker-compose.yml` orquestra `ollama`, `ollama-pull` (`llama3.2`), `api` (`8000`, verificada em `/health`) e `frontend` (`8501`, verificado em `/_stcore/health`). As portas publicadas ficam no loopback do host. O volume `dados` guarda o SQLite e o volume `ollama` preserva o modelo.

---

## 3. Decisões de Arquitetura (ADRs)

### ADR-01: SQLite com WAL + Recuperação Lexical/Conceitual vs. PostgreSQL + pgvector
- **Contexto:** O protótipo inicial usava SQLite sem busca por relevância (`LIMIT 20` das mais recentes), e o enunciado sugeria PostgreSQL + `pgvector` como stack opcional.
- **Decisão:** Manter SQLite com `PRAGMA journal_mode=WAL` e implementar recuperação híbrida leve em `memory_service.py` (sobreposição de tokens normalizados, radicais e grupos conceituais + recência).
- **Alternativas descartadas:** Migrar para PostgreSQL + `pgvector` + modelo adicional de embeddings aumentaria complexidade operacional, peso dos containers e risco de regressão próximo ao prazo, sem ganho proporcional para o volume por usuário. A abstração em `repository.py` e `recuperar_memorias()` mantém a migração futura simples.

### ADR-02: Extração de Memórias em Segundo Plano (`BackgroundTasks`)
- **Contexto:** Extrair memórias exige uma segunda chamada ao LLM (`json_mode=True`), dobrando a latência percebida se executada de forma síncrona antes da resposta.
- **Decisão:** Executar `memory_service.aprender()` em `BackgroundTasks` após enviar `ChatOut(reply=...)`, com tratamento de exceções isolado para nunca derrubar o chat.
- **Alternativas descartadas:** Extração síncrona antes da resposta (latência alta para o usuário) ou worker separado com Redis/Celery (complexidade desnecessária para um serviço local).

### ADR-03: Trava Dupla para Exclusão Automática (`delete`)
- **Contexto:** Modelos locais compactos (`llama3.2` 3B) ocasionalmente emitem `{"acao": "delete", "id": ...}` para um ID incorreto ou quando o usuário não pediu esquecimento.
- **Decisão:** Exigir simultaneamente que (a) a mensagem contenha um gatilho explícito de esquecimento (`_pede_para_esquecer`) e (b) haja correspondência lexical normalizada (sem acentos, incluindo termos curtos >= 2 caracteres) entre a mensagem e o conteúdo da memória alvo.
- **Alternativas descartadas:** Confiar cegamente no JSON do LLM (risco de perda silenciosa de dados do usuário) ou bloquear completamente `delete` automático (quebra o requisito de esquecimento conversacional).

### ADR-04: Autenticação via `X-API-Key` Derivando `user_id` no Servidor
- **Contexto:** Isolamento estrito entre usuários é essencial tanto para segurança quanto para LGPD.
- **Decisão:** Nunca aceitar `user_id` no corpo ou query da requisição; derivá-lo no servidor via `usuario_atual()` usando `hmac.compare_digest`.
- **Alternativas descartadas:** Receber `user_id` do cliente (vulnerável a IDOR) ou implementar OAuth/JWT completo no escopo do MVP acadêmico.

---

## 4. Referência da API

Documentação interativa disponível em `http://127.0.0.1:8000/docs` (OpenAPI/Swagger) com a API em execução.

| Endpoint | Autenticação | Parâmetros / Corpo | Resposta |
|---|---|---|---|
| `GET /health` | Não | — | `{"status": "ok"}` |
| `POST /chat` | `X-API-Key` | `{"message": str}` | `200 {"reply": str}` / `503` (Ollama indisponível) |
| `POST /memories` | `X-API-Key` | `{"content": str, "category": str="geral"}` | `201 MemoryOut` |
| `GET /memories` | `X-API-Key` | `q`, `category`, `limit (1..100)`, `offset (>=0)` | `200 list[MemoryOut]` |
| `GET /memories/export` | `X-API-Key` | — | `200 {"user_id", "exported_at", "total", "memories"}` |
| `GET /memories/{id}` | `X-API-Key` | `memory_id: int` | `200 MemoryOut` / `404` |
| `PUT /memories/{id}` | `X-API-Key` | `{"content": str, "category": str}` | `200 MemoryOut` / `404` |
| `DELETE /memories/{id}` | `X-API-Key` | `memory_id: int` | `204` / `404` |
| `DELETE /memories` | `X-API-Key` | — | `200 {"message": str, "removidas": int}` |

---

## 5. Dados e Modelos

### Ficha do Modelo
- **Modelo:** `llama3.2` (servido localmente via Ollama, sem custo por token).
- **Papéis no sistema:**
  1. Geração conversacional (`temperature=0.7`, texto livre em português do Brasil).
  2. Extração estruturada de operações de memória (`temperature=0.0`, `format="json"`).
- **Limitações conhecidas:** modelos compactos de ~3B parâmetros podem ocasionalmente omitir fatos implícitos, duplicar formulações ou errar IDs em listas longas — mitigado pelas travas em `memory_service.py`.

### Ficha do Conjunto de Dados de Avaliação (`eval/data/conversas.json`)
- **Origem e licença:** dados **100% sintéticos**, criados pelo grupo sem nenhum dado pessoal real (em conformidade com a LGPD).
- **Divisão (splits):**
  - `ajuste` (`c01`, `c02`): usado para calibrar prompts e regras antes da avaliação final.
  - `teste` (`c03`, `c04`, `c05`, `c06`): usado apenas na avaliação; inclui cenário `c06` com **20 sessões simuladas**, atualização de cidade (`Curitiba` -> `Florianópolis`), esquecimento seletivo (`bateria`), fatos antigos (`alergia`, `gata`, `Rust`) e pergunta sem resposta.

---

## 6. Guia de Avaliação Experimental

Com o Ollama rodando e `llama3.2` disponível:

```bash
python -m eval.run_eval --split todos
```

Para reproduzir os relatórios publicados e preservar saídas anteriores no PowerShell:

```powershell
.\.venv\Scripts\python.exe -m eval.run_eval --split todos --out eval/results/replay-reproducao |
    Out-File -Encoding utf8 evidencias/logs/avaliacao-reproducao.jsonl
.\.venv\Scripts\python.exe -m eval.report eval/results/replay-reproducao
```

O script compara duas condições no mesmo benchmark:
- **`A_memoria`:** o sistema real via `TestClient` (cada sessão passa por `POST /chat`, extrai memórias para SQLite e a pergunta final consulta apenas as memórias recuperadas).
- **`B_historico` (baseline):** reproduz cada sessão com o mesmo modelo, mensagem de sistema e temperatura do chat. A cada chamada inclui todos os turnos anteriores de usuário e assistente. O histórico anterior à consulta é reutilizado, isoladamente, para cada pergunta.

Saídas geradas em `eval/results/`:
- `resultados.csv`: resultado por pergunta (acerto, desatualizado, tokens de prompt/resposta da pergunta, tokens totais por sessão e latência).
- `resumo.json`: métricas agregadas por condição e tipo de pergunta (`acerto`, `desatualizado`, `tokens_prompt_medio`, `tokens_sessao_medio`, `latencia_media_s`).

Cada linha do log contém timestamp UTC, sessão ou consulta, entradas, saídas e tokens. A condição A também registra o estado das memórias após cada sessão. O script de relatório gera tabelas em Markdown, resumos JSON de ajuste e teste e gráfico SVG de teste.

O custo por sessão soma os tokens de entrada e saída de todo o percurso até cada consulta e divide pelo número de sessões anteriores mais a sessão da consulta. A extração assíncrona entra no custo de A porque faz parte do produto. Os campos da consulta final de A também incluem essa chamada, assim como a latência observada pelo `TestClient`. A média agrega os percursos por pergunta. As sessões históricas são reproduzidas uma única vez por conversa e cada pergunta parte do mesmo estado pós-sessões. O split `teste` é a referência de generalização. O conjunto `todos` também inclui as perguntas de ajuste e deve ser interpretado com essa ressalva.

O corretor procura termos esperados e proibidos ignorando caixa e acentos. Ele pode reprovar paráfrases e marcar a simples menção de uma informação antiga, inclusive quando a resposta a nega. Examine as respostas brutas antes de atribuir a causa de uma falha. As gerações a temperatura 0,7 podem variar entre execuções.

A execução registrada usou Ollama 0.40.19, Llama 3.2 `a80c4f17acd5`, quantização Q4_K_M e janela de 4.096 tokens. Origem dos números e configuração no [índice de evidências](../evidencias/README.md).

---

## 7. Testes e Integração Contínua

- **Workflow CI (`.github/workflows/tests.yaml`):** executa em todo `push` e `pull_request` no `ubuntu-latest` com Python 3.12:
  1. `ruff check src tests eval`
  2. `pytest --cov=src --cov-report=term-missing`
  3. `docker build -t memoryai .`
- **Cobertura atual (execução local validada):** **62 testes passando** em `tests/test_memories.py`, `tests/test_chat.py`, `tests/test_llm.py` e `tests/test_eval_scoring.py`. O relatório de `--cov=src` incluiu 334 instruções do backend e marcou **98%**. A medição não inclui a interface Streamlit nem os scripts em `eval/`.
- **Escopo testado:** CRUD completo, paginação, escape de curingas SQL `LIKE`, isolamento entre usuários, autenticação `X-API-Key`, persistência após reinício, extração JSON/erros/travas de `delete` com `FakeLLM`, recuperação > 20 memórias, exportação LGPD, exclusão direta no banco SQLite, cliente Ollama (`llm.py`) e funções de avaliação (`eval/scoring.py` e `eval/run_eval.py`).

---

## 8. Segurança, Privacidade e Limitações (LGPD)

- **Segredos:** a API lê `MEMORYAI_API_KEYS` do ambiente do processo. `.env` e `*.db` estão no `.gitignore`. O seletor do frontend e o Compose padrão usam contas demonstrativas conhecidas. Para exposição a terceiros, seria necessário redesenhar a entrada de credenciais e configurar autenticação e HTTPS.
- **Queries parametrizadas:** todas as consultas SQL em `repository.py` usam placeholders `?` e escape de `%`, `_` e `\`.
- **LGPD:**
  - *Direito de acesso / portabilidade:* `GET /memories` e `GET /memories/export`.
  - *Esquecimento no aplicativo:* `DELETE /memories/{id}` e `DELETE /memories` removem registros consultáveis no SQLite. O teste verifica ausência lógica. Páginas SQLite, WAL, backups, exportações e histórico visual exigem tratamento próprio em um ambiente real.
  - *Minimização:* apenas fatos relevantes definidos no prompt de extração são persistidos, não o histórico integral da conversa.
- **Limitações conhecidas:**
  - Recuperação baseada em relevância lexical/conceitual (sem embeddings vetoriais), podendo perder sinônimos distantes fora dos grupos conceituais mapeados.
  - Uma exclusão conversacional pode atingir apenas um dos registros duplicados. No benchmark, uma duplicata sobre a prática de bateria permaneceu disponível. O painel permite inspecionar e excluir itens residuais da conta.
  - Autenticação por chaves estáticas em variável de ambiente (sem JWT/OAuth nesta etapa).
  - SQLite adequado para uso local/acadêmico; alta concorrência distribuída exigiria PostgreSQL.

---

## 9. Manual do Usuário (Passo a Passo)

1. Inicie o Ollama (`ollama serve`) e garanta o modelo (`ollama pull llama3.2`).
2. Suba o backend (`uvicorn src.backend.main:app --reload`) e o frontend (`streamlit run src/frontend/app.py`), ou use `docker compose up --build`.
3. Acesse `http://localhost:8501`.
4. Na barra lateral (**Configurações**), selecione o usuário (`dev-key-joao` ou `dev-key-maria`). Cada usuário possui histórico visual e memórias isoladas.
5. Envie mensagens no chat inferior (ex.: `"Oi, moro em Curitiba e gosto de café sem açúcar"`).
6. Clique em **🔄 Atualizar** na barra lateral após alguns segundos (a extração roda em segundo plano) para visualizar as memórias gravadas.
7. Utilize os filtros de texto/categoria para localizar memórias, **➕ Adicionar memória manualmente** para inserir um fato direto, **🗑️ Esquecer** para apagar um item específico, **🧹 Esquecer tudo** para apagar todas as suas memórias ou **⬇️ Exportar dados (LGPD JSON)** para baixar seus dados.

Para atualizar um registro diretamente, abra o Swagger em `http://127.0.0.1:8000/docs` e execute `PUT /memories/{id}` com a chave da conta e o conteúdo atualizado. O fluxo conversacional também tenta atualizar informações a partir de uma declaração explícita de mudança. Use **Atualizar** para inspecionar o resultado no painel.

| Passo | Captura real |
|---|---|
| Buscar por um fato | [Filtro sem resultado](../evidencias/capturas/01-busca-vazia.png) |
| Tentar salvar sem conteúdo | [Validação da entrada](../evidencias/capturas/02-validacao.png) |
| Confirmar a adição | [Memória no painel](../evidencias/capturas/03-memoria-salva.png) |
| Trocar de usuário | [Segunda conta sem o registro](../evidencias/capturas/04-outra-conta.png) |
| Confirmar a exclusão | [Busca após excluir](../evidencias/capturas/05-memoria-excluida.png) |
