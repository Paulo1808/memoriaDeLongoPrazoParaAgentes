"""Cliente do Ollama (llama3.2 local). Único módulo que fala com o modelo."""
import httpx

from . import config


class LLMError(Exception):
    """Falha ao falar com o Ollama (fora do ar, modelo ausente, timeout...)."""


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
        return r.json()["message"]["content"]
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