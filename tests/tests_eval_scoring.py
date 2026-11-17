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
         "tokens_prompt": 100, "latencia_s": 1.0},
        {"condicao": "A", "tipo": "fato", "acerto": False, "desatualizado": True,
         "tokens_prompt": 200, "latencia_s": 3.0},
    ]
    r = resumir(linhas)
    assert r["A/todos"]["acerto"] == 0.5
    assert r["A/fato"]["tokens_prompt_medio"] == 150.0


def test_dataset_tem_campos_obrigatorios_e_os_dois_splits():
    dados = json.loads(Path("eval/data/conversas.json").read_text(encoding="utf-8"))
    assert {c["split"] for c in dados} == {"ajuste", "teste"}
    for c in dados:
        assert c["sessoes"] and c["perguntas"]
        for p in c["perguntas"]:
            assert {"tipo", "pergunta", "esperado", "proibido"} <= set(p)