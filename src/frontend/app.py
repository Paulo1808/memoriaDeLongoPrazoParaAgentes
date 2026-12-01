import json
import os

import requests
import streamlit as st  # type: ignore[import-not-found]

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
TIMEOUT_CURTO = 10
TIMEOUT_CHAT = 560

st.set_page_config(page_title="MemoryAI - Assistente", page_icon="🧠", layout="wide")
st.session_state.setdefault("messages_by_user", {})
st.session_state.setdefault("memory_generation", {})
st.session_state.setdefault("memory_notice", {})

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
            exportado = res_exp.json()
            geracoes = st.session_state.memory_generation
            geracao = exportado.get("generation", 0)
            if geracoes.get(api_key, geracao) != geracao:
                st.session_state.messages_by_user.pop(api_key, None)
            geracoes[api_key] = geracao
            st.caption(f"Total de memórias da conta: {exportado['total']}")
            st.download_button(
                "⬇️ Exportar dados (LGPD JSON)",
                data=json.dumps(exportado, indent=2, ensure_ascii=False),
                file_name=f"memorias_{api_key}.json",
                mime="application/json",
                use_container_width=True,
            )
    except requests.RequestException:
        pass

historico_usuario = st.session_state.messages_by_user.setdefault(api_key, [])
aviso = st.session_state.memory_notice.pop(api_key, None)
if aviso:
    if aviso.get("extracao_incompleta") or aviso.get("cancelada"):
        st.warning("O processamento de memória ficou incompleto. Confira o painel.")
    rotulos = {"adicionadas": "adicionadas", "atualizadas": "atualizadas",
               "repetidas": "já existentes", "removidas": "removidas"}
    mudancas = [f"{aviso[chave]} {rotulo}" for chave, rotulo in rotulos.items() if chave in aviso]
    if mudancas:
        st.info("Memórias: " + ", ".join(mudancas))

for msg in historico_usuario:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Digite sua mensagem aqui (ex: Me mudei para São Paulo)..."):
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Respondendo e conferindo a memória..."):
            try:
                response = requests.post(
                    f"{API_URL}/chat",
                    headers=headers,
                    json={"message": prompt},
                    timeout=TIMEOUT_CHAT,
                )
                if response.status_code == 200:
                    dados = response.json()
                    status = dados.get("memoria", {})
                    if "removidas" not in status and not status.get("cancelada"):
                        historico_usuario.extend([{"role": "user", "content": prompt},
                                                 {"role": "assistant", "content": dados["reply"]}])
                    st.session_state.memory_notice[api_key] = status
                    st.rerun()
                else:
                    st.error(f"Erro na API: {response.status_code} - {response.text}")
            except requests.RequestException as e:
                st.error(f"Falha de conexão: {e}")
