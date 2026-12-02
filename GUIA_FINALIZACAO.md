# Guia de finalização — o que falta fazer (passo a passo)

Escrito para quem não é da área técnica. Siga na ordem. Tudo que está marcado com 👤 só uma pessoa do grupo pode fazer (não dá para o assistente fazer por você).

Prazo final: **02/12/2026**. O que for enviado depois da tag `v1.0` **não conta**, então a tag é o último passo.

---

## Visão geral: em que pé estamos

| Já está pronto | Falta |
|---|---|
| Avaliação final rodada, PROMPTS com 14 interações, PDF regenerado (22 páginas, 15 textuais) | Falta só o que está nos passos 1, 4 (capa), 5, 6, 7, 8, 9 e 10 |
| Sistema funcionando (chat, memória, esquecer, atualizar, separar usuários) | Vídeo de 3 a 5 minutos |
| 88 testes passando, código limpo | `PROMPTS.md` com 10 interações (tem 5) |
| Docker funcionando | Resolver o 4º integrante |
| Documentação técnica completa | Rodar a avaliação de novo com o código final |
| PDF da pesquisa (ajustes feitos no texto, falta gerar o PDF de novo) | Gerar o PDF novamente e corrigir capa |
| | Enviar o código ao GitHub, abrir PR, CI verde, criar tag `v1.0` |

---

## PASSO 1 — Decidir sobre o 4º integrante 👤 (grupo todo)

O professor pede grupos de 4 e "commits de todos os integrantes". Hoje só aparecem 3 pessoas no histórico (Paulo, Bruno, Sany).

1. Converse com o quarto integrante. Ele participou de algo? Se sim, peça para ele fazer pelo menos um commit/PR real (por exemplo, melhorar um trecho do README ou adicionar um teste).
2. Se ele não vai participar, **avise o professor por escrito** (e-mail ou AVA) hoje. Não invente participação.
3. Atualize a tabela "Equipe" no `README.md` com a situação real.

## PASSO 2 — `PROMPTS.md` (FEITO: 14 interações; só confirmar os itens [CONFIRMAR] 👤)

O professor exige **no mínimo 10 interações** com: o prompt, um resumo da resposta e **o que foi aceito, corrigido ou descartado e por quê**. Hoje há 5, e 3 delas não têm data nem ferramenta.

1. Abra o histórico das conversas que vocês tiveram com Antigravity/Gemini, Codex, Copilot, ChatGPT etc.
2. Escolha interações em que a IA **errou ou vocês discordaram** — essas valem mais nota ("uso crítico da IA").
3. Para cada uma, escreva neste modelo:

```
### Interação N — título curto (data, ferramenta)
- Prompt: o que você pediu
- Resposta (resumo): o que a IA devolveu
- Aceito / corrigido / descartado: o que vocês fizeram e POR QUÊ
```

4. Só registre o que realmente aconteceu. Inventar é falta grave.
5. Preencha a data e a ferramenta das 3 primeiras interações (as que estão sem isso).

## PASSO 3 — Avaliação (FEITO: ver `eval/results/final/` e `final-reteste/`)

Os resultados atuais foram gerados **antes** das últimas correções do código. O ideal é rodar de novo para os números do PDF baterem com o código final.

1. Abra o Ollama (ele precisa estar ligado, com o modelo `llama3.2`).
2. No terminal, dentro da pasta do projeto:
   ```
   .venv\Scripts\python.exe -m eval.run_eval --split todos --out eval/results/replay
   .venv\Scripts\python.exe -m eval.report eval/results/replay
   ```
3. Demora (tem 58 sessões). Deixe o computador ligado.
4. Se os números mudarem, o texto do PDF (seção 4) e o `evidencias/README.md` precisam ser atualizados. **Peça ao assistente para fazer isso depois.**
5. Se não der tempo: tudo bem, mas diga no texto que os resultados são da versão anterior à correção final (honestidade vale mais que número bonito).

## PASSO 4 — Corrigir a capa e gerar o PDF de novo 👤 (o PDF já foi gerado; falta só a capa)

O texto já foi ajustado (agora tem a seção 2.3 com MemoryBank, Mem0 e A-MEM, vindos da pesquisa do seu colega, e 14 referências).

