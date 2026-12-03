# Status do Projeto — MemoryAI

## Entrega — 02/12/2026

- Pendências anteriores concluídas: vídeo gravado pelo quarto integrante (`evidencias/MemoryAI_video_editado.mp4`), commits dos quatro integrantes, pull requests #1, #2 e #3 revisados e aprovados por outro membro, CI verde e tag `v1.0` no commit da entrega, na branch `main`.
- Testes finais: Ruff sem ocorrências; 89 testes passaram com 98% de cobertura ([log](evidencias/logs/pytest-final.txt)).
- As seções abaixo são o registro histórico de cada etapa e mantêm os números e pendências da data em que foram escritas.

## Avaliação final — 02/12/2026 (UTC)

- Reexecutado `eval.run_eval --split todos --out eval/results/final` (58 sessões, 32 consultas). Teste: memória 11/12 e 620,5 tokens/sessão; histórico 7/12 e 1.107,4. Resultados anteriores preservados. Falhas reais: esquecimento não remove "pratica bateria" (causa reproduzida), extração inválida perdeu "Duna", e o histórico falhou em c06. Manuscrito, `evidencias/README.md` e `FALHAS.md` atualizados. A falha de esquecimento foi corrigida em `memory_service.py` (teste novo, 89 testes, 98%) e c06 reexecutada: memória 12/12, 631,4 tokens (`eval/results/final-reteste/`). A extração inválida reapareceu (sessão 17).

## Auditoria independente e correções — 01/12/2026

- Auditoria registrou 5 commits locais sem push, ausência de tag `v1.0`, vídeo e 4º integrante, `PROMPTS.md` com 5 interações e resultados do benchmark anteriores às últimas correções do código.
- Corrigido em `src/backend/routers/chat.py`: a resposta gerada antes do aprendizado podia contradizer o banco após uma atualização (ex.: "Você ainda mora em Recife" depois de mudar para Fortaleza) ou alegar ter salvo algo ("Estou salvo que..."). Agora, nesses casos, a resposta é neutra. Dois testes novos cobrem o comportamento.
- Ruff sem ocorrências; 88 testes passaram, cobertura de 98%.
- Ainda dependem da equipe: vídeo, 4º integrante, histórico real do `PROMPTS.md`, reexecução do benchmark com o código final, PDF regenerado, push, PR revisado, CI verde e tag `v1.0`.

## Correção de confiabilidade — 01/12/2026

- O Docker servia o mesmo `memory_service.py` da árvore de trabalho de `83890ae` antes da correção. O registro da reprodução e o replay anterior preservam a falha em que a exclusão de um ID deixou outra cópia disponível.
- O frontend enviava somente o turno atual. Seu histórico era visual. A corrida era possível entre a exclusão SQLite e o aprendizado executado depois da resposta. A extração antiga aceitava `add` sem uma chave única e tratava JSON inválido como ausência de fatos.
- O código novo usa fatos atômicos apoiados na mensagem atual, deduplicação por usuário sob transação, revisão de memória para invalidar turnos antigos e exclusões confirmadas antes da resposta. A mensagem do modelo na interface cede espaço ao resultado verificado do banco para perguntas pessoais reconhecidas.
- Ruff e 85 testes passaram com 98% de cobertura na primeira revisão. O Compose foi reconstruído após a cópia SQLite e a prévia somente leitura encontrou zero duplicatas no volume em uso. O navegador confirmou a interface e a contagem ligada à API.
- Durante o novo replay, a sessão 3 de `c06` ainda omitiu hábitos introduzidos por “Nos fins de semana”. Foi acrescentado reconhecimento do qualificador habitual com preservação de atividades separadas. A execução completa em andamento será preservada, e `c06/A_memoria` será repetido separadamente para verificar extração e exclusão com a revisão final.

## Continuidade com Codex — 01/12/2026

