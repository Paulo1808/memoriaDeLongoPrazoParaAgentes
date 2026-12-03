# Documentação Técnica — MemoryAI

Documentação técnica de instalação, arquitetura, decisões de engenharia, avaliação, segurança e operação do **MemoryAI** (Tema 11 — Memória de longo prazo para agentes).

---

## 1. Visão Geral e Arquitetura

O MemoryAI é composto por três blocos principais executados localmente a custo zero:
1. **Frontend (`src/frontend/app.py`):** interface web em Streamlit para chat, seleção de usuário, busca/criação/exclusão de memórias e exportação LGPD.
2. **Backend API (`src/backend/`):** FastAPI com autenticação via `X-API-Key`, SQLite em modo WAL, recuperação por relevância e confirmação do estado de memória dentro do turno.
3. **Motor de LLM Local (Ollama):** serve `llama3.2` via HTTP (`/api/chat`) para conversa e extração estruturada de candidatos a memória. As regras do backend validam declarações, identificam duplicatas, detectam substituições e determinam o que excluir.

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
    API -->|"3. Validação e transação antes da resposta"| MS
```

### Fluxo de Dados do Endpoint `POST /chat`

1. `usuario_atual()` valida o header `X-API-Key` com `hmac.compare_digest` e resolve o `user_id`.
2. O backend identifica pedidos explícitos de esquecimento e executa a exclusão em uma transação própria. Responde com a contagem realmente removida.
3. Nos demais turnos, o serviço ordena as memórias por assunto, termos normalizados, prefixos e recência. O Ollama recebe o turno atual e um conjunto limitado de memórias. Perguntas pessoais reconhecidas recebem uma resposta diretamente fundamentada nos registros selecionados.
4. `memory_service.aprender()` pede JSON ao Ollama e repete uma vez se o formato for inválido. O serviço identifica declarações reconhecidas por regras e valida candidatos adicionais com o vocabulário da mensagem atual. A transação grava as mudanças antes de devolver a resposta e os contadores.
5. As operações de exclusão incrementam uma revisão por conta. A transação de aprendizado verifica a revisão capturada antes da inferência. Um turno anterior à exclusão perde permissão para gravar ou devolver contexto obsoleto.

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

### ADR-02 — Confirmação no mesmo turno

- **Contexto.** A extração em segundo plano deixava a UI mostrar um estado anterior e permitia corrida com a exclusão.
- **Decisão.** O chat confirma o resultado depois da transação. Uma revisão SQLite impede gravação de turnos anteriores a uma exclusão. Um bloqueio por conta serializa o chat no processo do Compose.
- **Alternativas consideradas.** Um worker persistente também poderia aplicar revisão e confirmação, mas exigiria fila, acompanhamento de tarefas e recuperação após falhas. A espera síncrona é visível no Streamlit.

### ADR-03 — Exclusão por escopo explícito

- **Contexto.** Um ID isolado deixou uma duplicata disponível no benchmark anterior.
- **Decisão.** O servidor reconhece o pedido, avalia assunto e termos específicos em todos os registros da conta e remove os alvos em uma transação. Solicita esclarecimento para escopos ambíguos. O histórico Streamlit só é visual e é descartado ao detectar a nova revisão.
- **Alternativas consideradas.** Seleção confiada ao modelo poderia atingir o ID errado, e bloquear a exclusão conversacional inviabilizaria o requisito.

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
| `POST /chat` | `X-API-Key` | `{"message": str}` | `200 {"reply": str, "memoria"?: objeto}` / `503` quando a geração geral precisa de Ollama e ele está indisponível |
| `POST /memories` | `X-API-Key` | `{"content": str, "category": str="geral"}` | `201 MemoryOut` |
| `GET /memories` | `X-API-Key` | `q`, `category`, `limit (1..100)`, `offset (>=0)` | `200 list[MemoryOut]` |
| `GET /memories/export` | `X-API-Key` | — | `200 {"user_id", "exported_at", "total", "generation", "memories"}` |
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
  2. Extração estruturada de candidatos a memória (`temperature=0.0`, `format="json"`). Implementação de referência em `src/backend/fatos.py` e `src/backend/memory_service.py`.
- **Limitações conhecidas.** O vocabulário canônico é limitado. O modelo e a validação podem perder fatos abertos com paráfrases distantes. O normalizador preserva fatos distintos com valores diferentes, e a atualização depende do assunto e dos marcadores de mudança.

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

Os resultados entregues foram gerados assim. Depois da execução completa, a falha de esquecimento de `c06` foi corrigida e apenas essa conversa foi reexecutada na condição de memória; o relatório recomposto preserva as demais linhas e registra a origem das substituídas:

```bash
python -m eval.run_eval --split todos --out eval/results/final
python -m eval.report eval/results/final
python -m eval.run_eval --split teste --conversa c06 --condicao A_memoria --out eval/results/final-c06
python -m eval.report eval/results/final --reteste eval/results/final-c06 --destino eval/results/final-reteste
python -m eval.confiabilidade
```

A integração tem roteiros próprios, com SQLite temporário e Ollama real. O JSONL registra estado antes e depois, latência, tokens, duplicatas, fatos esperados ausentes e termos indevidos. O replay recomposto registra a origem de cada linha substituída. Os resultados anteriores ficam em `eval/results/replay/`. Os da versão final do código, em `eval/results/final/` (log em `evidencias/logs/avaliacao-final.jsonl`).

O custo por sessão soma os tokens de entrada e saída de todo o percurso até cada consulta e divide pelo número de sessões anteriores mais a sessão da consulta. A extração entra no custo de A porque faz parte do produto. Os campos da consulta final de A também incluem essa chamada, assim como a latência observada pelo `TestClient`. A média agrega os percursos por pergunta. As sessões históricas são reproduzidas uma única vez por conversa e cada pergunta parte do mesmo estado pós-sessões. O split `teste` é a referência de generalização. O conjunto `todos` também inclui as perguntas de ajuste e deve ser interpretado com essa ressalva.

O corretor procura termos esperados e proibidos ignorando caixa e acentos. Ele pode reprovar paráfrases e marcar a simples menção de uma informação antiga, inclusive quando a resposta a nega. Examine as respostas brutas antes de atribuir a causa de uma falha. As gerações a temperatura 0,7 podem variar entre execuções.

A execução registrada usou Ollama 0.40.19, Llama 3.2 `a80c4f17acd5`, quantização Q4_K_M e janela de 4.096 tokens. Origem dos números e configuração no [índice de evidências](../evidencias/README.md).

---

## 7. Testes e Integração Contínua

- **Workflow CI (`.github/workflows/tests.yaml`):** executa em todo `push` e `pull_request` no `ubuntu-latest` com Python 3.12:
  1. `ruff check src tests eval`
  2. `pytest --cov=src --cov-report=term-missing`
  3. `docker build -t memoryai .`
- **Cobertura atual.** 89 testes passaram. O relatório de `--cov=src` incluiu 657 instruções do backend e marcou 98%. A medição não inclui o Streamlit nem os scripts em `eval/`. A integração com Ollama real é executada em separado da suíte determinística.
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
  - O escopo conversacional usa um vocabulário de assuntos e correspondências por termos. Paráfrases ainda desconhecidas e registros antigos que juntam fatos em uma frase arbitrária exigem conferência no painel. A rotina separa atividades coordenadas reconhecidas antes de remover a parte solicitada.
  - A geração de respostas gerais continua probabilística. Para perguntas pessoais reconhecidas, o programa responde com os registros selecionados ou indica ausência. O histórico visual de outra aba desaparece quando aquela aba consulta o estado da API novamente. Arquivos exportados antes da exclusão e cópias do banco exigem tratamento separado.
  - Autenticação por chaves estáticas em variável de ambiente (sem JWT/OAuth nesta etapa).
  - SQLite adequado para uso local/acadêmico; alta concorrência distribuída exigiria PostgreSQL.

---

## 9. Manual do Usuário (Passo a Passo)

1. Inicie o Ollama (`ollama serve`) e garanta o modelo (`ollama pull llama3.2`).
2. Suba o backend (`uvicorn src.backend.main:app --reload`) e o frontend (`streamlit run src/frontend/app.py`), ou use `docker compose up --build`.
3. Acesse `http://localhost:8501`.
4. Na barra lateral (**Configurações**), selecione o usuário (`dev-key-joao` ou `dev-key-maria`). Cada usuário possui histórico visual e memórias isoladas.
5. Envie mensagens no chat inferior (ex.: `"Oi, moro em Curitiba e gosto de café sem açúcar"`).
6. Aguarde o indicador de processamento. O painel recarrega quando a API confirma o turno e mostra quantas memórias foram adicionadas, atualizadas, reconhecidas como repetidas ou removidas.
7. Utilize os filtros de texto/categoria para localizar memórias, **➕ Adicionar memória manualmente** para inserir um fato direto, **🗑️ Esquecer** para apagar um item específico, **🧹 Esquecer tudo** para apagar todas as suas memórias ou **⬇️ Exportar dados (LGPD JSON)** para baixar seus dados.

