"""Cliente do Ollama (llama3.2 local). Único módulo que fala com o modelo."""
import httpx

from . import config


class LLMError(Exception):
    """Falha ao falar com o Ollama (fora do ar, modelo ausente, timeout...)."""


# Consumo acumulado de tokens desde o último `resetar_uso()`. Usado pela avaliação (eval/).
uso = {"prompt_tokens": 0, "completion_tokens": 0, "chamadas": 0}


def resetar_uso() -> None:
    uso.update(prompt_tokens=0, completion_tokens=0, chamadas=0)


def chat(mensagens: list[dict], json_mode: bool = False, temperature: float = 0.7) -> str:
    """Envia as mensagens ao modelo e devolve o texto da resposta.

    json_mode=True força a saída em JSON (usado na extração de memórias).
    """
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": mensagens,
        "stream": False,
        "options": {"temperature": temperature},
    }
    if json_mode:
        payload["format"] = "json"
    try:
        r = httpx.post(
            f"{config.OLLAMA_URL}/api/chat", json=payload, timeout=config.OLLAMA_TIMEOUT
        )
        r.raise_for_status()
        dados = r.json()
        uso["prompt_tokens"] += int(dados.get("prompt_eval_count", 0) or 0)
        uso["completion_tokens"] += int(dados.get("eval_count", 0) or 0)
        uso["chamadas"] += 1
        return dados["message"]["content"]
    except httpx.ConnectError as e:
        raise LLMError(
            f"Não consegui conectar ao Ollama em {config.OLLAMA_URL}. "
            "Ele está rodando? (ollama serve)"
        ) from e
    except httpx.TimeoutException as e:
        raise LLMError("O Ollama demorou demais para responder (timeout).") from e
    except httpx.HTTPStatusError as e:
        raise LLMError(
            f"O Ollama respondeu com erro {e.response.status_code}: {e.response.text}"
        ) from e
    except (KeyError, ValueError) as e:
        raise LLMError("Resposta inesperada do Ollama.") from e