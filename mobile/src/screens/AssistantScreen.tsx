import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, KeyboardAvoidingView, Platform, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { useApp } from '../context/AppProvider';
import { useResource } from '../hooks/useResource';
import { conversationHistory, type Message } from '../lib/conversation';
import { parseRichText, toolLabel, type Line } from '../lib/richText';
import { ErrorNotice, Guest, Header, Icon, Screen, openProduct } from '../ui/components';
import { colors, styles } from '../ui/theme';

const MIN_QUESTION = 3;
const MAX_QUESTION = 1000;

function RichText({ lines, onLinkError }: { lines: Line[]; onLinkError: (message: string) => void }) {
  return <View style={{ gap: 6 }}>{lines.map((line, index) => <View key={index} style={line.bullet ? local.bullet : undefined}>
    {line.bullet && <Text style={local.bulletMark}>•</Text>}
    <Text style={[styles.body, { flex: 1 }]}>{line.segments.map((segment, part) => segment.kind === 'link'
      ? <Text key={part} accessibilityRole="link" accessibilityHint="Abre a oferta na loja" style={local.link}
        onPress={() => { void openProduct(segment.url).catch(err => onLinkError((err as Error).message)); }}>ver oferta ↗</Text>
      : <Text key={part} style={segment.kind === 'bold' ? { fontWeight: '700' } : undefined}>{segment.value}</Text>)}</Text>
  </View>)}</View>;
}

export function AssistantScreen() {
  const { api, authenticated } = useApp();
  const currentApi = useRef(api); currentApi.current = api;
  const loadSuggestions = useCallback(() => api.agentSuggestions(), [api]);
  const suggestions = useResource(loadSuggestions, authenticated);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [pending, setPending] = useState(false);
  const [linkError, setLinkError] = useState<string | null>(null);
  const nextId = useRef(1);
  const controller = useRef<AbortController | null>(null);
  const list = useRef<FlatList<Message>>(null);

  // Troca de conta ou servidor: a conversa anterior nao pode aparecer para outra sessao.
  useEffect(() => {
    controller.current?.abort();
    setMessages([]); setInput(''); setPending(false); setLinkError(null);
  }, [api]);
  useEffect(() => () => controller.current?.abort(), []);

  const ask = async (raw: string) => {
    const question = raw.trim().slice(0, MAX_QUESTION);
    if (pending || question.length < MIN_QUESTION) return;
    const history = conversationHistory(messages);
    const abort = new AbortController();
    controller.current = abort;
    setPending(true); setLinkError(null); setInput('');
    setMessages(previous => [...previous.filter(m => m.role !== 'error'), { id: nextId.current++, role: 'user', text: question }]);
    try {
      const answer = await api.askAgent(question, history, abort.signal);
      if (currentApi.current !== api || abort.signal.aborted) return;
      setMessages(previous => [...previous, { id: nextId.current++, role: 'assistant', text: answer.resposta, tools: answer.ferramentas }]);
    } catch (err) {
      if (currentApi.current !== api || abort.signal.aborted) return;
      // A pergunta que falhou sai do historico enviado a API e ganha "Tentar novamente".
      setMessages(previous => [...previous.slice(0, -1), { id: nextId.current++, role: 'error', text: (err as Error).message, question }]);
    } finally {
      if (currentApi.current === api && controller.current === abort) { setPending(false); controller.current = null; }
    }
  };

  const reset = () => { if (!pending) { setMessages([]); setLinkError(null); } };
  const canSend = !pending && input.trim().length >= MIN_QUESTION;

  const intro = <View style={{ gap: 14 }}>
    <View style={[styles.card, { backgroundColor: colors.pale }]}>
      <Icon name="chart-timeline-variant" color={colors.green} size={30} />
      <Text style={styles.section}>Pergunte ao histórico.</Text>
      <Text style={styles.subtitle}>Compare lojas, veja quedas de preço e acompanhe seus alertas. As respostas usam só os preços observados pelo Hunter.</Text>
    </View>
    <ErrorNotice message={suggestions.error} onRetry={() => void suggestions.refresh()} />
    {suggestions.loading && !suggestions.data && <ActivityIndicator color={colors.green} />}
    {suggestions.data?.sugestoes.map(group => <View key={group.categoria} style={{ gap: 8 }}>
      <Text style={[styles.small, { fontWeight: '700', color: colors.ink }]}>{group.categoria}</Text>
      {group.perguntas.map(question => <Pressable key={question} accessibilityRole="button" accessibilityLabel={`Perguntar: ${question}`}
        disabled={pending} onPress={() => void ask(question)} style={({ pressed }) => [styles.chip, local.suggestion, pressed && { opacity: .7 }]}>
        <Text style={styles.chipText}>{question}</Text>
      </Pressable>)}
    </View>)}
  </View>;

  const renderItem = ({ item }: { item: Message }) => {
    if (item.role === 'user') return <View style={[local.bubble, local.user]}><Text style={[styles.body, { color: colors.white }]}>{item.text}</Text></View>;
    if (item.role === 'error') return <View style={{ gap: 8 }}>
      <View style={[local.bubble, local.user]}><Text style={[styles.body, { color: colors.white }]}>{item.question}</Text></View>
      <ErrorNotice message={item.text} onRetry={pending ? undefined : () => { setMessages(previous => previous.filter(m => m.id !== item.id)); void ask(item.question); }} />
    </View>;
    return <View accessibilityLiveRegion="polite" style={[local.bubble, local.assistant]}>
      <Text style={local.role}>Assistente Hunter</Text>
      <RichText lines={parseRichText(item.text)} onLinkError={setLinkError} />
      {item.tools.length > 0 && <Text style={styles.small}>Fontes: {item.tools.map(toolLabel).join(', ')}</Text>}
    </View>;
  };

  return <Screen>
    <Header title="Assistente" subtitle="Pergunte sobre preços, lojas e seus alertas."
      right={authenticated && messages.length > 0 ? <Pressable accessibilityRole="button" accessibilityLabel="Nova conversa" disabled={pending} onPress={reset}
        style={{ backgroundColor: colors.lime, padding: 12, borderRadius: 16, opacity: pending ? .5 : 1 }}><Icon name="restart" /></Pressable> : undefined} />
    {!authenticated ? <Guest title="Pergunte ao histórico de preços." message="Entre para conversar com o assistente sobre ofertas, quedas de preço e os seus alertas." /> :
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <FlatList ref={list} data={messages} keyExtractor={item => String(item.id)} renderItem={renderItem}
          contentContainerStyle={[styles.content, { gap: 12, flexGrow: 1 }]} keyboardShouldPersistTaps="handled"
          onContentSizeChange={() => { if (messages.length) list.current?.scrollToEnd({ animated: true }); }}
          ListHeaderComponent={messages.length ? undefined : intro}
          ListFooterComponent={<View style={{ gap: 12 }}>
            {pending && <View style={[local.bubble, local.assistant, styles.row]} accessibilityLabel="Consultando o histórico de preços">
              <ActivityIndicator color={colors.green} /><Text style={styles.subtitle}>Consultando o histórico de preços…</Text></View>}
            <ErrorNotice message={linkError} />
          </View>} />
        <View style={local.composer}>
          <TextInput accessibilityLabel="Sua pergunta" value={input} onChangeText={setInput} maxLength={MAX_QUESTION} multiline editable={!pending}
            placeholder="Ex.: Onde está mais barato um headset HyperX?" placeholderTextColor={colors.muted} style={local.input} />
          <Pressable accessibilityRole="button" accessibilityLabel="Enviar pergunta" accessibilityState={{ disabled: !canSend, busy: pending }}
            disabled={!canSend} onPress={() => void ask(input)} style={[local.send, { opacity: canSend ? 1 : .45 }]}>
            {pending ? <ActivityIndicator color={colors.white} /> : <Icon name="send" color={colors.white} size={20} />}
          </Pressable>
        </View>
        <Text style={[styles.small, { paddingHorizontal: 20, paddingBottom: 8 }]}>Respostas geradas por IA. Confirme preço, frete e estoque na loja.</Text>
      </KeyboardAvoidingView>}
  </Screen>;
}