1. Abra `docs/pesquisa/manuscrito.html` num editor de texto e procure a capa (começo do arquivo). Preencha com os dados **reais**:
   - Nome da instituição e curso (o PDF do colega diz "Centro Universitário UniAnchieta — Tecnólogo em Análise e Desenvolvimento de Sistemas, São Paulo". **Confirme** se é isso mesmo.)
   - Nome do professor orientador.
   - Nomes corretos dos autores (o PDF do colega tinha "Paulo Ferreira Vinicius" e uma linha só com "VINICIUS": confira o nome certo).
2. **Atenção:** o PDF do colega diz "Programa de Pós-Graduação" e "Universidade Federal de Tecnologia e Ciência". Isso parece errado para um curso tecnólogo. Não copie sem conferir.
3. Abra o `manuscrito.html` no **Microsoft Edge** → `Ctrl+P` → destino "Salvar como PDF" → papel **A4**, escala **100%**, margens "Nenhuma/padrão do documento" e **desligue "Cabeçalhos e rodapés"**.
4. Salve como `docs/pesquisa-abnt.pdf` (substitui o antigo).
5. Confira no PDF: 
   - tem de **12 a 20 páginas de texto** (da Introdução até as Considerações Finais);
   - o sumário bate com as páginas reais (a seção 2.3 é nova, então os números de página do sumário podem estar errados: corrija no HTML e gere de novo);
   - capa e folha de rosto completas, sem `[Nome do orientador]`.
6. **Confira as referências de verdade.** Para cada link da lista de referências, abra no navegador e veja se o artigo existe e se o título/autor/ano batem. O professor trata referência inventada como falta grave. As 4 novas (Chhikara, Jiang, Xu, Zhong) vieram da pesquisa do colega: conferir é obrigatório. Confira também se os números citados do Mem0 ("mais de 90% de economia de tokens") estão realmente no artigo.

## PASSO 5 — Gravar o vídeo 👤

Roteiro pronto em `evidencias/ROTEIRO_VIDEO.md`. Resumo:

1. Antes: feche abas e programas com dados pessoais. Use só as contas de demonstração (`dev-key-joao`, `dev-key-maria`). **Não mostre senhas, chaves reais nem dados pessoais.**
2. Use o gravador do Windows (`Win + Alt + R`) ou OBS (grátis). Grave a **tela inteira**.
3. Pare os containers antigos: `docker compose down`. Depois, na gravação, rode `docker compose up --build` mostrando a subida do zero (pode cortar a espera do download, mas avise no vídeo que cortou).
4. Mostre: salvar um fato, perguntar sobre ele, mudar de cidade, trocar de usuário (isolamento), exportar e apagar memória, e os resultados da avaliação + uma falha real.
5. Duração: **entre 3 e 5 minutos**.
6. Salve em `evidencias/videos/` (se o arquivo for grande demais para o GitHub, suba no YouTube como "não listado" e coloque o link em `evidencias/README.md`).

## PASSO 6 — Enviar o código ao GitHub e abrir PR 👤

Hoje existem 5 commits só no seu computador (branch `finalizacao-memoryai`) e várias mudanças ainda sem commit.

1. Peça ao assistente para **revisar o que será commitado** e fazer o commit (ele só faz com sua autorização).
2. Envie para o GitHub: `git push -u origin finalizacao-memoryai`.
3. No GitHub, abra um **Pull Request** dessa branch para `main`.
4. **Outro integrante** (não quem escreveu o PR) precisa revisar e aprovar. O professor confere isso ("nenhum integrante aprova o próprio PR").
5. Aguarde o **CI ficar verde** (a aba "Actions" do GitHub mostra um ✔). Se ficar vermelho, mande o erro para o assistente corrigir.
6. Faça o merge para `main`.

## PASSO 7 — Preparar a evidência do CI 👤

1. Na aba Actions, abra a execução verde e **copie o link**.
2. Tire um print da tela dela e salve em `evidencias/capturas/`.
3. Cole o link e o print no `evidencias/README.md`.

## PASSO 8 — Criar a tag `v1.0` 👤 (por último!)

Só depois de tudo acima estar no `main` e o CI verde:

```
git checkout main
git pull
git tag v1.0
git push origin v1.0
```

Depois da tag, **não faça mais commits** (não contam).

## PASSO 9 — Enviar ao professor 👤

Mande o link do repositório pelo canal que o professor indicar (AVA). Se o repositório for privado, adicione o professor como colaborador no GitHub (Settings → Collaborators).

