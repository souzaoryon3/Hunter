/* Comportamento da pagina: assistente de precos. Conversa so em memoria; texto sempre via textContent. */
(() => {
    'use strict';
    const {$, element, notify, request, empty, safeProductLink} = window.HunterUI;
    const MAX_TURNS = 10;
    const URL_PATTERN = /(https?:\/\/[^\s<>()"']+[^\s<>()"'.,;:!?])/g;

    function initAssistant() {
        let history = [];
        let pending = false;

        // Links das respostas viram ancoras seguras; o restante permanece texto.
        function inline(target, text) {
            let last = 0;
            for (const match of text.matchAll(URL_PATTERN)) {
                target.append(document.createTextNode(text.slice(last, match.index)));
                const href = safeProductLink(match[0]);
                if (href) {
                    const link = element('a', '', 'ver oferta ↗');
                    link.href = href; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.title = href;
                    target.append(link);
                } else target.append(document.createTextNode(match[0]));
                last = match.index + match[0].length;
            }
            target.append(document.createTextNode(text.slice(last)));
        }

        // Apenas **negrito** e listas "- " sao interpretados; nada vira HTML.
        function richText(target, text) {
            // [texto](url) em markdown vira so a URL, tratada como link seguro em inline().
            text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '$2');
            for (const line of text.split('\n')) {
                if (!line.trim()) continue;
                const paragraph = element('p', line.trim().startsWith('- ') ? 'assistant-bullet' : '');
                for (const [index, part] of line.split(/\*\*([^*]+)\*\*/).entries()) {
                    if (index % 2) paragraph.append(element('strong', '', part));
                    else inline(paragraph, part);
                }
                target.append(paragraph);
            }
        }

        function bubble(role, text, meta) {
            const item = element('div', `assistant-message ${role}`);
            item.append(element('span', 'assistant-role', role === 'user' ? 'Você' : 'Assistente Hunter'));
            const body = element('div', 'assistant-body');
            if (role === 'user') body.append(element('p', '', text)); else richText(body, text);
            item.append(body);
            if (meta) item.append(element('span', 'hint', meta));
            $('chatMessages').append(item);
            item.scrollIntoView({block: 'nearest'});
            return item;
        }

        // Graficos dos produtos que o assistente consultou (dados da API, nunca do texto do modelo).
        function charts(item, list) {
            const chart = window.HunterPriceChart;
            if (!chart) return;
            for (const data of list.slice(0, 3)) {
                const figure = element('figure', 'assistant-chart');
                const caption = element('figcaption', '');
                caption.append(element('strong', '', data.nome), element('span', 'hint', ` · ${data.loja} · últimos ${data.dias} dias`));
                const box = element('div', 'analytics-chart');
                figure.append(caption, chart.insight(data.leitura), box);
                item.querySelector('.assistant-body').append(figure);
                chart.render(box, data.serie, {band: data.leitura && data.leitura.faixa_tipica, height: 210, maxWidth: 620});
            }
            if (list.length) item.scrollIntoView({block: 'nearest'});
        }

        function welcome() {
            empty($('chatMessages'), 'Comece uma conversa', 'Pergunte sobre um produto, compare lojas ou consulte seus alertas.');
        }

        async function ask(question) {
            if (pending) return;
            question = question.trim();
            if (question.length < 3) { notify('Digite uma pergunta com pelo menos 3 caracteres.', 'error'); return; }
            pending = true;
            $('chatSend').disabled = true;
            if (!history.length) $('chatMessages').replaceChildren();
            bubble('user', question);
            $('chatInput').value = '';
            const waiting = bubble('assistant', 'Consultando o histórico de preços…');
            waiting.classList.add('loading');
            $('chatMessages').setAttribute('aria-busy', 'true');
            try {
                const data = await request('/agente/perguntar', {method: 'POST', auth: true, timeout: 120000,
                    body: {pergunta: question, historico: history.slice(-MAX_TURNS)}});
                waiting.remove();
                const tools = (data.ferramentas || []).length ? `Fontes: ${data.ferramentas.join(', ').replaceAll('_', ' ')}` : '';
                const answer = bubble('assistant', data.resposta, tools);
                charts(answer, data.graficos || []);
                history.push({papel: 'usuario', texto: question.slice(0, 4000)}, {papel: 'assistente', texto: String(data.resposta).slice(0, 4000)});
            } catch (error) {
                waiting.remove();
                const failed = bubble('assistant', error.message);
                failed.classList.add('error');
                $('chatInput').value = question;
            } finally {
                pending = false;
                $('chatSend').disabled = false;
                $('chatMessages').removeAttribute('aria-busy');
                $('chatInput').focus();
            }
        }

        async function loadSuggestions() {
            try {
                const data = await request('/agente/sugestoes', {auth: true});
                const groups = (data.sugestoes || []).map(group => {
                    const box = element('div', 'assistant-suggestion-group');
                    box.append(element('h3', '', group.categoria));
                    for (const text of group.perguntas) {
                        const chip = element('button', 'button secondary small assistant-chip', text);
                        chip.type = 'button';
                        chip.addEventListener('click', () => ask(text));
                        box.append(chip);
                    }
                    return box;
                });
                $('suggestionList').replaceChildren(...groups);
            } catch (error) {
                $('suggestionList').replaceChildren(element('p', 'hint', error.message));
            }
        }

        $('chatForm').addEventListener('submit', event => { event.preventDefault(); ask($('chatInput').value); });
        $('chatInput').addEventListener('keydown', event => {
            if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); ask($('chatInput').value); }
        });
        $('clearChat').addEventListener('click', () => { if (!pending) { history = []; welcome(); $('chatInput').focus(); } });
        welcome();
        return loadSuggestions();
    }
    window.HunterPages.assistant = initAssistant;
})();
