import type { AgentTurn } from '../api/types';

export type Message =
  | { id: number; role: 'user'; text: string }
  | { id: number; role: 'assistant'; text: string; tools: string[] }
  | { id: number; role: 'error'; text: string; question: string };

/** Turnos aceitos pela API: so perguntas respondidas, sem mensagens de erro. */
export function conversationHistory(messages: Message[]): AgentTurn[] {
  const turns: AgentTurn[] = [];
  messages.forEach((message, index) => {
    const answer = messages[index + 1];
    if (message.role === 'user' && answer?.role === 'assistant') {
      turns.push({ papel: 'usuario', texto: message.text }, { papel: 'assistente', texto: answer.text });
    }
  });
  return turns;
}