- Raiz oficial e branch `finalizacao-memoryai` confirmadas. As alterações locais foram preservadas.
- Python 3.12.10, Ruff sem ocorrências e Pytest com 62 aprovados, 1 aviso de depreciação e 98% de cobertura confirmados antes da revisão do avaliador. As ferramentas do host precisaram de execução fora do sandbox.
- A avaliação iniciada antes da retomada terminou e gerou `eval/results/resultados.csv` e `eval/results/resumo.json`. Ela é exploratória. O método antigo incluía todas as chamadas de aprendizado no custo de A e apenas a consulta final no custo de B.
- O comparativo revisado terminou às 20:51:08 UTC. Foram 58 sessões reproduzidas e 32 consultas nas duas condições, com 20 sessões em `c06` por condição. No split de teste, a memória acertou 9/12, mencionou termo proibido em 1/12 e usou 1.010,6 tokens/sessão. O histórico acertou 6/12, mencionou termo proibido em 4/12 e usou 1.231,7 tokens/sessão. O [índice de evidências](evidencias/README.md) contém o CSV, JSON, tabelas, gráfico e logs. A análise confirmou três falhas em `c06`, incluindo uma memória duplicada que persistiu após o pedido de esquecimento.
- Docker Engine 29.10.1 e Compose 5.8.1 responderam. O primeiro `up --build --wait` baixou o modelo, `ollama-pull` saiu com código 0 e a API e o Streamlit subiram. O teste real comprovou comunicação interna, adição, consulta, 404 entre contas, atualização, persistência após reinício, recuperação do valor atualizado pelo chat e 404 após exclusão. Cinco capturas reais estão em `evidencias/capturas/`. A configuração foi então revisada para publicar as portas somente no loopback e verificar a saúde real do frontend.
- O Pytest do avaliador revisado também registrou 62 aprovados, 1 aviso e 98% de cobertura em `evidencias/logs/pytest-replay.txt`. O commit local `66c3423` preserva as mudanças anteriores de código e o protocolo revisado.
- O manuscrito acadêmico ganhou a tabela e o gráfico do teste com replay, além da discussão das três falhas confirmadas. O HTML fonte com dez referências verificadas fica em `docs/pesquisa/`.
- A exportação final de trabalho foi conferida em A4, com 20 páginas totais e 12 textuais, numeradas de 6 a 17. A equipe ainda precisa validar a capa, a folha de rosto e as referências antes do envio.
- O histórico Git contém commits dos três integrantes identificados. O `PROMPTS.md` tem quatro interações reais após o registro desta retomada. Foram solicitados o histórico de prompts e os dados institucionais para a folha de rosto. A equipe precisa confirmar o quarto integrante.
- A configuração final do Compose voltou a passar na validação com API, frontend e Ollama saudáveis. Os logs, capturas, dados experimentais, análise e roteiro do vídeo estão indexados em `evidencias/README.md`. Ainda faltam a gravação, a revisão humana, o CI da tag e a publicação autorizada.

**Última atualização:** 02/12/2026  
**Branch da entrega:** `main` (tag `v1.0`); a branch `finalizacao-memoryai` foi usada durante a finalização.

---

## Etapa 1 — Auditoria (Concluída)
- **Atividades realizadas:**
  - Mapeamento completo de arquivos e diretórios.
  - Confirmação do repositório oficial via `git rev-parse --show-toplevel`.
  - Leitura integral de `ENUNCIADO.md.md` e `GEMINI.md`.
  - Tabela de conformidade revisada diferenciando requisitos obrigatórios e recomendações.
- **Arquivos modificados:**
  - `GEMINI.md` copiado para a raiz do repositório interno (original externo preservado).
- **Testes executados:** Nenhum (somente leitura/auditoria).
- **Resultados reais:** Diagnóstico completo registrado.
- **Problemas encontrados:** Enunciado inicialmente ausente (fornecido como `ENUNCIADO.md.md`), Python 3.15.2 sem dependências, placeholders de 2 bytes em `docs/pesquisa` e `evidencias/videos`, e arquivos `tests_*.py` fora do padrão do `pytest`.
- **Próxima etapa:** Etapa 2.

---

## Etapa 2 — Planejamento e Ambiente Python 3.12 (Concluída)
- **Atividades realizadas:**
  - Criada e ativada a branch `finalizacao-memoryai` a partir de `main`.
  - Criados `PLANO_EXECUCAO.md` e `STATUS.md` registrando a composição real da equipe (Paulo Vinícius, Bruno Nascimento de Melo, Sany Pereira Silva e 4º integrante com participação **pendente de confirmação**, sem inventar nome ou contribuições).
  - Instalado Python `3.12.10` no host e criado ambiente virtual `.venv` com `requirements-dev.txt` e `requirements-frontend.txt`.
  - Substituídos os arquivos placeholder de 2 bytes `docs/pesquisa` e `evidencias/videos` por diretórios reais.
  - Verificado que o servidor Ollama local está ativo (`llama3.2:latest`, `qwen2.5:7b`).
