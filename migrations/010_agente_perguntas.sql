-- Assistente de precos: somente metadados de uso para limite por usuario e auditoria.
-- O texto das perguntas e das respostas nao e armazenado.
CREATE TABLE hunter_agent_questions (
    id BIGSERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('ok', 'erro')),
    modelo TEXT NOT NULL,
    ferramentas TEXT[] NOT NULL DEFAULT '{}',
    tamanho_pergunta INTEGER NOT NULL CHECK (tamanho_pergunta >= 0),
    tokens_entrada INTEGER NOT NULL DEFAULT 0 CHECK (tokens_entrada >= 0),
    tokens_saida INTEGER NOT NULL DEFAULT 0 CHECK (tokens_saida >= 0),
    duracao_ms INTEGER NOT NULL CHECK (duracao_ms >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX hunter_agent_questions_user_time ON hunter_agent_questions(usuario_id, created_at DESC);
