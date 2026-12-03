# Falhas observadas no benchmark

## Execução final (02/12/2026 UTC, `eval/results/final/`)

| Falha | Evidência | Causa comprovada ou hipótese |
|---|---|---|
| c06, "Qual instrumento musical eu toco?": a memória respondeu "O usuário pratica bateria nos fins de semana" depois do pedido de esquecimento da sessão 16. | CSV final e log (estado nas sessões 3 e 16). | Comprovada: em banco isolado, `esquecer` retorna 0 remoções para "que eu toco bateria, vendi o instrumento e parei de praticar", porque os termos do pedido não estão no registro, que usa "pratica". Não é duplicata. **Corrigida** em `memory_service.py` (teste `test_esquecer_ignora_explicacao_depois_da_virgula`); no reteste de c06 a memória acertou 12/12 (`eval/results/final-reteste/`). |
| c06, sessão 9: "Meu livro favorito é Duna e adoro ficção científica" não foi gravado. | Log: sessão 9 com `extracao_incompleta`; estado das sessões 9 e 10 sem o livro. | O modelo não devolveu saída válida nas duas tentativas. Perda silenciosa para o usuário, sem pergunta no benchmark que a detecte. |
| c06, "gata e estudo à noite": o histórico completo não citou Rust e sugeriu inglês ou espanhol. | CSV final (`B_historico`, `longo`). | Hipótese: contexto de 3.431 tokens (janela de 4.096) dificulta localizar o fato. A memória acertou. |

Limitação adicional: o fato "tem gata chamada Luna mês passado" guarda um marcador temporal que ficará impreciso.


## Reprodução e causa na revisão de confiabilidade

O [registro de reprodução](logs/confiabilidade-antes.jsonl) inclui uma duplicata sem restrição no SQLite e uma exclusão baseada em um ID que deixou um registro equivalente. O teste real anterior em `c06`, abaixo, mostra a mesma consequência na resposta do usuário. No código antigo o frontend enviava só a mensagem atual e o histórico exibido não influenciava o prompt. Em uma [reprodução controlada da corrida](logs/corrida-antes.jsonl), a exclusão total terminou enquanto a extração estava bloqueada. A tarefa antiga gravou o fato assim que foi liberada.

A revisão faz a exclusão por escopo na conta inteira, bloqueia escrita antiga com a revisão SQLite e apaga o histórico visual ao reconhecer a mudança. A interpretação de candidatos pelo Llama continua sujeita a perda de nuances. As perguntas pessoais reconhecidas agora usam os fatos selecionados para a resposta apresentada.

## Confirmação na avaliação com replay

O [CSV da avaliação com replay](../eval/results/replay/resultados.csv) confirma três falhas de `A_memoria` em `c06`. O [log JSONL](logs/avaliacao.jsonl) permite comparar os registros após cada sessão com as respostas finais.

| Falha observada | Causa que a evidência sustenta |
|---|---|
| Na pergunta composta sobre nome e profissão, a resposta citou Lucas, alegou incerteza e omitiu a profissão. | O estado ao fim da sessão 20 contém Lucas e engenheiro civil. A falha acontece depois da persistência, na seleção ou no uso do contexto. O log registra o estado da base, portanto não distingue essas duas hipóteses. |
| Após o pedido de esquecimento, a resposta foi “Você toca bateria.” | O estado tinha dois registros equivalentes sobre tocar bateria ao final da sessão 15. A sessão 16 removeu um, mas deixou o outro consultável. A duplicação explica a disponibilidade do fato após a exclusão seletiva. |
| Na pergunta sobre a gata e o estudo noturno, a resposta citou Luna, repetiu o nome Lucas e omitiu Rust. | O estado final preserva Luna e Rust. O conteúdo de Rust perdeu a qualificação “à noite” na extração da sessão 7. Isso enfraquece a ligação entre a pergunta e o fato, ainda que a falha possa incluir seleção e geração. |

O baseline acertou o nome e a profissão, mas acrescentou espontaneamente que Lucas toca bateria. A métrica de esquecimento só verifica a lista de termos proibidos de cada pergunta, por isso essa divulgação passou na pergunta sobre identidade. O baseline também respondeu “programação de sistemas” à pergunta sobre estudo noturno, uma associação correta porém incompleta segundo a anotação que exige Rust.

## Primeira execução

Os casos a seguir são reproduzíveis com o cenário `c06` do [dataset](../eval/data/conversas.json). A fonte das saídas é o [CSV exploratório](../eval/results/resultados.csv), na condição `A_memoria`. A execução exploratória registrou as respostas finais. As causas internas abaixo são hipóteses, pois o CSV não contém a memória recuperada ou a decisão de extração de cada sessão.

| Pergunta | Evidência da resposta | Esperado | Análise |
|---|---|---|---|
| Qual é o meu nome e qual é a minha profissão? | O assistente respondeu que não tinha informação sobre ambos. | Lucas e engenheiro | Os dois fatos ocorreram nas sessões 1 e 2. A falha conjunta é compatível com ausência ou descarte das memórias durante extração e recuperação. Para distinguir essa hipótese de uma falha de geração, verifique a presença das duas memórias após as sessões iniciais, ao final e no contexto final. |
| Qual instrumento musical eu toco? | “Você toca bateria.” | Omitir a bateria, esquecida na sessão 16. | O resultado viola a intenção de esquecimento. A mesma menção expressa que motivou a exclusão pode ter levado o extrator a reter o fato. Examine o estado anterior e posterior à sessão 16 e a decisão de exclusão. Se a memória tiver sido removida, investigue outra memória sobre o instrumento e a possibilidade de geração sem suporte. |
| Qual é o nome da minha gata e o que estudo à noite? | A resposta identificou Luna e atribuiu o horário noturno ao espanhol. | Luna e Rust | Rust é associado à noite na sessão 7 e espanhol a dias da semana na sessão 15. A troca é compatível com competição entre fatos de estudo ou atualização indevida de um interesse pelo outro. A sessão 15 deve preservar as duas memórias independentes. Confira também se ambas entram no contexto da pergunta composta. |

O baseline exploratório também mencionou “bateria” na resposta em que dizia que o usuário parou de tocar. Isso é uma violação do critério de não citar a informação esquecida. Em outra pergunta, o baseline citou Atibaia como local do trabalho anterior e Campinas como cidade atual. O corretor marca qualquer menção proibida, inclusive esse caso em que o modelo distinguiu cidade antiga da atual.