const local = StyleSheet.create({
  bubble: { maxWidth: '88%', padding: 14, borderRadius: 18, gap: 8 },
  user: { alignSelf: 'flex-end', backgroundColor: colors.ink, borderBottomRightRadius: 6 },
  assistant: { alignSelf: 'flex-start', backgroundColor: colors.white, borderWidth: 1, borderColor: colors.line, borderBottomLeftRadius: 6 },
  role: { color: colors.muted, fontSize: 11, fontWeight: '700', letterSpacing: .4 },
  bullet: { flexDirection: 'row', gap: 8, paddingLeft: 2 },
  bulletMark: { color: colors.green, fontSize: 15, lineHeight: 23, fontWeight: '700' },
  link: { color: colors.green, fontWeight: '700', textDecorationLine: 'underline' },
  suggestion: { borderRadius: 14, alignItems: 'flex-start' },
  composer: { flexDirection: 'row', alignItems: 'flex-end', gap: 10, paddingHorizontal: 16, paddingTop: 10, paddingBottom: 6, borderTopWidth: 1, borderTopColor: colors.line, backgroundColor: colors.paper },
  input: { flex: 1, minHeight: 48, maxHeight: 120, backgroundColor: colors.white, borderRadius: 16, borderWidth: 1, borderColor: colors.line, paddingHorizontal: 14, paddingTop: 13, paddingBottom: 13, color: colors.ink, fontSize: 16 },
  send: { width: 48, height: 48, borderRadius: 16, backgroundColor: colors.green, alignItems: 'center', justifyContent: 'center' },
});
