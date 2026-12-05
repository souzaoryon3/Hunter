/* Grafico de historico de precos (SVG local, sem bibliotecas), no padrao dos comparadores:
   linha em degraus, faixa tipica (P25-P75), minimo/maximo, faixa da Black Week, coletas reais
   destacadas e leitura do preco atual. Usado no dashboard, no card do produto e no assistente. */
(() => {
    'use strict';
    const NS = 'http://www.w3.org/2000/svg';
    const DAY = 86400000;
    // Black Friday 2026 (27/11): Black Week de 23/11 a Cyber Monday 30/11, horario de Brasilia.
    const BLACK_WEEK = [Date.parse('2026-11-23T00:00:00-03:00'), Date.parse('2026-12-01T00:00:00-03:00')];
    const BLACK_FRIDAY = Date.parse('2026-11-27T12:00:00-03:00');
    const money = n => n == null ? '—' : Number(n).toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
    const shortDate = t => new Date(t).toLocaleDateString('pt-BR', {day: '2-digit', month: '2-digit'});
    const pct = n => `${Number(n).toLocaleString('pt-BR', {maximumFractionDigits: 1})}%`;

    function svg(tag, attrs, text) {
        const node = document.createElementNS(NS, tag);
        Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
        if (text != null) node.textContent = text;
        return node;
    }
    function html(tag, cls, text) {
        const node = document.createElement(tag);
        if (cls) node.className = cls;
        if (text != null) node.textContent = text;
        return node;
    }

    function render(container, series, options = {}) {
        container.replaceChildren();
        const points = (series || []).map(p => ({t: Date.parse(p.coletado_em), y: Number(p.preco), sim: !!p.simulado}))
            .filter(p => Number.isFinite(p.t) && Number.isFinite(p.y)).sort((a, b) => a.t - b.t);
        if (!points.length) { container.append(html('p', 'hint', 'Sem observações para desenhar o gráfico.')); return; }
        const width = Math.max(280, Math.min(options.maxWidth || 760, Math.round(container.clientWidth) || 640));
        const height = options.height || 240;
        const pad = {left: 64, right: 74, top: 22, bottom: 30};
        const minT = points[0].t, maxT = Math.max(points[points.length - 1].t, minT + DAY);
        const values = points.map(p => p.y);
        const band = options.band;
        let low = Math.min(...values), high = Math.max(...values);
        const margin = Math.max((high - low) * 0.12, high * 0.02, 1);
        low = Math.max(0, low - margin); high += margin;
        const x = t => pad.left + (t - minT) / (maxT - minT) * (width - pad.left - pad.right);
        const y = v => pad.top + (1 - (v - low) / (high - low)) * (height - pad.top - pad.bottom);
        const last = points[points.length - 1];
        const min = points.reduce((a, b) => (b.y < a.y ? b : a));
        const max = points.reduce((a, b) => (b.y > a.y ? b : a));
        const root = svg('svg', {viewBox: `0 0 ${width} ${height}`, class: 'price-chart', role: 'img',
            'aria-label': `Histórico de ${points.length} preços de ${shortDate(minT)} a ${shortDate(last.t)}. ` +
                `Mínimo ${money(min.y)}, máximo ${money(max.y)}, atual ${money(last.y)}.`});

        // Faixa da Black Week (atras de tudo).
        const bwStart = Math.max(BLACK_WEEK[0], minT), bwEnd = Math.min(BLACK_WEEK[1], maxT);
        if (bwEnd > bwStart) {
            root.append(svg('rect', {x: x(bwStart), y: pad.top, width: Math.max(2, x(bwEnd) - x(bwStart)),
                height: height - pad.top - pad.bottom, class: 'pc-blackweek'}));
            root.append(svg('text', {x: (x(bwStart) + x(bwEnd)) / 2, y: pad.top - 7, 'text-anchor': 'middle', class: 'pc-event'},
                'Black Friday'));
            if (BLACK_FRIDAY >= minT && BLACK_FRIDAY <= maxT) {
                root.append(svg('line', {x1: x(BLACK_FRIDAY), x2: x(BLACK_FRIDAY), y1: pad.top, y2: height - pad.bottom, class: 'pc-bf-line'}));
            }
        }
        // Faixa tipica do periodo (P25-P75), como o "preco tipico" dos comparadores.
        if (band && band[1] > band[0]) {
            const top = y(Math.min(band[1], high)), bottom = y(Math.max(band[0], low));
            root.append(svg('rect', {x: pad.left, y: top, width: width - pad.left - pad.right, height: Math.max(1, bottom - top), class: 'pc-band'}));
            root.append(svg('text', {x: width - pad.right + 6, y: (top + bottom) / 2 + 4, class: 'pc-band-label'}, 'típico'));
        }
        // Eixo Y com 3 linhas.
        for (let i = 0; i < 3; i++) {
            const v = low + (high - low) * (i + 0.5) / 3;
            root.append(svg('line', {x1: pad.left, x2: width - pad.right, y1: y(v), y2: y(v), class: 'pc-grid'}));
            root.append(svg('text', {x: pad.left - 8, y: y(v) + 4, 'text-anchor': 'end', class: 'pc-axis'}, money(v)));
        }
        root.append(svg('text', {x: pad.left, y: height - 10, class: 'pc-axis'}, shortDate(minT)));
        root.append(svg('text', {x: width - pad.right, y: height - 10, 'text-anchor': 'end', class: 'pc-axis'}, shortDate(last.t)));

        // Linha em degraus: o preco vale ate a proxima coleta (sem interpolar).
        let d = `M${x(points[0].t)},${y(points[0].y)}`;
        for (let i = 1; i < points.length; i++) d += ` H${x(points[i].t)} V${y(points[i].y)}`;
        d += ` H${x(maxT)}`;
        root.append(svg('path', {d, class: 'pc-line'}));

        // Coletas reais em destaque; pontos simulados ficam so na linha.
        const anySim = points.some(p => p.sim);
        points.filter(p => !p.sim).forEach(p => {
            const dot = svg('circle', {cx: x(p.t), cy: y(p.y), r: 3.6, class: 'pc-real'});
            dot.append(svg('title', {}, `${new Date(p.t).toLocaleString('pt-BR')}: ${money(p.y)} (coleta real)`));
            root.append(dot);
        });
        // Minimo, maximo e preco atual.
        const mark = (p, label, cls, dy) => {
            root.append(svg('circle', {cx: x(p.t), cy: y(p.y), r: 4.5, class: cls}));
            root.append(svg('text', {x: Math.min(Math.max(x(p.t), pad.left + 30), width - pad.right - 30), y: y(p.y) + dy,
                'text-anchor': 'middle', class: 'pc-mark'}, label));
        };
        if (max.y > min.y) {
            mark(max, `máx ${money(max.y)}`, 'pc-max', -9);
            mark(min, `mín ${money(min.y)}`, 'pc-min', 17);
        }
        root.append(svg('text', {x: width - pad.right + 6, y: y(last.y) + 4, class: 'pc-current'}, money(last.y)));

        // Leitura por ponteiro: linha vertical e preco do dia.
        const cursor = svg('g', {class: 'pc-cursor', visibility: 'hidden'});
        const cursorLine = svg('line', {y1: pad.top, y2: height - pad.bottom});
        const cursorDot = svg('circle', {r: 4});
        const cursorText = svg('text', {y: pad.top + 12, 'text-anchor': 'middle'});
        cursor.append(cursorLine, cursorDot, cursorText);
        root.append(cursor);
        const hit = svg('rect', {x: pad.left, y: pad.top, width: width - pad.left - pad.right, height: height - pad.top - pad.bottom, fill: 'transparent'});
        hit.addEventListener('pointermove', event => {
            const box = root.getBoundingClientRect();
            const t = minT + ((event.clientX - box.left) * width / box.width - pad.left) / (width - pad.left - pad.right) * (maxT - minT);
            let p = points[0];
            for (const q of points) { if (q.t <= t) p = q; else break; }
            const cx = Math.min(Math.max(x(Math.max(t, minT)), pad.left), width - pad.right);
            cursorLine.setAttribute('x1', cx); cursorLine.setAttribute('x2', cx);
            cursorDot.setAttribute('cx', cx); cursorDot.setAttribute('cy', y(p.y));
            cursorText.setAttribute('x', Math.min(Math.max(cx, pad.left + 60), width - pad.right - 60));
            cursorText.textContent = `${shortDate(t)} · ${money(p.y)}`;
            cursor.setAttribute('visibility', 'visible');
        });
        hit.addEventListener('pointerleave', () => cursor.setAttribute('visibility', 'hidden'));
        root.append(hit);
        container.append(root);

        const legend = html('p', 'pc-legend');
        legend.append(html('span', 'pc-key line', 'Preço (degraus entre coletas)'), html('span', 'pc-key real', 'Coleta real'));
        if (band) legend.append(html('span', 'pc-key band', 'Faixa típica'));
        if (bwEnd > bwStart) legend.append(html('span', 'pc-key bw', 'Black Week · 27/11'));
        container.append(legend);
        if (anySim) container.append(html('p', 'hint', 'Inclui histórico simulado para demonstração entre as coletas reais (pontos destacados).'));
    }

    // Selo "preco baixo / tipico / alto" e resumo do periodo.
    function insight(leitura) {
        const box = html('div', 'price-insight');
        if (!leitura || leitura.status !== 'ok') {
            box.append(html('p', 'hint', (leitura && leitura.mensagem) || 'Histórico insuficiente para avaliar o preço.'));
            return box;
        }
        const labels = {baixo: 'Preço baixo', tipico: 'Preço típico', alto: 'Preço alto'};
        if (leitura.classificacao) box.append(html('span', `price-verdict ${leitura.classificacao}`, labels[leitura.classificacao]));
        const parts = [`Atual ${money(leitura.preco_atual)}`, `faixa típica ${money(leitura.faixa_tipica[0])} – ${money(leitura.faixa_tipica[1])}`,
            `mín ${money(leitura.minimo)}`, `máx ${money(leitura.maximo)}`];
        box.append(html('p', '', parts.join(' · ')));
        if (leitura.menor_preco_do_periodo) box.append(html('p', 'price-note good', 'Menor preço do período observado.'));
        else if (leitura.dias_sem_preco_menor > 0) box.append(html('p', 'hint', `Já esteve mais barato há ${leitura.dias_sem_preco_menor} dias ou menos.`));
        return box;
    }

    // Veredito da Black Friday para um produto (resultado de /analytics/historico -> black_friday).
    function blackFriday(item) {
        const box = html('div', 'bf-verdict');
        if (!item) { box.append(html('p', 'hint', 'Sem histórico suficiente em outubro e na Black Week para avaliar a Black Friday.')); return box; }
        const texts = {
            desconto_real: ['Desconto real', `${money(item.preco_black_friday)} em ${shortDate(Date.parse(item.dia_menor_preco + 'T12:00:00-03:00'))}: ${pct(item.desconto_vs_outubro_percentual)} abaixo do preço de outubro (${money(item.preco_outubro)}).`],
            maquiagem: ['Maquiagem de preço', `Subiu ${pct(item.alta_antes_percentual)} antes da data (${money(item.preco_outubro)} → ${money(item.preco_antes)}) e a "promoção" de ${money(item.preco_black_friday)} só voltou ao preço de outubro.`],
            sem_desconto: ['Sem desconto', `Na Black Week ficou em ${money(item.preco_black_friday)}, praticamente o mesmo preço das semanas anteriores.`],
            variacao_pequena: ['Variação pequena', `Menor preço na Black Week: ${money(item.preco_black_friday)} (antes: ${money(item.preco_antes)}; outubro: ${money(item.preco_outubro)}).`],
        };
        const [title, text] = texts[item.classificacao] || texts.variacao_pequena;
        box.classList.add(item.classificacao);
        box.append(html('strong', '', `Black Friday 2026: ${title}`), html('p', '', text));
        return box;
    }

    window.HunterPriceChart = {render, insight, blackFriday, money, shortDate};
})();
