# Registro de uso de IA na programação — MemoryAI

Este registro segue o enunciado: cada interação traz o prompt, um resumo da resposta e o que foi aceito, corrigido ou descartado, com o motivo.

**Como foi reconstruído.** As interações 4 a 9 foram recuperadas dos históricos locais do Antigravity CLI (`history.jsonl` e banco da conversa `9b1cfa62`) e do Codex CLI (`history.jsonl` e arquivo de sessão de 01/12/2026), com leitura somente. Datas e horários estão no fuso de Brasília (UTC-3). Os prompts aparecem **resumidos**, não literais, porque são longos; o texto integral permanece no histórico local da autora. As interações 1 a 3 são anteriores e **não foram encontradas nos históricos deste computador**: foram preservadas como estavam e marcadas para confirmação. As interações 10 a 14 são desta sessão de revisão, com o Claude Code; seus horários e textos vêm do histórico local do Claude Code (um único arquivo de sessão).

Itens marcados com **[CONFIRMAR]** não puderam ser comprovados pelo histórico e precisam ser confirmados ou corrigidos pelo integrante responsável.

---

## Interação 1 — Interface visual em Streamlit
- **Data / ferramenta:** 13/11/2026 (data do commit `b8dcbd8`, de Bruno Nascimento de Melo). **[CONFIRMAR]** ferramenta, modelo e data exata da conversa.
- **Prompt:** "Crie uma interface visual em Python usando Streamlit que se conecte à API local FastAPI (/chat e /memories) usando o header X-API-Key, permitindo conversar com o assistente Ollama e visualizar ou apagar memórias salvas na barra lateral."
- **Resposta (resumo):** gerou `src/frontend/app.py` com estado de sessão (`st.session_state`), seletor de usuários e painel lateral conectado à API.
- **Aceito / corrigido / descartado:** o arquivo foi aceito como base. Depois foi corrigido: o histórico visual passou a ser isolado por usuário, foram adicionados tempos limite, tratamento de erros HTTP, busca, exportação e exclusão total (ver interações 5 e 6). **[CONFIRMAR]** o que foi alterado na hora.

## Interação 2 — Dockerfile e requirements separados
- **Data / ferramenta:** 16/11/2026 (commit `1155416`, de Paulo Vinícius). **[CONFIRMAR]** ferramenta, modelo e data exata.
- **Prompt:** "Crie um dockerfile para fazer as instalaçoes necessarias dos requirements, backend e frontend."
- **Resposta (resumo):** gerou o `Dockerfile` e o `docker-compose.yml`, instalando `requirements.txt` e `requirements-frontend.txt`.
- **Aceito / corrigido / descartado:** aceito como ponto de partida. Mais tarde o Compose foi corrigido: serviços esperando o `ollama-pull` terminar com sucesso, verificações de saúde reais e portas somente em `127.0.0.1` (ver interação 6).

## Interação 3 — Protocolo de avaliação e LGPD
- **Data / ferramenta:** **[CONFIRMAR]** (não localizada nos históricos).
- **Prompt:** "Crie uma pasta eval para registrar os protocolos escritos e LICENSE da LGPD."
- **Resposta (resumo):** gerou arquivos da pasta `eval`, `ruff.toml` e `LICENSE`.
- **Aceito / corrigido / descartado:** `LICENSE` e `ruff.toml` aceitos. O protocolo de avaliação foi totalmente revisado depois (interações 6 e 7). **[CONFIRMAR]** que a licença escolhida (MIT) foi decisão do grupo; "LICENSE da LGPD" no prompt original não corresponde a uma licença de software.

---

## Interação 4 — Auditoria inicial do projeto
- **Data:** 01/12/2026, 16:07. **Ferramenta:** Antigravity CLI (modelo registrado nos logs: `gemini-4-hydrogen-high`).
- **Prompt (resumo):** examinar integralmente o projeto em modo somente leitura, mapear estrutura, procurar o enunciado, comparar com o Tema 11, listar problemas técnicos e entregáveis faltantes, com tabela de conformidade e plano. Sem modificar arquivos nem instalar dependências, e aguardar a próxima instrução. Proibido inventar requisitos se o enunciado não existisse.
- **Resposta (resumo):** relatório de auditoria sem alterações. Detectou **dois repositórios Git aninhados** (a pasta externa com todos os arquivos apagados no working tree e a interna com o projeto), avisou que o enunciado não estava no diretório e que não rodou testes por falta de dependências. A IA respeitou a restrição de não inventar requisitos.
- **Aceito / corrigido / descartado:** aceito o diagnóstico da estrutura duplicada. Como o enunciado não estava disponível, a análise de conformidade ficou provisória e foi **refeita** na interação 5.
- **Justificativa humana:** o prompt exigiu parar e esperar. A autora forneceu o enunciado em seguida.

