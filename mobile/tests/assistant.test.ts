import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createApi, ApiError, AGENT_HISTORY_TURNS } from '../src/api/client';
import { parseRichText, toolLabel } from '../src/lib/richText';
import { conversationHistory, type Message } from '../src/lib/conversation';

const ok = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

test('pergunta ao assistente envia JWT, pergunta limpa e historico limitado', async () => {
  const historico = Array.from({ length: 14 }, (_, i) => ({ papel: i % 2 ? 'assistente' as const : 'usuario' as const, texto: `t${i}` + (i === 13 ? 'x'.repeat(5000) : '') }));
  const transport: typeof fetch = async (url, options) => {
    assert.equal(url, 'https://api.example.invalid/agente/perguntar');
    assert.equal(options?.method, 'POST');
    assert.equal(new Headers(options?.headers).get('Authorization'), 'Bearer fixture-token');
    const body = JSON.parse(String(options?.body));
    assert.equal(body.pergunta, 'qual o melhor mouse?');
    assert.equal(body.historico.length, AGENT_HISTORY_TURNS);
    assert.equal(body.historico[0].texto, 't4');
    assert.equal(body.historico.at(-1).texto.length, 4000);
    return ok({ resposta: 'Resposta.', ferramentas: ['buscar_produtos'], modelo: 'deepseek-v4-pro', aviso: 'IA' });
  };
  const api = createApi('https://api.example.invalid', 'fixture-token', () => assert.fail('Nao expira'), transport);
  assert.equal((await api.askAgent('  qual o melhor mouse?  ', historico)).resposta, 'Resposta.');
});

test('assistente exige login e repassa erro do servidor', async () => {
  const guest = createApi('https://api.example.invalid', null, () => {}, async () => assert.fail('Sem requisicao sem token'));
  await assert.rejects(guest.askAgent('pergunta', []), (err: ApiError) => err.status === 401);
  const limited = createApi('https://api.example.invalid', 'fixture-token', () => {}, async () => ok({ detail: 'Limite de 30 perguntas por hora atingido.' }, 429));
  await assert.rejects(limited.askAgent('pergunta', []), (err: ApiError) => err.status === 429 && err.message.startsWith('Limite de 30'));
});

test('texto do assistente: negrito, listas e somente links HTTPS seguros', () => {
  const lines = parseRichText('Melhor oferta: **R$ 349,00**\n\n- Amazon: [ver oferta](https://www.amazon.com.br/dp/B0C3BSZ56D).\n- Loja http://inseguro.example/x e <b>tag</b>');
  assert.equal(lines.length, 3);
  assert.deepEqual(lines[0].segments, [{ kind: 'text', value: 'Melhor oferta: ' }, { kind: 'bold', value: 'R$ 349,00' }]);
  assert.equal(lines[1].bullet, true);
  assert.deepEqual(lines[1].segments, [{ kind: 'text', value: 'Amazon: ' }, { kind: 'link', url: 'https://www.amazon.com.br/dp/B0C3BSZ56D' }, { kind: 'text', value: '.' }]);
  assert.ok(lines[2].segments.every(s => s.kind !== 'link'), 'HTTP nao vira link');
  assert.ok(lines[2].segments.some(s => s.kind === 'text' && s.value.includes('<b>tag</b>')), 'HTML continua texto');
  assert.equal(toolLabel('meus_alertas'), 'meus alertas');
});

test('historico da conversa ignora erros e pergunta sem resposta', () => {
  const messages: Message[] = [
    { id: 1, role: 'user', text: 'p1' }, { id: 2, role: 'assistant', text: 'r1', tools: [] },
    { id: 3, role: 'error', text: 'falhou', question: 'p2' },
    { id: 4, role: 'user', text: 'p3' },
  ];
  assert.deepEqual(conversationHistory(messages), [{ papel: 'usuario', texto: 'p1' }, { papel: 'assistente', texto: 'r1' }]);
});
