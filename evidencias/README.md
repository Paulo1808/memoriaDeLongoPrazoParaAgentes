# Evidências da entrega

| Afirmação | Evidência | Conferência |
|---|---|---|
| Testes locais passam com 98% de cobertura | [Ruff](logs/ruff.txt), [Pytest](logs/pytest-replay.txt) | Execute os comandos do README |
| O cenário longo contém 20 sessões e fatos antigos | [Dataset](../eval/data/conversas.json), conversa `c06` | Confira a ordem das sessões e as perguntas finais |
| A avaliação mede acerto, referências a fatos antigos e tokens | [CSV](../eval/results/replay/resultados.csv), [JSON do teste](../eval/results/replay/resumo-teste.json), [tabelas](../eval/results/replay/tabelas.md), [gráfico](../eval/results/replay/comparacao-teste.svg), [execução UTC](logs/avaliacao.jsonl), [ambiente](logs/ambiente.txt) | [Reproduza o benchmark](../docs/DOCUMENTACAO_TECNICA.md#6-guia-de-avaliação-experimental). O [CSV exploratório](../eval/results/resultados.csv) preserva a primeira execução, com outro cálculo de custo |
| Há três falhas confirmadas no cenário longo | [Análise](FALHAS.md) | Localize `c06` e `A_memoria` no CSV e confira os estados da memória no JSONL |
| O Compose inicia Ollama, API e frontend, e o modelo está disponível | [Subida do Compose](logs/docker-compose-verificado.txt), [estado dos serviços](logs/docker-ps.txt), [logs com timestamps](logs/docker-servicos.txt) | Confira os serviços saudáveis e a saída `0` do `ollama-pull`. O endereço externo descoberto pelo Streamlit foi omitido dos logs publicados |
| O Docker persiste dados, separa usuários e recupera o dado atualizado no chat | [Registro da validação final](logs/docker-validacao-final.jsonl), [script de conferência](validar-compose.ps1) | Execute após `docker compose up --build`. O script usa contas demonstrativas e limpa seu registro sintético |
| O Streamlit valida entradas e permite administrar memórias | [Cinco capturas reais](capturas/), [passos no manual](../docs/DOCUMENTACAO_TECNICA.md#9-manual-do-usuário-passo-a-passo) | As capturas mostram busca vazia, erro de validação, adição, isolamento e exclusão |
| O vídeo comprova a execução a partir do zero | [Roteiro](ROTEIRO_VIDEO.md) | Gravação pela equipe |
| O manuscrito apresenta metodologia, resultados e limitações | [PDF](../docs/pesquisa-abnt.pdf), [fonte HTML](../docs/pesquisa/manuscrito.html) | Confira as 12 páginas textuais, a tabela de teste e os três casos discutidos |

## Checklist de entrega

- [x] Execução local de lint e testes registrada.
- [x] Dataset sintético com cenário de 20 sessões e script reproduzível.
- [x] Análise de três falhas confirmadas no benchmark revisado.
- [x] Resultados da comparação com replay, gráfico, tabelas e logs com timestamps.
- [x] Validação ponta a ponta e cinco capturas reais do Compose.
- [x] PDF e fonte disponíveis, com 12 páginas textuais e dez referências.
- [ ] Revisão do PDF pelos autores e confirmação dos dados institucionais.
- [ ] Dez interações reais no `PROMPTS.md`.
- [ ] Confirmação do quarto integrante e contribuição própria de cada integrante.
- [ ] PR revisado por outro integrante e integração contínua verde.
- [ ] Gravar e anexar vídeo de 3 a 5 minutos.
- [ ] Após revisão humana, preparar `v1.0` no commit da entrega, publicar com autorização, anexar link e captura do CI da tag e enviar o link ao professor.

A [página de status](../STATUS.md) registra os testes mais recentes e as pendências da equipe.