## Interação 5 — Definição da raiz oficial e refação da conformidade
- **Data:** 01/12/2026, 16:19. **Ferramenta:** Antigravity CLI (`gemini-4-hydrogen-high`).
- **Prompt (resumo):** o enunciado foi colocado na raiz; refazer a tabela de conformidade usando-o como fonte principal; **a pasta interna é o repositório oficial** (confirmar com `git rev-parse --show-toplevel`); não excluir nem mover a pasta externa; copiar `GEMINI.md` para a pasta interna; separar obrigatórios de opcionais; atualizar o plano para o prazo de 02/12/2026; ainda sem alterações de código.
- **Resposta (resumo):** confirmou a raiz oficial, localizou o enunciado (`ENUNCIADO.md.md`, extensão duplicada), copiou o `GEMINI.md`, e apontou diferenças importantes: exigência de 20 sessões simuladas, de custo em tokens por sessão, e que a medição de tokens do `run_eval.py` só contava a pergunta final. Observou que PostgreSQL, pgvector e embeddings são stack **sugerida**, e SQLite é aceitável.
- **Aceito / corrigido / descartado:** aceito. A decisão sobre qual das duas pastas usar partiu da autora, que corrigiu a ambiguidade deixada pela auditoria anterior.
- **Justificativa humana:** a interna contém o projeto mais recente, com a branch `main` limpa (informado no prompt).

## Interação 6 — Quarto integrante, Docker e início das correções
- **Data:** 01/12/2026, 16:41 e 16:56. **Ferramenta:** Antigravity CLI (`gemini-4-hydrogen-high`).
- **Prompt (resumo):** (a) existe um quarto integrante sem participação nem commits: não excluí-lo, não inventar nome ou contribuições, manter "pendente de confirmação"; (b) o Docker ainda não estava instalado: não declarar o requisito concluído sem `docker --version`, `docker compose version`, `docker info` e `docker compose up`; (c) autorização para as correções técnicas e o ambiente Python 3.12 na branch `finalizacao-memoryai`, sem merge na `main`. Em seguida, atualização informando que o Docker (Engine 29.10.1, Compose 5.8.1, `hello-world` ok) estava funcionando, autorizando-o a construir e testar o projeto.
- **Resposta (resumo):** criou a branch, instalou Python 3.12.10 e a `.venv`, renomeou testes com nome fora do padrão (`tests_*.py` para `test_*.py`), ativou WAL e tempo limite no SQLite, melhorou a recuperação de memórias antigas, o tratamento de acentos no esquecimento, o isolamento do histórico por usuário no frontend, adicionou `GET /memories/export` (LGPD) e a conversa `c06` de 20 sessões, e relatou 62 testes e 98% de cobertura. Também enfrentou erros 503 e 429 da API do modelo durante a sessão.
- **Aceito / corrigido / descartado:** aceito como base, mas **não considerado definitivo**: a própria autora condicionou "Docker concluído" à validação real, e o relatório de testes foi revalidado depois por outra ferramenta (interação 7). O quarto integrante permanece como pendente.
- **Justificativa humana:** evitar afirmar requisitos sem prova e não atribuir trabalho a quem não o fez.

## Interação 7 — Retomada com outra ferramenta após o fim da cota
- **Data:** 01/12/2026, 17:12. **Ferramenta:** Codex CLI (modelo registrado: `gpt-6.2-sol`).
- **Prompt (resumo):** o Antigravity esgotou a cota; assumir o projeto, ler os sete arquivos de contexto, confirmar a raiz e a branch, preservar alterações locais (sem `reset --hard`, `clean` ou force push), **revalidar** os resultados do agente anterior sem refazer tudo, concluir os obrigatórios do enunciado, manter `STATUS.md` atualizado e não parar em um plano.
- **Resposta (resumo):** confirmou ambiente, Ruff e 62 testes; viu que uma avaliação já estava em andamento e que seu cálculo de custo comparava percursos diferentes (A contava todas as chamadas de aprendizado, B só a consulta final). Revisou o protocolo para reproduzir as sessões nas duas condições, validou o Docker Compose real (comunicação, persistência, isolamento, 404 após exclusão) e fez cinco capturas e logs. Pediu à autora o histórico de IA e os dados da folha de rosto.
- **Aceito / corrigido / descartado:** aceito o novo protocolo; o experimento antigo foi **preservado como exploratório** (`eval/results/resultados.csv`) e descartado como comparação principal por ser inconsistente.
- **Justificativa humana:** o enunciado exige baseline comparável; a IA anterior havia medido custos diferentes nas duas condições.

