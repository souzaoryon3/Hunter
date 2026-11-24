"""Configuracao do assistente; a chave so existe em variavel de ambiente."""

import os
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from config.settings import bounded_int

DEFAULT_MODEL = "deepseek-v4-pro"
DEFAULT_BASE_URL = "https://api.deepseek.com"
MODELS = ("deepseek-v4-pro", "deepseek-flash")


class AgentNotConfigured(RuntimeError):
    """Sem DEEPSEEK_API_KEY o assistente fica desligado; o restante da API segue normal."""


@dataclass(frozen=True)
class AgentSettings:
    api_key: str = field(repr=False)
    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_BASE_URL
    timeout: int = 60
    thinking: bool = False
    max_per_hour: int = 30

    @classmethod
    def load(cls):
        key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not key or key.upper().startswith(("REPLACE_", "CHANGE_", "YOUR_")):
            raise AgentNotConfigured("Assistente desativado: defina DEEPSEEK_API_KEY.")
        model = os.environ.get("DEEPSEEK_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
        if model not in MODELS:
            raise ValueError("DEEPSEEK_MODEL deve ser um de: " + ", ".join(MODELS))
        base = os.environ.get("DEEPSEEK_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
        parts = urlsplit(base)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.query:
            raise ValueError("DEEPSEEK_BASE_URL exige HTTPS sem credenciais.")
        thinking = os.environ.get("DEEPSEEK_THINKING", "0").strip().lower()
        if thinking not in ("0", "1", "false", "true"):
            raise ValueError("DEEPSEEK_THINKING deve ser 0 ou 1.")
        return cls(
            key,
            model,
            base,
            bounded_int("DEEPSEEK_TIMEOUT", 60, 5, 180),
            thinking in ("1", "true"),
            bounded_int("HUNTER_AGENT_MAX_PER_HOUR", 30, 1, 1000),
        )
