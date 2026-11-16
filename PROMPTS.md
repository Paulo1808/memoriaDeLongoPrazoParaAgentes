### Registro - Criação da Interface Visual (Frontend) e Integração Local
- **Objetivo:** Desenvolver uma interface web interativa em Python para testar o chatbot com memória de longo prazo e visualizar as memórias salvas no banco em tempo real.
- **Prompt utilizado:** "Crie uma interface visual em Python usando Streamlit que se conecte à API local FastAPI (/chat e /memories) usando o header X-API-Key, permitindo conversar com o assistente Ollama e visualizar ou apagar memórias salvas na barra lateral."
- **Resultado aplicado:** Criação do arquivo `src/frontend/app.py` com gerenciamento de estado (`st.session_state`), seletor de usuários e painel lateral dinâmico conectado ao SQLite.

- **Objetivo:** Desenvolver o dockerfile que roda o requiriments.txt e o requirements-frontend.txt.
- **Prompt utilizado:** "Crie um dockerfile para fazer as instalaçoes necessarias dos requirements, backend e frontend" 
- **Resultado aplicado:** gerou os codigos dos arquivos, Dockerfile e docker-compose.yml, deixando automatico a instalaçao dos requirements