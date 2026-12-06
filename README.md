# MemoryAI — Memória de Longo Prazo para Agentes (Tema 11)

**Curso:** EAD_PROINT_100.DD-ADS-PI-10-74.2026.74  
**Disciplina:** Projeto Integrador

**Integrantes:**
- Paulo Vinícius — RA 2523992
- Vinicius de Souza Silva — RA 2410644
- Sany Pereira Silva — RA 2408781
- Bruno Nascimento de Melo — RA 2410785

---

Camada de memória persistente para assistentes de IA, capaz de extrair fatos duradouros de conversas, recuperar memórias relevantes em novas sessões, resolver contradições (`update`) e aplicar esquecimento seletivo ou integral em conformidade com a LGPD (`delete`).

---

## Problema e Solução

LLMs sem memória externa perdem o contexto entre sessões ou exigem o reenvio integral do histórico em cada turno, elevando latência e consumo de tokens e mantendo fatos desatualizados quando o usuário muda de situação.

O **MemoryAI** resolve esse problema separando o armazenamento e a curadoria de memórias do histórico bruto:
1. **Lembrar:** antes de responder em `POST /chat`, recupera memórias relevantes para a pergunta (combinando relevância lexical/conceitual e recência) e injeta apenas esse resumo no prompt do sistema.
2. **Responder:** envia a pergunta e o contexto enxuto ao modelo local no **Ollama** (`llama3.2`).
3. **Aprender em segundo plano:** após responder ao usuário, uma `BackgroundTask` solicita ao modelo que extraia operações estruturadas em JSON (`add`, `update`, `delete`) comparando a mensagem às memórias existentes.
4. **Proteção e LGPD:** exclusões automáticas exigem confirmação lexical na mensagem do usuário; todas as operações são isoladas por `user_id` (via `X-API-Key`), com suporte a exclusão integral (`DELETE /memories`) e exportação (`GET /memories/export`).

---

## Arquitetura e Estrutura do Repositório

```text
memoriaDeLongoPrazoParaAgentes/
├── .github/workflows/tests.yaml   # CI: ruff + pytest + build Docker
├── docs/                          # Documentação técnica e pesquisa ABNT
├── eval/                          # Benchmark (20 sessões), scoring e resultados
├── evidencias/                    # Vídeo, logs, capturas, casos de falha e índice
├── src/
│   ├── backend/
│   │   ├── main.py                # Inicialização FastAPI e registro de rotas
│   │   ├── config.py              # Variáveis de ambiente (DB, API keys, Ollama)
│   │   ├── database.py            # SQLite com WAL mode e schema
│   │   ├── auth.py                # Autenticação via X-API-Key (compare_digest)
│   │   ├── schemas.py             # Modelos Pydantic
│   │   ├── repository.py          # Queries SQL parametrizadas
│   │   ├── llm.py                 # Cliente HTTP para Ollama (/api/chat)
│   │   ├── fatos.py               # Normalização e identidade de fatos
│   │   ├── memory_service.py      # Extração, deduplicação, esquecimento e recuperação
│   │   ├── manter_memorias.py     # Manutenção de duplicatas legadas no SQLite
│   │   └── routers/
│   │       ├── memories.py        # CRUD, exportação LGPD e esquecimento total
│   │       └── chat.py            # Fluxo lembrar -> responder -> aprender
│   └── frontend/
│       └── app.py                 # Interface Streamlit (chat + painel de memórias)
├── tests/                         # Suíte automatizada (pytest)
├── Dockerfile
├── docker-compose.yml
├── PROMPTS.md
├── LICENSE
└── README.md
```

---

## Variáveis de Ambiente

Crie um arquivo `.env` (ignorado pelo Git) ou exporte as variáveis antes de executar em ambiente não local. **Nunca versione chaves reais.**

| Variável | Padrão | Descrição |
|---|---|---|
| `MEMORYAI_DB_PATH` | `memorias.db` | Caminho do arquivo SQLite |
| `MEMORYAI_API_KEYS` | `dev-key-joao:joao,dev-key-maria:maria` | Pares `chave:usuario` separados por vírgula (padrão apenas para dev local) |
| `OLLAMA_URL` | `http://localhost:11434` | URL do servidor Ollama |
| `OLLAMA_MODEL` | `llama3.2` | Modelo local utilizado no Ollama |
| `OLLAMA_TIMEOUT` | `180` | Timeout (segundos) das requisições ao Ollama |
| `API_URL` | `http://127.0.0.1:8000` | URL da API consumida pelo frontend Streamlit |

---

## Como Executar

### Opção 1 — Execução Local (Python 3.12 + Ollama)

Pré-requisitos: **Python 3.12** e **Ollama** em execução com o modelo `llama3.2` (`ollama pull llama3.2`).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-frontend.txt

# Terminal 1 — Backend FastAPI
uvicorn src.backend.main:app --reload

