import httpx
import pytest

from src.backend import llm


class RespostaFalsa:
    def __init__(self, json_data=None, status=200, texto=""):
        self._json = json_data
        self.status_code = status
        self.text = texto

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "erro", request=httpx.Request("POST", "http://x"), response=self
            )

    def json(self):
        if self._json is None:
            raise ValueError("sem json")
        return self._json


def _post_que(resultado):
    def post(*a, **k):
        if isinstance(resultado, Exception):
            raise resultado
        return resultado

    return post


def test_chat_devolve_texto_e_acumula_tokens(monkeypatch):
    llm.resetar_uso()
    corpo = {"message": {"content": "oi"}, "prompt_eval_count": 10, "eval_count": 5}
    monkeypatch.setattr(httpx, "post", _post_que(RespostaFalsa(corpo)))
    assert llm.chat([{"role": "user", "content": "x"}]) == "oi"
    assert llm.uso == {"prompt_tokens": 10, "completion_tokens": 5, "chamadas": 1}


def test_json_mode_envia_format_json(monkeypatch):
    enviado = {}

    def post(url, json, timeout):
        enviado.update(json)
        return RespostaFalsa({"message": {"content": "{}"}})

    monkeypatch.setattr(httpx, "post", post)
    llm.chat([], json_mode=True)
    assert enviado["format"] == "json"


@pytest.mark.parametrize(
    "erro, trecho",
    [
        (httpx.ConnectError("x"), "conectar"),
        (httpx.ReadTimeout("x"), "demorou"),
    ],
)
def test_erros_de_rede_viram_llmerror(monkeypatch, erro, trecho):
    monkeypatch.setattr(httpx, "post", _post_que(erro))
    with pytest.raises(llm.LLMError, match=trecho):
        llm.chat([])


def test_status_de_erro_vira_llmerror(monkeypatch):
    monkeypatch.setattr(httpx, "post", _post_que(RespostaFalsa(status=500, texto="boom")))
    with pytest.raises(llm.LLMError, match="500"):
        llm.chat([])


@pytest.mark.parametrize("corpo", [{"sem": "message"}, None])
def test_resposta_inesperada_vira_llmerror(monkeypatch, corpo):
    monkeypatch.setattr(httpx, "post", _post_que(RespostaFalsa(corpo)))
    with pytest.raises(llm.LLMError, match="inesperada"):
        llm.chat([])