Para atualizar um registro diretamente, abra o Swagger em `http://127.0.0.1:8000/docs` e execute `PUT /memories/{id}` com a chave da conta e o conteúdo atualizado. O fluxo conversacional também tenta atualizar informações a partir de uma declaração explícita de mudança. Use **Atualizar** para inspecionar o resultado no painel.

| Passo | Captura real |
|---|---|
| Buscar por um fato | [Filtro sem resultado](../evidencias/capturas/01-busca-vazia.png) |
| Tentar salvar sem conteúdo | [Validação da entrada](../evidencias/capturas/02-validacao.png) |
| Confirmar a adição | [Memória no painel](../evidencias/capturas/03-memoria-salva.png) |
| Trocar de usuário | [Segunda conta sem o registro](../evidencias/capturas/04-outra-conta.png) |
| Confirmar a exclusão | [Busca após excluir](../evidencias/capturas/05-memoria-excluida.png) |

## 10. Duplicatas legadas e manutenção

As novas escritas usam índice único parcial sobre usuário e identidade. A migração mantém os registros anteriores. O repositório compara os registros legados durante gravação e exclui equivalentes quando há um pedido aplicável. A prévia lista apenas IDs do mesmo usuário e o total afetado.

```powershell
docker compose exec -T api python -m src.backend.manter_memorias /data/memorias.db
```

Para aplicar, gere uma prévia com a aplicação parada, revise o plano e execute o módulo com `--aplicar --backup caminho-novo.db` em um ambiente que monte o mesmo SQLite com acesso de gravação. O utilitário cria a cópia antes da transação e aborta se o plano mudou. O backup fica sujeito à política de retenção da equipe. A leitura após migração pode continuar mostrando duplicatas legadas na interface até a manutenção ou exclusão explícita, enquanto o contexto da conversa já elimina equivalentes.