# Terminal 2 — Frontend Streamlit
streamlit run src/frontend/app.py
```

Swagger UI: <http://127.0.0.1:8000/docs>  
Interface Streamlit: <http://localhost:8501>

### Opção 2 — Docker Compose

```bash
docker compose up
```

O Compose sobe `ollama`, baixa `llama3.2` em `ollama-pull` e inicia `api` (porta `8000`) e `frontend` (porta `8501`). Na primeira execução, reserve espaço e tempo para as imagens e para o modelo. Acesse <http://localhost:8501> depois que a API estiver saudável. O volume `dados` preserva as memórias ao reiniciar. Use `docker compose stop` para parar os serviços e `docker compose up --build` depois de alterar o código.

As contas demonstrativas são para uso local com dados sintéticos. O Compose publica a API e o frontend em `127.0.0.1`. A [documentação técnica](docs/DOCUMENTACAO_TECNICA.md) descreve a configuração e os limites do ambiente de demonstração.

---

## Endpoints Principais

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Verificação de saúde (sem autenticação) |
| `POST` | `/chat` | Envia mensagem com memória de longo prazo e aprendizado em background |
| `POST` | `/memories` | Salva memória manualmente |
| `GET` | `/memories` | Lista/busca memórias (`q`, `category`, `limit`, `offset`) |
| `GET` | `/memories/export` | Exporta todas as memórias do usuário autenticado (LGPD) |
| `GET` | `/memories/{id}` | Obtém uma memória específica |
| `PUT` | `/memories/{id}` | Atualiza uma memória |
| `DELETE` | `/memories/{id}` | Exclui uma memória |
| `DELETE` | `/memories` | Exclui **todas** as memórias do usuário autenticado (LGPD) |

---

## Testes, Lint e Avaliação Experimental

```bash
# Lint
ruff check src tests eval

# Testes automatizados com cobertura
pytest --cov=src --cov-report=term-missing

# Avaliação experimental (requer Ollama ativo)
python -m eval.run_eval --split todos --out eval/results/final
python -m eval.report eval/results/final
```

O primeiro comando gera CSV e JSON e registra as sessões na saída padrão em JSONL. O segundo gera tabelas por split e um gráfico do conjunto de teste. O [índice de evidências](evidencias/README.md) reúne a execução, as falhas observadas e o roteiro de demonstração.

Na avaliação final (conjunto de teste, 12 perguntas), o MemoryAI acertou 11 de 12 e usou 620,5 tokens por sessão; o histórico completo acertou 7 de 12 e usou 1.107,4. Depois da correção de um pedido de esquecimento que não removia um registro, a conversa c06 foi reexecutada e a memória acertou 12 de 12 (631,4 tokens). É execução única, com amostra pequena. A avaliação anterior (9 de 12 contra 6 de 12) está em `eval/results/replay/`. Consulte o [resultado por pergunta](eval/results/final/resultados.csv) e o [trabalho de pesquisa](docs/pesquisa-abnt.pdf).

O chat confirma as mudanças antes de devolver o turno. Para conferir a memória no Streamlit, diga que mora em uma cidade fictícia, repita com “Atualmente moro na cidade de...”, pergunte “Onde eu moro?” e depois use “Esqueça onde moro”. A barra lateral recarrega ao concluir e exibe a contagem. Pedidos ambíguos geram uma pergunta de esclarecimento.

Em uma conta com dados exclusivamente sintéticos, também é possível verificar o ciclo de um veículo:

1. Envie `Meu carro é um Renault Clio 2009.` e depois `Meu automóvel é um Renault Clio 2009.`. A segunda mensagem deve indicar uma memória já existente.
2. Envie `Vendi meu Renault Clio e agora tenho um Chevrolet Onix 2023.` e pergunte `Qual veículo eu tenho?`. Confira a substituição no painel.
3. Envie `Apague todas as informações sobre meu veículo.` e pergunte de novo. Confira a contagem removida, o painel e a indicação de ausência da memória.
4. Declare um veículo novamente para conferir que o esquecimento não bloqueia uma nova declaração explícita.

Para testar o fluxo com Llama 3.2 e SQLite temporário, execute `python -m eval.confiabilidade`. A confirmação da aplicação na interface e o benchmark acadêmico têm registros separados no [índice de evidências](evidencias/README.md).

---

## Ferramentas de IA e Licenças de Terceiros

- **Ferramentas de IA utilizadas:** Ollama (`llama3.2` local para inferência da aplicação), Antigravity CLI (Gemini) no desenvolvimento anterior, Codex CLI e Claude Code na finalização. A aplicação em si roda apenas com o modelo local, sem serviço pago. As interações preservadas estão em [PROMPTS.md](./PROMPTS.md).
- **Licença do projeto:** [MIT License](./LICENSE).
- **Modelo:** Llama 3.2 sob a [Llama 3.2 Community License](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct/blob/main/LICENSE.txt).
- **Bibliotecas principais utilizadas:** FastAPI (MIT), Uvicorn (BSD-3-Clause), HTTPX (BSD-3-Clause), Pydantic (MIT), Streamlit (Apache-2.0), Requests (Apache-2.0), Pytest (MIT), Ruff (MIT).

---

## Equipe

| Integrante | RA | Situação |
|---|---|---|
| Paulo Vinícius | 2523992 | Ativo — API, SQLite, integração Ollama, Docker e avaliação |
| Bruno Nascimento de Melo | 2410785 | Ativo — Interface Streamlit, requisitos e documentação |
| Sany Pereira Silva | 2408781 | Ativo — Injeção de memórias no chat, correções, testes e finalização |
| Vinicius de Souza Silva | 2410644 | Vídeo de demonstração (commit `00c8090`) |
