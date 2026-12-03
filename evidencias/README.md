# Evidências da entrega

## Avaliação final (02/12/2026 UTC, código atual)

Reexecução completa de `python -m eval.run_eval --split todos --out eval/results/final` (58 sessões, 32 consultas, `llama3.2` Q4_K_M, Ollama 0.40.19). Os resultados anteriores permanecem em `eval/results/replay/` e `eval/results/resultados.csv`. Teste (12 perguntas): memória 11/12 acertos, 1 termo proibido, 620,5 tokens/sessão; histórico 7/12, 4 termos proibidos, 1.107,4 tokens/sessão. Execução única com temperatura 0,7: diferenças pequenas não são conclusivas.

| Afirmação | Evidência | Conferência |
|---|---|---|
| Resultados finais do benchmark | [CSV](../eval/results/final/resultados.csv), [tabelas](../eval/results/final/tabelas.md), [gráfico](../eval/results/final/comparacao-teste.svg), [JSON](../eval/results/final/resumo-teste.json), [log UTC](logs/avaliacao-final.jsonl) | Reexecute o comando acima e gere as tabelas com `python -m eval.report eval/results/final` |
| Reteste de c06 após a correção do esquecimento | [CSV](../eval/results/final-c06/resultados.csv), [tabelas recompostas](../eval/results/final-reteste/tabelas.md), [log](logs/avaliacao-final-c06.jsonl) | Memória 12/12, 631,4 tokens/sessão. Teste não independente: c06 já era conhecida |
| Falha 1 (corrigida): esquecimento não remove "pratica bateria nos fins de semana" (c06, sessão 16) | CSV (`c06`, `esquecimento`, `A_memoria`) e log, estado das sessões 3 e 16 | Reproduzível em banco isolado: `esquecer` devolve 0 remoções |
| Falha 2: extração inválida perde "Duna" (c06, sessão 9) | Log, sessão 9, aviso `extracao_incompleta` | Estado das sessões 9 e 10 sem o livro |
| Falha 3: o histórico completo não identifica Rust (c06, longo) | CSV (`c06`, `longo`, `B_historico`) | Maior prompt B: 3.431 tokens |

Resumo da comparação: veja a Tabela 2 do [manuscrito](../docs/pesquisa/manuscrito.html). Os itens da seção anterior que citam 98%, 62 testes e `replay` continuam válidos como registro histórico.

## Revisão de confiabilidade

Os [resultados anteriores](../eval/results/replay/tabelas.md) permanecem preservados. A suíte determinística, o benchmark acadêmico e a prova de integração com Ollama têm caminhos distintos. A [prévia do SQLite do Compose](logs/duplicatas-volume.json) registra quantos equivalentes foram encontrados no volume em uso. O backup foi feito no volume antes da migração de esquema. A prévia não modifica os registros.

