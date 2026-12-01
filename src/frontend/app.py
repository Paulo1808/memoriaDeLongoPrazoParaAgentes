import json
import os

import requests
import streamlit as st  # type: ignore[import-not-found]

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
TIMEOUT_CURTO = 10
TIMEOUT_CHAT = 180

st.set_page_config(page_title="MemoryAI - Assistente", page_icon="🧠", layout="wide")
st.title("🧠 MemoryAI - Assistente com Memória de Longo Prazo")

with st.sidebar:
    st.header("Configurações")
    api_key = st.selectbox("Selecione o Usuário (API Key):", ["dev-key-joao", "dev-key-maria"])
    headers = {"X-API-Key": api_key}

    st.divider()
    st.subheader("📌 Memórias Salvas no Banco")

    filtro_q = st.text_input("Buscar por texto", placeholder="ex: Campinas, café...")
    filtro_cat = st.selectbox(
        "Filtrar por categoria",
        ["(todas)", "pessoal", "trabalho", "estudos", "preferencias", "geral"],
    )

    col_upd, col_del_all = st.columns(2)
    with col_upd:
        if st.button("🔄 Atualizar", use_container_width=True):
            st.rerun()
    with col_del_all:
        if st.button("🧹 Esquecer tudo", use_container_width=True):
            try:
                res_del = requests.delete(
                    f"{API_URL}/memories", headers=headers, timeout=TIMEOUT_CURTO
                )
                if res_del.status_code == 200:
                    st.success("Memórias removidas.")
                    st.rerun()
                else:
                    st.error(f"Erro ao apagar memórias: {res_del.status_code}")
            except requests.RequestException:
                st.warning("⚠️ Não foi possível conectar à API.")

    with st.expander("➕ Adicionar memória manualmente"):
        nova_mem = st.text_input("Conteúdo", key="nova_mem_input")
        nova_cat = st.selectbox(
            "Categoria",
            ["geral", "pessoal", "trabalho", "estudos", "preferencias"],
            key="nova_cat_input",
        )
        if st.button("Salvar memória"):
            if nova_mem.strip():
                try:
                    res_add = requests.post(
                        f"{API_URL}/memories",
                        headers=headers,
                        json={"content": nova_mem.strip(), "category": nova_cat},
                        timeout=TIMEOUT_CURTO,
                    )
                    if res_add.status_code == 201:
                        st.success("Memória salva.")
                        st.rerun()
                    else:
                        st.error(f"Erro ao salvar: {res_add.status_code}")
                except requests.RequestException:
                    st.warning("⚠️ API indisponível.")
            else:
                st.warning("Digite um conteúdo válido.")

    params: dict[str, str | int] = {"limit": 50}
    if filtro_q.strip():
        params["q"] = filtro_q.strip()
    if filtro_cat != "(todas)":
        params["category"] = filtro_cat

    try:
        res = requests.get(
            f"{API_URL}/memories", headers=headers, params=params, timeout=TIMEOUT_CURTO
        )
        if res.status_code == 200:
            memorias = res.json()
            if not memorias:
                st.info("Nenhuma memória encontrada.")
            for m in memorias:
                with st.expander(f"[{m['category'].upper()}] {m['content']}"):
                    st.caption(f"ID: {m['id']} | Atualizado em: {m['updated_at']}")
                    if st.button("🗑️ Esquecer", key=f"del_{api_key}_{m['id']}"):
                        res_one = requests.delete(
                            f"{API_URL}/memories/{m['id']}",
                            headers=headers,
                            timeout=TIMEOUT_CURTO,
                        )
                        if res_one.status_code == 204:
                            st.rerun()
                        else:
                            st.error(f"Erro ao excluir: {res_one.status_code}")
        else:
            st.error(f"Erro ao conectar com a API ({res.status_code}).")
    except requests.RequestException:
        st.warning("⚠️ O servidor FastAPI (uvicorn) parece estar desligado.")

    try:
        res_exp = requests.get(
            f"{API_URL}/memories/export", headers=headers, timeout=TIMEOUT_CURTO
        )
        if res_exp.status_code == 200:
            st.download_button(
                "⬇️ Exportar dados (LGPD JSON)",
                data=json.dumps(res_exp.json(), indent=2, ensure_ascii=False),
                file_name=f"memorias_{api_key}.json",
                mime="application/json",
                use_container_width=True,
            )
    except requests.RequestException:
        pass

if "messages_by_user" not in st.session_state:
    st.session_state.messages_by_user = {}

historico_usuario = st.session_state.messages_by_user.setdefault(api_key, [])

for msg in historico_usuario:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Digite sua mensagem aqui (ex: Me mudei para São Paulo)..."):
    historico_usuario.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Pensando e respondendo..."):
            try:
                response = requests.post(
                    f"{API_URL}/chat",
                    headers=headers,
                    json={"message": prompt},
                    timeout=TIMEOUT_CHAT,
                )
                if response.status_code == 200:
                    reply = response.json()["reply"]
                    st.markdown(reply)
                    historico_usuario.append({"role": "assistant", "content": reply})
                    st.caption(
                        "💡 A extração de novas memórias roda em segundo plano; "
                        "clique em '🔄 Atualizar' na barra lateral se ainda não aparecer."
                    )
                else:
                    st.error(f"Erro na API: {response.status_code} - {response.text}")
            except requests.RequestException as e:
                st.error(f"Falha de conexão: {e}")
