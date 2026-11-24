"""Rotas do assistente; exige login e a migracao 010 (limite por usuario)."""

import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from agent.config import AgentNotConfigured, AgentSettings
from agent.llm import DeepSeekClient, LLMError
from agent.service import answer
from backend.database import get_db
from backend.dependencies import usuario_autenticado

SUGESTOES = [
    {"categoria": "Preço de um produto", "perguntas": [
        "O preço do mouse Logitech G502 está bom agora?",
        "Qual foi o menor preço observado do headset HyperX Cloud?",
        "Esse produto caiu de preço desde a última coleta?",
    ]},
    {"categoria": "Comparar lojas", "perguntas": [
        "Onde está mais barato um teclado mecânico agora?",
        "Qual loja tem o mousepad gamer mais barato?",
    ]},
    {"categoria": "Oportunidades", "perguntas": [
        "Quais produtos tiveram as maiores quedas de preço nesta semana?",
        "Tem alguma oportunidade de monitor abaixo de R$ 1.000?",
    ]},
    {"categoria": "Meus alertas", "perguntas": [
        "Algum produto dos meus alertas está perto do preço que eu defini?",
        "Qual dos meus alertas está mais longe do preço desejado?",
    ]},
]


class Turno(BaseModel):
    papel: Literal["usuario", "assistente"]
    texto: str = Field(min_length=1, max_length=4000)


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=3, max_length=1000)
    historico: list[Turno] = Field(default_factory=list, max_length=10)

    @field_validator("pergunta", mode="before")
    @classmethod
    def limpar(cls, value):
        return value.strip() if isinstance(value, str) else value


def get_agent_client():
    try:
        return DeepSeekClient(AgentSettings.load())
    except AgentNotConfigured as exc:
        raise HTTPException(503, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(503, f"Assistente mal configurado: {exc}") from None


def get_agent_limit():
    try:
        return AgentSettings.load().max_per_hour
    except (AgentNotConfigured, ValueError):
        return 30


router = APIRouter(prefix="/agente", tags=["Assistente"])


@router.get("/sugestoes")
async def sugestoes(usuario=Depends(usuario_autenticado)):
    return {"sugestoes": SUGESTOES}


@router.post("/perguntar")
async def perguntar(
    body: Pergunta,
    usuario=Depends(usuario_autenticado),
    conn=Depends(get_db),
    client=Depends(get_agent_client),
    limit: int = Depends(get_agent_limit),
):
    if not await conn.fetchval("SELECT to_regclass('hunter_agent_questions') IS NOT NULL"):
        raise HTTPException(503, "Assistente exige a migracao 010.")
    recent = await conn.fetchval(
        "SELECT count(*) FROM hunter_agent_questions WHERE usuario_id=$1 AND created_at > now() - interval '1 hour'",
        usuario["id"],
    )
    if recent >= limit:
        raise HTTPException(429, f"Limite de {limit} perguntas por hora atingido. Tente mais tarde.")
    started = time.monotonic()
    status, result = "erro", {"ferramentas": [], "uso": {}}
    try:
        result = await answer(
            body.pergunta, [t.model_dump() for t in body.historico], conn, usuario["id"], client
        )
        status = "ok"
    except LLMError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    finally:
        await conn.execute(
            """INSERT INTO hunter_agent_questions(usuario_id,status,modelo,ferramentas,tamanho_pergunta,
            tokens_entrada,tokens_saida,duracao_ms) VALUES($1,$2,$3,$4,$5,$6,$7,$8)""",
            usuario["id"], status, client.model, result["ferramentas"], len(body.pergunta),
            int(result["uso"].get("prompt_tokens", 0)), int(result["uso"].get("completion_tokens", 0)),
            int((time.monotonic() - started) * 1000),
        )
    return {
        "resposta": result["resposta"],
        "ferramentas": sorted(set(result["ferramentas"])),
        "modelo": client.model,
        "aviso": "Respostas geradas por IA a partir do histórico observado. Confirme preço, frete e estoque na loja.",
    }