## Interação 8 — Correção crítica da confiabilidade da memória
- **Data:** 01/12/2026, 19:02. **Ferramenta:** Codex CLI (`gpt-6.2-sol`).
- **Prompt (resumo):** em testes manuais no Streamlit a autora percebeu que o agente nem sempre guardava informações, criava duplicatas, não esquecia certos fatos, e que informações excluídas podiam voltar pelo histórico ou ser regravadas. Pediu reproduzir os problemas antes de corrigir, investigar causas reais (extração, duplicatas, concorrência no SQLite, histórico enviado ao modelo, versão do código no Docker) e corrigir todo o ciclo extração → validação → normalização → deduplicação → armazenamento → recuperação → esquecimento. Pediu **"não considere a aprovação dos testes como prova suficiente"**, proibiu soluções feitas só para enganar o benchmark e solicitou commits locais.
- **Resposta (resumo):** reproduziu a duplicata residual (o banco aceitava dois registros equivalentes e o esquecimento removia apenas um), uma corrida em que uma extração já iniciada recriou a memória logo após a exclusão total, e constatou que o histórico do Streamlit era só visual. Implementou identidade de fatos, deduplicação sob transação, revisão de memória por usuário para cancelar turnos antigos, exclusão por escopo, e passou a testar com Ollama real. Descobriu ainda que a frase "Nos fins de semana…" não chegava ao SQLite e ajustou o reconhecimento de hábitos. Resultado informado: 86 testes e 98% de cobertura, Docker com o código novo.
- **Aceito / corrigido / descartado:** aceito. Limitação reconhecida: a interpretação de candidatos pelo Llama 3.2 continua sujeita a perda de nuances; o benchmark de `c06` precisou ser reexecutado e os resultados anteriores foram preservados como histórico.
- **Justificativa humana:** os testes automatizados passavam, mas o uso real mostrou o defeito; a autora decidiu priorizar a funcionalidade central.

## Interação 9 — Pesquisa acadêmica e conferência das referências
- **Data:** 01/12/2026 (durante a sessão do Codex acima). **Ferramenta:** Codex CLI (`gpt-6.2-sol`), com buscas na web registradas na sessão sobre as normas ABNT.
- **Prompt (resumo):** "Prioridade 5" do prompt de continuidade (interação 7): produzir `docs/pesquisa-abnt.pdf` com 12 a 20 páginas textuais, normas ABNT, pelo menos 8 referências verificáveis (4 fontes primárias), metodologia, arquitetura, resultados reais, falhas e conclusão; "não invente referências, autores, resultados ou citações" e preservar os arquivos-fonte.
- **Resposta (resumo):** montou o manuscrito HTML com dez referências, formatação A4 e margens ABNT, gráfico e tabela de teste, e exportou um PDF.
- **Aceito / corrigido / descartado:** aceito como rascunho. **Pendente:** a equipe precisa conferir cada referência nos links originais e preencher capa e folha de rosto com dados reais. **[CONFIRMAR]** que a conferência foi feita.

---

## Interação 10 — Auditoria técnica e acadêmica independente
- **Data:** 01/12/2026, 20:35. **Ferramenta:** Claude Code (modelo Claude Sonnet 5.5).
- **Prompt (literal, abertura):** "Atue como auditor técnico e acadêmico independente do projeto MemoryAI. A entrega é amanhã, 02/12/2026." **Resumo do restante:** atuar como auditor independente, ler o enunciado, validar as afirmações dos agentes anteriores em vez de confiar nelas, executar testes reais e entregar relatório com matriz de conformidade, bugs com arquivo e linha, pendências e plano priorizado, sem modificar nada e sem subagentes.
- **Resposta (resumo):** Ruff limpo, 86 testes e 98% de cobertura; smoke test real com Ollama (duplicatas, atualização, esquecimento seletivo, isolamento, exclusão total). Achou: 5 commits locais sem push, ausência de tag, vídeo e 4º integrante, `PROMPTS.md` com 5 interações, resultados do benchmark anteriores às últimas correções, amostra de 12 perguntas, e um bug de resposta desatualizada no chat (dizia "ainda mora em Recife" após mudar para Fortaleza). Estimou 21,5 de 31 requisitos obrigatórios.
- **Aceito / corrigido / descartado:** relatório aceito. A estimativa de 69% é contagem da própria IA, não nota, e foi tratada assim.

