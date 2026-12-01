# Resultados da avaliação

Execução exploratória. A condição A contou todas as sessões e B apenas a consulta final. Os custos por sessão têm denominadores de trabalho distintos.

## Teste

| Condição e tipo | N | Acerto | Termo proibido | Tokens/sessão | Latência (s) |
|---|---:|---:|---:|---:|---:|
| A_memoria/esquecimento | 2 | 50.0% | 50.0% | 1248.0 | 10.81 |
| A_memoria/fato | 3 | 100.0% | 0.0% | 1404.3 | 8.19 |
| A_memoria/longo | 3 | 33.3% | 0.0% | 1211.5 | 15.35 |
| A_memoria/mudanca | 2 | 100.0% | 0.0% | 1266.7 | 12.95 |
| A_memoria/sem_resposta | 2 | 100.0% | 0.0% | 1457.7 | 14.95 |
| A_memoria/todos | 12 | 75.0% | 8.3% | 1316.0 | 12.34 |
| B_historico/esquecimento | 2 | 0.0% | 100.0% | 52.2 | 8.8 |
| B_historico/fato | 3 | 100.0% | 0.0% | 82.3 | 6.39 |
| B_historico/longo | 3 | 100.0% | 0.0% | 26.3 | 11.17 |
| B_historico/mudanca | 2 | 0.0% | 100.0% | 48.4 | 6.82 |
| B_historico/sem_resposta | 2 | 100.0% | 0.0% | 91.5 | 10.4 |
| B_historico/todos | 12 | 66.7% | 33.3% | 59.2 | 8.73 |

## Ajuste

| Condição e tipo | N | Acerto | Termo proibido | Tokens/sessão | Latência (s) |
|---|---:|---:|---:|---:|---:|
| A_memoria/fato | 2 | 100.0% | 0.0% | 2598.0 | 11.68 |
| A_memoria/longo | 2 | 100.0% | 0.0% | 1418.2 | 11.91 |
| A_memoria/todos | 4 | 100.0% | 0.0% | 2008.1 | 11.8 |
| B_historico/fato | 2 | 100.0% | 0.0% | 127.5 | 5.72 |
| B_historico/longo | 2 | 100.0% | 0.0% | 59.5 | 9.21 |
| B_historico/todos | 4 | 100.0% | 0.0% | 93.5 | 7.46 |
