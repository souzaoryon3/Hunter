import { safeProductUrl } from './format';

export type Segment = { kind: 'text' | 'bold'; value: string } | { kind: 'link'; url: string };
export type Line = { bullet: boolean; segments: Segment[] };

const URL_PATTERN = /(https?:\/\/[^\s<>()"']+[^\s<>()"'.,;:!?])/g;
const MARKDOWN_LINK = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;

function inline(text: string, kind: 'text' | 'bold'): Segment[] {
  const parts: Segment[] = [];
  let last = 0;
  for (const match of text.matchAll(URL_PATTERN)) {
    if (match.index! > last) parts.push({ kind, value: text.slice(last, match.index) });
    const url = safeProductUrl(match[0]);
    parts.push(url ? { kind: 'link', url } : { kind, value: match[0] });
    last = match.index! + match[0].length;
  }
  if (last < text.length) parts.push({ kind, value: text.slice(last) });
  return parts;
}

/** Interpreta so **negrito**, listas "- " e URLs HTTPS; todo o resto continua texto puro. */
export function parseRichText(text: string): Line[] {
  const lines: Line[] = [];
  for (const raw of text.replace(MARKDOWN_LINK, '$2').split('\n')) {
    const trimmed = raw.trim();
    if (!trimmed) continue;
    const bullet = /^[-•]\s+/.test(trimmed);
    const content = bullet ? trimmed.replace(/^[-•]\s+/, '') : trimmed;
    const segments = content.split(/\*\*([^*]+)\*\*/).flatMap((part, index) => (part ? inline(part, index % 2 ? 'bold' : 'text') : []));
    lines.push({ bullet, segments });
  }
  return lines;
}

/** Nome de ferramenta da API para leitura humana: "buscar_produtos" -> "buscar produtos". */
export const toolLabel = (name: string) => name.replace(/_/g, ' ');