## Interação 11 — Correção do bug de resposta desatualizada
- **Data:** 01/12/2026, 20:45. **Ferramenta:** Claude Code (Claude Sonnet 5.5).
- **Prompt (resumo):** "Autorizo, pode seguir com as implementações."
- **Resposta (resumo):** em `src/backend/routers/chat.py`, quando o fato foi atualizado ou o modelo alega ter salvo algo, a resposta é trocada por um aviso neutro; 2 testes novos (88 passam, 98%).
- **Aceito / corrigido / descartado:** a IA **descartou reordenar** a rota para aprender antes de responder, porque quebraria testes e o protocolo do benchmark; escolheu a correção mínima. Não fez commit, push nem tag, por serem ações externas.

## Interação 12 — Unificação da pesquisa com a de outro membro
- **Data:** 01/12/2026, 20:49. **Ferramenta:** Claude Code (Claude Sonnet 5.5).
- **Prompt (literal, trecho):** "essa foi a pesquisa feita pelo outro membro do grupo, não sei se já foi feita aqui, mas caso tenha sido, compare as duas e extraia o melhor que conseguir de ambas" (com o PDF anexado). **Resumo do restante:** comparar o PDF de pesquisa de outro integrante com o manuscrito do projeto, extrair o melhor de ambos, listar o que falta e criar um guia passo a passo para leigos.
- **Resposta (resumo):** o PDF do colega é uma revisão de literatura de nove sistemas, sem experimento próprio, com 8 páginas textuais e capa com dados duvidosos (pós-graduação, universidade federal, orientador em branco). Foi aproveitado apenas o referencial (MemoryBank, Mem0, A-MEM, LLMLingua), com comparação honesta dos tokens (Mem0 relata mais de 90% de economia; o MemoryAI, cerca de 18%), e criado `GUIA_FINALIZACAO.md`.
- **Aceito / corrigido / descartado:** o PDF do colega **foi descartado como substituto** (a rubrica exige avaliação experimental própria); as 4 referências novas ficaram **sujeitas à conferência humana** nos links originais.

## Interação 13 — Recuperação dos históricos para este registro
- **Data:** 01/12/2026, 21:11. **Ferramenta:** Claude Code (Claude Sonnet 5.5).
- **Prompt (resumo):** recuperar os históricos locais do Antigravity, Gemini e Codex relacionados ao MemoryAI para completar o `PROMPTS.md` com 12 a 15 interações reais, sem inventar nada, sem copiar credenciais e sem alterar os históricos nem outros arquivos.
- **Resposta (resumo):** encontrou uma conversa do Antigravity (4 prompts) e uma sessão do Codex (2 prompts), ambas de 01/12/2026, e reconstruiu as interações 4 a 9 a partir delas, sem ler `auth.json`. Nada foi encontrado do Gemini CLI além de metadados.
- **Aceito / corrigido / descartado:** o que não estava nos históricos (interações 1 a 3 e partes da 9) ficou marcado **[CONFIRMAR]** em vez de ser preenchido por suposição.

## Interação 14 — Incluir os prompts enviados ao Claude Code
- **Data:** 01/12/2026, 21:16. **Ferramenta:** Claude Code (Claude Sonnet 5.5).
- **Prompt (literal):** "pegue tambem os prompts que enviei a você se possivel"
- **Resposta (resumo):** localizou o histórico da sessão (`~/.claude/projects/...`), confirmou que só existe uma sessão do projeto com 5 prompts do usuário, e atualizou as interações 10 a 13 com horário e texto literal do prompt.
- **Aceito / corrigido / descartado:** aceito. Os prompts 10 e 13 são longos e seguem resumidos, com a abertura literal.

---

## Pendências de confirmação pela equipe
1. Ferramenta, modelo e data das interações 1, 2 e 3 (anteriores a 01/12/2026, não encontradas neste computador).
2. Se a conferência das referências (interação 9) foi feita pela equipe. O que a IA apresentou como "referências verificadas" está registrado apenas no `STATUS.md`, e a verificação não é comprovada pelo histórico.
3. Se o quarto integrante participou de alguma interação.
4. Revisar os resumos de prompt (4 a 9) em relação ao texto integral guardado no histórico local.
