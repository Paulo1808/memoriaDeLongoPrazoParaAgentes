import os

import requests
import streamlit as st  # type: ignore[import-not-found]

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="MemoryAI - Assistente", page_icon="🧠", layout="wide")

st.title("🧠 MemoryAI - Assistente com Memória de Longo Prazo")

# Barra lateral para autenticação e visualização das memórias em tempo real
with st.sidebar:
    st.header("Configurações")
    api_key = st.selectbox("Selecione o Usuário (API Key):", ["dev-key-joao", "dev-key-maria"])
    headers = {"X-API-Key": api_key}
    
    st.divider()
    st.subheader("📌 Memórias Salvas no Banco")
    
    if st.button("🔄 Atualizar Memórias"):
        st.rerun()
        
    # Busca as memórias atuais da API
    try:
        res = requests.get(f"{API_URL}/memories", headers=headers)
        if res.status_code == 200:
            memorias = res.json()
            if not memorias:
                st.info("Nenhuma memória salva ainda.")
            for m in memorias:
                with st.expander(f"[{m['category'].upper()}] {m['content']}"):
                    st.caption(f"ID: {m['id']} | Atualizado em: {m['updated_at']}")
                    if st.button("🗑️ Esquecer", key=f"del_{m['id']}"):
                        requests.delete(f"{API_URL}/memories/{m['id']}", headers=headers)
                        st.rerun()
        else:
            st.error("Erro ao conectar com a API.")
    except Exception:
        st.warning("⚠️ O servidor FastAPI (uvicorn) parece estar desligado.")

# Inicializa o histórico visual da conversa na tela
if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostra as mensagens anteriores na tela
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Caixa de texto para o usuário digitar
if prompt := st.chat_input("Digite sua mensagem aqui (ex: Me mudei para São Paulo)..."):
    # Mostra a mensagem do usuário na tela
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Envia para o backend FastAPI + Ollama
    with st.chat_message("assistant"):
        with st.spinner("Pensando e atualizando memórias..."):
            try:
                response = requests.post(
                    f"{API_URL}/chat",
                    headers=headers,
                    json={"message": prompt}
                )
                if response.status_code == 200:
                    reply = response.json()["reply"]
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    st.rerun() # Atualiza a barra lateral para mostrar a nova memória na hora!
                else:
                    st.error(f"Erro na API: {response.status_code}")
            except Exception as e:
                st.error(f"Falha de conexão: {e}")
