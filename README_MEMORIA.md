# MemoryAI (módulo de memória de longo prazo)

API de memórias para assistentes de IA, feita com **FastAPI + SQLite**. Cada usuário
salva, busca, atualiza e exclui as próprias memórias. Este é um protótipo: o SQLite
será trocado por PostgreSQL + pgvector nas próximas etapas.

## Estrutura

```
memoriaDeLongoPrazoParaAgentes/
├── src/
│   └── backend/
│       ├── main.py          # cria o FastAPI, registra rotas e inicializa o banco
│       ├── config.py        # variáveis de ambiente (caminho do banco, chaves de API)
│       ├── database.py      # conexão SQLite, schema e índices
│       ├── auth.py          # autenticação por chave de API (header X-API-Key)
│       ├── schemas.py       # modelos Pydantic (validação de entrada/saída)
│       ├── repository.py    # todas as queries SQL
│       └── routers/
│           └── memories.py  # rotas HTTP de /memories
├── tests/                   # testes automatizados (pytest)
├── requirements.txt
├── requirements-dev.txt
└── pytest.ini
```

Separação de responsabilidades: **rotas** só tratam HTTP, **repository** só fala com o
banco, **schemas** só validam dados. Para migrar para PostgreSQL, basta mexer em
`database.py` e `repository.py`.

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

uvicorn src.backend.main:app --reload
```

Abra a documentação automática (Swagger): <http://127.0.0.1:8000/docs>

> O comando é `src.backend.main:app` (e não `main:app`), porque o `main.py` fica dentro do
> pacote `src/backend/`. Rode sempre da **pasta raiz** do projeto, onde está a pasta `src`.

O arquivo `memorias.db` é criado automaticamente na primeira execução.

## Autenticação

Todas as rotas de `/memories` exigem o header `X-API-Key`. O usuário é descoberto pela
chave, então ninguém consegue acessar memórias de outro usuário.

Chaves de desenvolvimento (já configuradas por padrão):

| Chave           | Usuário |
|-----------------|---------|
| `dev-key-joao`  | joao    |
| `dev-key-maria` | maria   |

No Swagger, clique em **Try it out** e preencha o campo `x-api-key` em cada requisição.

Para definir suas próprias chaves (obrigatório fora do ambiente local):

```bash
export MEMORYAI_API_KEYS="chave-forte-1:joao,chave-forte-2:maria"
```

## Endpoints

| Método | Rota                | Descrição                                              |
|--------|---------------------|--------------------------------------------------------|
| POST   | `/memories`         | Salva uma memória                                      |
| GET    | `/memories`         | Busca (`q`, `category`, `limit`, `offset`)             |
| GET    | `/memories/{id}`    | Obtém uma memória                                      |
| PUT    | `/memories/{id}`    | Atualiza uma memória                                   |
| DELETE | `/memories/{id}`    | Exclui uma memória                                     |
| DELETE | `/memories`         | Exclui **todas** as memórias do usuário autenticado    |
| GET    | `/health`           | Verificação de saúde (sem autenticação)                |

Exemplo:

```bash
curl -X POST http://127.0.0.1:8000/memories \
  -H "X-API-Key: dev-key-joao" -H "Content-Type: application/json" \
  -d '{"content": "Gosto de café sem açúcar", "category": "preferencias"}'

curl "http://127.0.0.1:8000/memories?q=café" -H "X-API-Key: dev-key-joao"
```

## Testes

```bash
pytest
```

Os testes usam um banco temporário (nunca tocam o `memorias.db`) e cobrem CRUD,
paginação, isolamento entre usuários, autenticação, validação e persistência.

### Roteiro de teste manual no Swagger (etapa 5)

1. `POST /memories` com a chave do João e salve 2 ou 3 memórias.
2. `GET /memories?q=...` e confira o filtro e a ordenação (mais recentes primeiro).
3. `PUT /memories/{id}` e confirme que `updated_at` mudou.
4. **Pare o servidor (Ctrl+C), suba de novo** e faça o `GET`: os dados devem continuar lá.
5. Repita o `GET` com a chave da Maria: a lista deve vir vazia.
6. `DELETE /memories/{id}` e depois `DELETE /memories` (esquecer tudo).

## Salvar no GitHub

```bash
git add .
git commit -m "MemoryAI: API de memórias com FastAPI e SQLite"
git push
```


## O que ainda falta desenvolver

- [ ] **Busca semântica:** gerar embeddings do `content` e buscar por similaridade (pgvector).
- [ ] **Migrar para PostgreSQL** (SQLAlchemy + Alembic para migrations).
- [ ] **Autenticação real:** JWT/OAuth no lugar das chaves estáticas; chaves guardadas com hash.
- [ ] **Busca full-text** (FTS5 no SQLite ou `tsvector` no PostgreSQL) enquanto não há embeddings.
- [ ] **Rate limiting** e logs estruturados.
- [ ] **Expiração/importância** de memórias (ex.: campo `expires_at`, `importance`).
- [ ] **Dockerfile** e CI (GitHub Actions rodando `pytest`).
- [ ] **Integração com o assistente de IA:** injetar memórias relevantes no prompt.
- [ ] **Exportar dados do usuário** (LGPD) além do "esquecer tudo".

## Equipe
- Integrante 1: Paulo Vinicius RA: 2523992
- Integrante 2: Bruno Nascimento de Melo RA: 2410785
- Integrante 3: Sany Silva - 2408781
- Integrante 4: Vinicius - 2410644