import csv
import json
from pathlib import Path

from eval.scoring import corrigir, resumir


def test_acerto_ignora_acento_e_caixa():
    assert corrigir("Você mora em CAMPINAS", ["campinas"], [])["acerto"]
    assert corrigir("Estuda violao", ["violão"], [])["acerto"]


def test_termo_proibido_reprova_e_marca_desatualizado():
    r = corrigir("Você mora em Atibaia, não, em Campinas", ["Campinas"], ["Atibaia"])
    assert r == {"acerto": False, "desatualizado": True}


def test_termo_esperado_ausente_reprova_sem_desatualizar():
    assert corrigir("Não sei", ["Campinas"], []) == {"acerto": False, "desatualizado": False}


def test_resumo_agrupa_por_condicao_e_tipo():
    linhas = [
        {"condicao": "A", "tipo": "fato", "acerto": True, "desatualizado": False,
         "tokens_prompt": 100, "tokens_sessao_total": 300, "num_sessoes": 2, "latencia_s": 1.0},
        {"condicao": "A", "tipo": "fato", "acerto": False, "desatualizado": True,
         "tokens_prompt": 200, "tokens_sessao_total": 300, "num_sessoes": 2, "latencia_s": 3.0},
    ]
    r = resumir(linhas)
    assert r["A/todos"]["acerto"] == 0.5
    assert r["A/fato"]["tokens_prompt_medio"] == 150.0
    assert r["A/fato"]["tokens_sessao_medio"] == 150.0


def test_dataset_tem_campos_obrigatorios_e_os_dois_splits():
    dados = json.loads(Path("eval/data/conversas.json").read_text(encoding="utf-8"))
    assert {c["split"] for c in dados} == {"ajuste", "teste"}
    assert any(len(c["sessoes"]) >= 20 for c in dados)
    for c in dados:
        assert c["sessoes"] and c["perguntas"]
        for p in c["perguntas"]:
            assert {"tipo", "pergunta", "esperado", "proibido"} <= set(p)


def test_run_eval_gera_csv_e_resumo_com_mock(tmp_path, monkeypatch):
    from eval import run_eval
    from src.backend import llm

    def fake_chat(mensagens, json_mode=False, temperature=0.7):
        llm.uso["prompt_tokens"] += 10
        llm.uso["completion_tokens"] += 5
        llm.uso["chamadas"] += 1
        if json_mode:
            return '{"operacoes": []}'
        return "Atibaia designer"

    monkeypatch.setattr(llm, "chat", fake_chat)
    out_dir = tmp_path / "results"
    monkeypatch.setattr("sys.argv", ["run_eval", "--split", "ajuste", "--out", str(out_dir)])
    run_eval.main()

    assert (out_dir / "resultados.csv").exists()
    resumo = json.loads((out_dir / "resumo.json").read_text(encoding="utf-8"))
    assert "A_memoria/todos" in resumo
    assert "B_historico/todos" in resumo
    assert "tokens_sessao_medio" in resumo["A_memoria/todos"]
    conversas = {c["id"]: c for c in json.loads(run_eval.DADOS.read_text(encoding="utf-8"))}
    with (out_dir / "resultados.csv").open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            sessoes = conversas[linha["conversa"]]["sessoes"]
            turnos = sum(len(sessao) for sessao in sessoes) + 1
            chamadas_por_turno = 2 if linha["condicao"] == "A_memoria" else 1
            assert int(linha["num_sessoes"]) == len(sessoes) + 1
            assert int(linha["tokens_sessao_total"]) == turnos * chamadas_por_turno * 15
