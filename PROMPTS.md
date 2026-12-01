### Registro - Criação da Interface Visual (Frontend) e Integração Local
- **Objetivo:** Desenvolver uma interface web interativa em Python para testar o chatbot com memória de longo prazo e visualizar as memórias salvas no banco em tempo real.
- **Prompt utilizado:** "Crie uma interface visual em Python usando Streamlit que se conecte à API local FastAPI (/chat e /memories) usando o header X-API-Key, permitindo conversar com o assistente Ollama e visualizar ou apagar memórias salvas na barra lateral."
- **Resultado aplicado:** Criação do arquivo `src/frontend/app.py` com gerenciamento de estado (`st.session_state`), seletor de usuários e painel lateral dinâmico conectado ao SQLite.

- **Objetivo:** Desenvolver o dockerfile que roda o requiriments.txt e o requirements-frontend.txt.
- **Prompt utilizado:** "Crie um dockerfile para fazer as instalaçoes necessarias dos requirements, backend e frontend" 
- **Resultado aplicado:** gerou os codigos dos arquivos, Dockerfile e docker-compose.yml, deixando automatico a instalaçao dos requirements

- **Objetivo:** Desenvolver o protocolo escrito para manter dados salvos de 5 conversas e  a LGPD.
- **Prompt utilizado:** "Crie uma pasta eval para registrar os protocolos escritos e LICENSE da LGPD" 
- **Resultado aplicado:** gerou os arquivos da pasta eval, ruff.toml e LICENSE

## Retomada com Codex em 01/12/2026

**Prompt da equipe, trecho:** “Revalide-os, mas não refaça toda a implementação sem necessidade.” A mesma mensagem pediu verificar uma avaliação em andamento, revisar a comparação com o baseline, validar a execução Compose e organizar a documentação e as evidências.

**Resumo da resposta:** o Codex confirmou a raiz e a branch de trabalho, executou Ruff e Pytest, identificou a avaliação anterior já em andamento e revisou o protocolo para reproduzir as sessões nas duas condições. As atividades e os resultados observados estão em [STATUS.md](STATUS.md).

**Aplicação no projeto:** a implementação do MVP foi aproveitada. O protocolo exploratório foi preservado como evidência histórica e o cálculo de custo foi corrigido para a comparação revisada, porque as duas condições contavam percursos diferentes. A revisão humana da entrega permanece pendente.

Há quatro interações registradas neste arquivo. A data e a ferramenta das três primeiras constam como não especificadas nos registros originais. A completude depende do histórico real, solicitado à equipe.