- [Casos e causas verificados](FALHAS.md#reprodução-e-causa-na-revisão-de-confiabilidade)
- [Testes e cobertura após a correção](logs/pytest-confiabilidade.txt)

| Afirmação | Evidência | Conferência |
|---|---|---|
| Testes locais passam com 98% de cobertura | [Ruff](logs/ruff.txt), [Pytest final: 89 testes](logs/pytest-final.txt), [Pytest anterior](logs/pytest-replay.txt) | Execute os comandos do README |
| O cenário longo contém 20 sessões e fatos antigos | [Dataset](../eval/data/conversas.json), conversa `c06` | Confira a ordem das sessões e as perguntas finais |
| A avaliação mede acerto, referências a fatos antigos e tokens | [CSV](../eval/results/replay/resultados.csv), [JSON do teste](../eval/results/replay/resumo-teste.json), [tabelas](../eval/results/replay/tabelas.md), [gráfico](../eval/results/replay/comparacao-teste.svg), [execução UTC](logs/avaliacao.jsonl), [ambiente](logs/ambiente.txt) | [Reproduza o benchmark](../docs/DOCUMENTACAO_TECNICA.md#6-guia-de-avaliação-experimental). O [CSV exploratório](../eval/results/resultados.csv) preserva a primeira execução, com outro cálculo de custo |
| Há três falhas confirmadas no cenário longo | [Análise](FALHAS.md) | Localize `c06` e `A_memoria` no CSV e confira os estados da memória no JSONL |
| O Compose inicia Ollama, API e frontend, e o modelo está disponível | [Subida do Compose](logs/docker-compose-verificado.txt), [estado dos serviços](logs/docker-ps.txt), [logs com timestamps](logs/docker-servicos.txt) | Confira os serviços saudáveis e a saída `0` do `ollama-pull`. O endereço externo descoberto pelo Streamlit foi omitido dos logs publicados |
| O Docker persiste dados, separa usuários e recupera o dado atualizado no chat | [Registro da validação final, 03/12/2026 UTC, com o código da entrega](logs/docker-validacao-final.jsonl), [script de conferência](validar-compose.ps1) | Execute após `docker compose up --build`. O script usa contas demonstrativas e limpa seu registro sintético |
| O Streamlit valida entradas e permite administrar memórias | [Cinco capturas reais](capturas/), [script que as gerou no Streamlit em execução](capturar.py) (requer Playwright), [passos no manual](../docs/DOCUMENTACAO_TECNICA.md#9-manual-do-usuário-passo-a-passo) | As capturas mostram busca vazia, erro de validação, adição, isolamento e exclusão |
| A integração contínua (Ruff, Pytest e build Docker) passa | [Execução Tests #17](https://github.com/Paulo1808/memoriaDeLongoPrazoParaAgentes/actions/runs/47007588510), [captura](capturas/06-ci-verde.png) | Abra a aba Actions; a execução da tag `v1.0` também fica registrada lá |
| O vídeo mostra a execução do sistema (3 min 58 s) | [Vídeo](MemoryAI_video_editado.mp4), [roteiro](ROTEIRO_VIDEO.md) | Conteúdo conferido pela equipe. Assista e compare com o código da tag |
| O manuscrito apresenta metodologia, resultados e limitações | [PDF](../docs/pesquisa-abnt.pdf), [fonte HTML](../docs/pesquisa/manuscrito.html) | Confira as 15 páginas textuais, as tabelas de teste e os três casos discutidos |

## Checklist de entrega

- [x] Execução local de lint e testes registrada.
- [x] Dataset sintético com cenário de 20 sessões e script reproduzível.
- [x] Análise de três falhas confirmadas no benchmark revisado.
- [x] Resultados da comparação com replay, gráfico, tabelas e logs com timestamps.
- [x] Validação ponta a ponta e cinco capturas reais do Compose.
- [x] PDF e fonte disponíveis, com 15 páginas textuais e 14 referências.
- [x] Dados institucionais e autores na capa; 14 referências conferidas nas fontes originais.
- [x] Pelo menos dez interações no `PROMPTS.md` (14 registradas).
- [x] Histórico Git com commits dos quatro integrantes. Pull requests: #1 (Bruno) aprovado formalmente e mesclado; #2 e #3 (Sany) mesclados por outro integrante (Paulo) e aprovados formalmente ("Approve") no GitHub por Bruno, com a aprovação registrada após o merge; nenhum PR foi mesclado ou aprovado pelo próprio autor.
- [x] Integração contínua verde: [execução Tests #17](https://github.com/Paulo1808/memoriaDeLongoPrazoParaAgentes/actions/runs/47007588510), commit `086f983`, 54 s ([captura](capturas/06-ci-verde.png)).
- [x] Vídeo de 3 min 58 s anexado.
- [x] Tag `v1.0` criada no commit da entrega; o link da execução do CI da tag é enviado junto com o link do repositório.

A [página de status](../STATUS.md) registra os testes mais recentes e as pendências da equipe.