## PASSO 10 — Preparar a defesa oral 👤 (todos)

Cada integrante vai explicar um trecho do código **sem consultar IA**. Leia com calma:
- `src/backend/routers/chat.py` (como o chat funciona),
- `src/backend/repository.py` (como a memória é guardada/apagada),
- `src/backend/memory_service.py` (como decide o que lembrar).
Pergunte ao assistente "explique este arquivo como se eu fosse iniciante" — antes da defesa, nunca durante.

---

## O que aproveitei da pesquisa do seu colega (e o que não)

**Aproveitado (já está no manuscrito):**
- Descrição do **MemoryBank** (esquecimento inspirado em Ebbinghaus) — e a diferença para o nosso esquecimento por pedido do usuário (LGPD).
- **Mem0** (o mais parecido com o nosso projeto) e **A-MEM**, e **LLMLingua** (compressão de prompt).
- Uma comparação honesta: o Mem0 reporta mais de 90% de economia de tokens; o nosso ficou em cerca de 18%, e no conjunto de ajuste a memória gastou **mais**. Isso está explicado no texto (seção 4.2).
- 4 referências novas (agora são 14).

**Não aproveitado, e por quê:**
- O PDF dele é uma **revisão de literatura** dos 9 sistemas. Não fala do **nosso** projeto, não tem nossos testes nem números. A rubrica do professor exige **avaliação experimental própria** (20 pontos), então não pode substituir o nosso PDF.
- Só tem **8 páginas de texto** (o mínimo é 12).
- A capa tem dados que parecem errados (pós-graduação, universidade federal, nome do autor duplicado, orientador em branco).
- Falta o Reflexion/ExpeL/RAPTOR no nosso texto: não incluí porque não têm relação direta com memória de fatos do usuário. Se quiser, o assistente pode acrescentar um parágrafo (mas cuidado para não passar de 20 páginas).

---

## Isso afeta a nota? Sobre os "26 de 30"

Os números que passei (≈ 21,5 de 31 itens, 69%) são uma **contagem minha** dos itens obrigatórios do enunciado, **não é nota**. A nota real vem da rubrica de 100 pontos. Veja o que cada pendência pode custar:

| Pendência | Critério da rubrica | Risco |
|---|---|---|
| Sem vídeo | Documentação e demonstração (15 pts) e evidência obrigatória | **Alto**: item obrigatório |
| Sem tag `v1.0` | Envio (a versão avaliada é a tag) | **Alto**: sem tag, pode nem ser avaliado |
| `PROMPTS.md` com 5 em vez de 10 | Uso crítico da IA (10 pts) | **Alto**: mínimo exigido |
| 4º integrante / commits de todos | Contribuição individual (10 pts) | **Médio/Alto** |
| Sem PR revisado e CI verde | Qualidade de engenharia (15 pts) | **Médio/Alto** |
| PDF desatualizado ou capa incompleta | Documentação (15 pts) | **Médio** |
| Resultados antes das últimas correções | Avaliação experimental (20 pts) | **Médio**: mitigável explicando no texto |
| Amostra pequena (12 perguntas) | Avaliação experimental | **Baixo/Médio**: o enunciado diz "resultado ruim não reprova se bem analisado" |

Resumo: o que está pronto (sistema, testes, Docker, documentação técnica) é a parte mais pesada da nota. O que falta é principalmente **entrega e comprovação**, e é rápido de resolver se vocês começarem hoje: PROMPTS (1 h), PDF (1 h), vídeo (1 h), push/PR/CI/tag (1 h).

---

## Checklist final

- [ ] 4º integrante resolvido (ou professor avisado)
- [ ] `PROMPTS.md` com 10+ interações reais
- [ ] Avaliação rodada de novo (ou limitação escrita no texto)
- [ ] Capa e folha de rosto com dados reais
- [ ] PDF novo gerado (12 a 20 páginas de texto, sumário certo)
- [ ] Referências conferidas uma a uma nos links
- [ ] Vídeo de 3 a 5 minutos em `evidencias/videos/` (ou link)
- [ ] Push, PR revisado por outra pessoa, CI verde, merge
- [ ] Link e print do CI em `evidencias/`
- [ ] Tag `v1.0` criada e enviada
- [ ] Link enviado ao professor
- [ ] Todos prepararam a defesa oral
