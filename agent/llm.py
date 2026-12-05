"""Cliente DeepSeek (formato OpenAI /chat/completions). Erros nunca expoem a chave."""

import requests
from starlette.concurrency import run_in_threadpool


class LLMError(RuntimeError):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


# Mensagens fixas: o corpo de erro do provedor nao chega ao usuario nem aos logs.
STATUS_MESSAGES = {
    401: ("Chave da DeepSeek recusada; confira DEEPSEEK_API_KEY.", 503),
    402: ("Saldo da conta DeepSeek insuficiente.", 503),
    429: ("O provedor do assistente esta limitando requisicoes. Tente em instantes.", 503),
}


class DeepSeekClient:
    def __init__(self, settings, session=None):
        self.settings = settings
        self.session = session or requests.Session()

    @property
    def model(self):
        return self.settings.model

    def _post(self, payload):
        try:
            response = self.session.post(
                self.settings.base_url + "/chat/completions",
                json=payload,
                headers={"Authorization": "Bearer " + self.settings.api_key},
                timeout=self.settings.timeout,
            )
        except requests.Timeout:
            raise LLMError("O assistente demorou demais para responder. Tente novamente.", 504) from None
        except requests.RequestException:
            raise LLMError("Nao foi possivel contatar o provedor do assistente.") from None
        if response.status_code != 200:
            message, status = STATUS_MESSAGES.get(
                response.status_code, ("O provedor do assistente retornou um erro.", 502)
            )
            raise LLMError(message, status)
        try:
            data = response.json()
            message = data["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise LLMError("Resposta invalida do provedor do assistente.") from None
        return message, data.get("usage") or {}

    async def chat(self, messages, tools=None, allow_tools=True):
        payload = {
            "model": self.settings.model,
            "messages": messages,
            "max_tokens": 4000,
            "stream": False,
            "thinking": {"type": "enabled" if self.settings.thinking else "disabled"},
        }
        if tools:
            payload["tools"] = tools
            if not allow_tools:
                payload["tool_choice"] = "none"
        return await run_in_threadpool(self._post, payload)