- **Status Docker:** **Pendente** (instalador baixado pelo usuário; validação só será concluída após executar `docker --version`, `docker compose version`, `docker info` e `docker compose up`).
- **Próxima etapa:** Etapa 3.

---

## Etapa 3 — Correções do Sistema (Concluída)
- **Atividades realizadas:**
  - Renomeados `tests/tests_llm.py` -> `tests/test_llm.py` e `tests/tests_eval_scoring.py` -> `tests/test_eval_scoring.py`.
  - `src/backend/database.py`: ativados `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=30000` e `timeout=30.0`.
  - `src/backend/memory_service.py`: normalização de acentos e suporte a termos curtos na trava de `delete` (`_compartilham_palavra`), recuperação por relevância + grupos conceituais em `recuperar_memorias()` e uso em `aprender()` para manter continuidade além de 20 memórias.
  - `src/backend/repository.py` e `src/backend/routers/memories.py`: adicionado endpoint `GET /memories/export` para exportação LGPD por usuário.
  - `src/frontend/app.py`: histórico visual isolado por usuário (`messages_by_user`), timeouts nas requisições, verificação de status HTTP, busca por texto e categoria, adição manual de memória, botão "Esquecer tudo", download JSON LGPD e orientação sobre processamento em background.
  - `docker-compose.yml`: adicionados `condition: service_completed_successfully` para `ollama-pull` e `healthcheck` na `api` (ainda pendente de validação real no Docker Desktop).
  - `eval/scoring.py` e `eval/run_eval.py`: contabilização de `tokens_sessao_total` / `tokens_sessao_medio`, snapshot SQLite com `wal_checkpoint` por conversa, uso de `tempfile.TemporaryDirectory()` com restauração de estado e proteção contra lista vazia.
  - `eval/data/conversas.json`: adicionada conversa `c06` (split `teste`) com **20 sessões simuladas**, mudança de cidade, esquecimento seletivo e pergunta sem resposta.
- **Arquivos modificados:**
  - `src/backend/database.py`, `src/backend/memory_service.py`, `src/backend/repository.py`, `src/backend/routers/memories.py`, `src/frontend/app.py`, `docker-compose.yml`, `eval/scoring.py`, `eval/run_eval.py`, `eval/data/conversas.json`, `tests/test_llm.py`, `tests/test_eval_scoring.py`.
- **Próxima etapa:** Etapa 4.

---

## Etapa 4 — Testes Automatizados e Lint (Concluída)
- **Atividades realizadas:**
  - Adicionados novos testes para `GET /memories/export`, trava de `delete` sem acento/termo curto, recuperação relevante > 20 memórias, atualização de memória antiga em `aprender()`, métrica `tokens_sessao_medio` e execução mockada de `eval.run_eval.main`.
- **Arquivos modificados:**
  - `tests/test_memories.py`, `tests/test_chat.py`, `tests/test_eval_scoring.py`.
- **Testes executados:**
  - `.venv\Scripts\ruff.exe check src tests eval`
  - `.venv\Scripts\pytest.exe --basetemp="<scratch>\pytest_tmp" --cov=src --cov-report=term-missing`
- **Resultados reais:**
  - `ruff`: `All checks passed!`
  - `pytest`: **62 passed, 0 failed** (1 warning de depreciação do `starlette.testclient` com `httpx`), cobertura total em `src/`: **98%** (334 statements, 6 missed).
- **Problemas encontrados:**
  - A pasta padrão `%TEMP%\pytest-of-<usuário>` retornou `[WinError 5] Acesso negado` no Windows ao usar `tmp_path`; contornado na execução local via `--basetemp` apontando para diretório gravável (em Linux/GitHub Actions o padrão funciona normalmente).
  - O primeiro teste de `aprender()` revelou que `"Me mudei para Fortaleza"` não compartilhava radical com `"O usuário mora em Recife."`; corrigido com grupos conceituais em `memory_service.py` e validado em seguida.
- **Próxima etapa:** Etapa 5 — Avaliação experimental real com Ollama (`eval/run_eval.py --split todos`).
