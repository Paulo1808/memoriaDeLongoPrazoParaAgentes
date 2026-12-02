# Plano de Execução — MemoryAI (Tema 11)

**Repositório oficial:** `C:\memoriaDeLongoPrazoParaAgentes\memoriaDeLongoPrazoParaAgentes`  
**Branch de trabalho:** `finalizacao-memoryai` (preservando `main` para revisão humana de PR)  
**Prazo final de entrega:** `02/12/2026`  
**Fonte oficial de requisitos:** [ENUNCIADO.md.md](./ENUNCIADO.md.md)

---

## Equipe e Estado de Participação

| Integrante | Origem da Informação | Estado no Repositório |
|---|---|---|
| Paulo Vinícius (RA: 2523992) | Histórico Git / `README_MEMORIA.md` | Ativo (commits verificados) |
| Bruno Nascimento de Melo (RA: 2410785) | Histórico Git / `README_MEMORIA.md` | Ativo (commits verificados) |
| Sany Pereira Silva | Histórico Git (`feat(chat)`) | Ativo (commit verificado) |
| Quarto integrante (nome não registrado) | Informado pela equipe | **Pendente de confirmação** (sem commits até o momento; participação em aberto para confirmação com o integrante e, se necessário, com o professor) |

> **Regra de integridade:** não excluir o quarto integrante automaticamente, não inventar nome, commits ou contribuições, e não marcar tarefas como concluídas sem evidência real.

---

## Etapas de Trabalho

O [status de continuidade](STATUS.md) registra a revalidação do Codex, o benchmark exploratório concluído, a execução revisada e o download da imagem do Ollama para a validação do Compose.

A revisão crítica reabriu a validação do ciclo de memória. O registro cronológico em `STATUS.md` acompanha a reprodução da corrida e das duplicatas, os testes de regressão, a integração real com Llama 3.2, o replay em diretório separado e o reteste da conversa `c06`.

### Etapa 1 — Auditoria (Concluída)
- Mapeamento completo dos arquivos e histórico Git.
- Identificação da raiz oficial (`memoriaDeLongoPrazoParaAgentes/`) e leitura integral de `ENUNCIADO.md.md`.
- Tabela de conformidade revisada diferenciando requisitos obrigatórios e recomendações.

### Etapa 2 — Planejamento e Ambiente (Em andamento — 01/12/2026)
- Branch `finalizacao-memoryai` ativa.
- Criação de `PLANO_EXECUCAO.md` e `STATUS.md`.
- Instalação/configuração do ambiente Python 3.12 (`.venv`) com `requirements-dev.txt` e `requirements-frontend.txt`.
- Correção dos placeholders `docs/pesquisa` e `evidencias/videos` (arquivos de 2 bytes) para diretórios reais.

### Etapa 3 — Correções do Sistema (01/12/2026)
- **Testes / CI:** renomear `tests/tests_llm.py` -> `tests/test_llm.py` e `tests/tests_eval_scoring.py` -> `tests/test_eval_scoring.py` para descoberta padrão pelo `pytest`.
- **SQLite / Concorrência (`src/backend/database.py`):** habilitar `PRAGMA journal_mode=WAL` e `timeout=30.0` para evitar bloqueios com `BackgroundTasks`.
- **Memória / Relevância (`src/backend/memory_service.py` e `src/backend/repository.py`):**
  - Corrigir `_compartilham_palavra` na trava de `delete` (normalização de acentos e suporte a termos curtos relevantes).
  - Implementar recuperação por relevância em `recuperar_memorias()` e na seleção de memórias para `aprender()`, garantindo continuidade mesmo acima de 20 memórias/sessões.
- **LGPD (`src/backend/routers/memories.py`):** manter `DELETE /memories` e avaliar endpoint de exportação (`GET /memories/export`) se agregador e simples.
- **Frontend (`src/frontend/app.py`):** isolar histórico visual por usuário selecionado, adicionar timeouts e checagem de status HTTP, busca/filtro, botão "Esquecer tudo" e feedback claro de atualização em background.
- **Avaliação (`eval/run_eval.py`, `eval/scoring.py`):** registrar tokens **por sessão** (extração + consulta) além dos tokens da pergunta final, eliminar `tempfile.mktemp` e evitar `IndexError` em saída vazia.

### Etapa 4 — Testes (01/12/2026)
- Ampliar testes cobrindo as correções (trava de `delete` com acento/termo curto, recuperação > 20 memórias, métricas de sessão no `eval/scoring.py`).
- Executar e registrar resultado real de `ruff check src tests eval` e `pytest --cov=src --cov-report=term-missing`.

### Etapa 5 — Avaliação Experimental (01/12/2026)
- Expandir `eval/data/conversas.json` para contemplar benchmark de **20 sessões simuladas**, além de casos de mudança, esquecimento seletivo e ausência de resposta.
- Executar `python -m eval.run_eval` contra o Ollama local (`llama3.2`) e salvar artefatos reais em `eval/results/`.
- Catalogar e analisar **>= 3 casos reais de falha** observados.

### Etapa 6 — Documentação (02/12/2026)
- Criar `README.md` na raiz (problema, arquitetura, instalação, variáveis de ambiente sem chaves, equipe com situação real do 4º integrante, ferramentas de IA e licenças).
- Completar `PROMPTS.md` com >= 10 interações documentadas (prompt, resposta, aceito/corrigido/descartado e motivo).
- Criar documentação técnica em `docs/*.md` com todos os 9 itens mínimos do enunciado.

### Etapa 7 — Evidências e Validação Docker (02/12/2026)
- **Docker Desktop (disponível — em validação):**
  - Validar `docker --version`, `docker compose version`, `docker info` e `docker compose up --build`.
  - Verificar comunicação entre `frontend`, `api` e `ollama` + disponibilidade de `llama3.2` via `ollama-pull`.
  - Testar fluxo completo dentro dos containers (subir do zero, `/health`, `/chat`, `/memories`, Streamlit).
  - Registrar logs reais de execução com data e hora em `evidencias/` e documentar comandos de reprodução para o professor.
- Preencher `evidencias/` com logs com timestamp, resultados/gráficos do `eval/`, análise de >= 3 falhas reais, captura do CI verde na branch/tag, histórico Git e `evidencias/README.md`.
- Roteiro de gravação do vídeo de 3 a 5 min (execução pelo usuário).

### Etapa 8 — Pesquisa ABNT (02/12/2026)
- Redigir trabalho acadêmico em padrão ABNT (12 a 20 páginas textuais, >= 8 referências sendo >= 4 fontes primárias verificadas) e gerar `docs/pesquisa-abnt.pdf`.

### Etapa 9 — Auditoria Final (02/12/2026)
- Verificação integral contra `ENUNCIADO.md.md` e rubrica.
- Revisão humana dos PRs antes de merge na `main` e criação da tag `v1.0`.
