"""Estatistica por oferta; sem previsoes nem preenchimento de historico ausente."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

from data_mining.repository import DEMO_SOURCE

# Brasil sem horario de verao desde 2019: UTC-3 fixo, sem depender de tzdata.
BRASILIA = timezone(timedelta(hours=-3))
BLACK_FRIDAY_2026 = date(2026, 11, 27)

FEATURES = ['log_preco_medio', 'volatilidade_percentual', 'variacao_percentual', 'observacoes']


def prepare(rows, now=None):
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    frame = pd.DataFrame([dict(row) for row in rows])
    if frame.empty:
        return frame
    frame['preco'] = pd.to_numeric(frame['preco'], errors='coerce')
    frame['coletado_em'] = pd.to_datetime(frame['coletado_em'], utc=True, errors='coerce')
    frame = frame.loc[np.isfinite(frame['preco']) & (frame['preco'] > 0)
                      & frame['coletado_em'].notna() & (frame['coletado_em'] <= now)].copy()
    # Fontes repetidas no mesmo instante nao aumentam artificialmente a amostra.
    return frame.sort_values(['coletado_em', 'id']).drop_duplicates(['produto_id', 'coletado_em'], keep='last')


def statistics(rows, now=None, threshold=5):
    now = pd.Timestamp(now or datetime.now(timezone.utc))
    frame = prepare(rows, now)
    products = []
    if not frame.empty:
        # Vetorizado por produto (antes: laco por grupo, lento com dezenas de milhares de linhas).
        frame = frame.assign(preco=frame['preco'].astype(float), dia=frame['coletado_em'].dt.normalize())
        groups = frame.groupby('produto_id', sort=True)
        prices = groups['preco']
        agg = pd.DataFrame(dict(n=prices.size(), first=prices.first(), last=prices.last(), mean=prices.mean(),
                                total=prices.sum(), low=prices.min(), high=prices.max(), std=prices.std(ddof=0),
                                days=groups['dia'].nunique()))
        tail = groups.tail(1).set_index('produto_id')
        head = groups.head(1).set_index('produto_id')
        before = groups.nth(-2).set_index('produto_id')
        for pid, a in agg.iterrows():
            last = tail.loc[pid]
            n = int(a['n'])
            prev = before.loc[pid] if n >= 2 else None
            variation = float((a['last'] / a['first'] - 1) * 100) if n >= 2 else None
            drop = float((1 - a['last'] / prev['preco']) * 100) if n >= 2 else None
            discount = float((1 - a['last'] / ((a['total'] - a['last']) / (n - 1))) * 100) if n >= 2 else None
            fresh = (now - last['coletado_em']).total_seconds() <= 7 * 86400
            near = n >= 2 and (last['coletado_em'] - prev['coletado_em']).total_seconds() <= 7 * 86400
            days = int(a['days'])
            detected = bool(n >= 2 and fresh and near and last['disponivel'] and drop >= threshold)
            opportunity = bool(detected and n >= 3 and days >= 2 and discount >= threshold)
            products.append(dict(produto_id=int(pid), nome=str(last['nome']), loja=str(last['loja']),
                preco_atual=float(a['last']), preco_medio=float(a['mean']),
                preco_minimo=float(a['low']), preco_maximo=float(a['high']), observacoes=n,
                dias_observados=days, variacao_percentual=variation, queda_recente_percentual=drop,
                desconto_media_anterior_percentual=discount,
                volatilidade_percentual=float(a['std'] / a['mean'] * 100) if n >= 2 else None,
                disponivel=bool(last['disponivel']), atualizado=bool(fresh),
                primeira_observacao=head.loc[pid, 'coletado_em'].isoformat(),
                ultima_observacao=last['coletado_em'].isoformat(),
                queda_detectada=detected, oportunidade=opportunity))
    return dict(produtos=products, resumo=dict(produtos=len(products), observacoes=int(len(frame)),
        quedas=sum(p['queda_detectada'] for p in products), oportunidades=sum(p['oportunidade'] for p in products)),
        limiar_percentual=threshold, mensagem=('Sem observações válidas no período.' if not products else
        'Uma observação não permite calcular variação. Oportunidades são sinais exploratórios, não garantia de compra.'))


def analytical_history(rows, now=None):
    frame = prepare(rows, now)
    if frame.empty:
        return []
    prices = frame['preco'].astype(float)
    means = prices.rolling(window=3, min_periods=3).mean()
    changes = prices.pct_change(fill_method=None) * 100
    return [dict(coletado_em=row['coletado_em'].isoformat(), preco=float(row['preco']),
        media_movel_3=None if pd.isna(means.loc[index]) else float(means.loc[index]),
        variacao_anterior_percentual=None if pd.isna(changes.loc[index]) else float(changes.loc[index]),
        disponivel=bool(row['disponivel']),
        simulado=row.get('fonte_coleta') == DEMO_SOURCE) for index, row in frame.iterrows()]


def price_insight(series):
    """Leitura do preco atual no estilo dos comparadores: faixa tipica (P25-P75), minimo,
    maximo, classificacao baixo/tipico/alto e ha quantos dias nao ficava tao barato."""
    prices = [p['preco'] for p in series]
    if len(prices) < 2:
        return dict(status='dados_insuficientes', mensagem='São necessárias ao menos duas observações.')
    current, previous = prices[-1], prices[:-1]
    low, high = float(np.percentile(prices, 25)), float(np.percentile(prices, 75))
    level = None
    if len(prices) >= 5 and high > low:
        level = 'baixo' if current < low else 'alto' if current > high else 'tipico'
    cheaper_before = [p for p in reversed(series[:-1]) if p['preco'] < current]
    last = pd.Timestamp(series[-1]['coletado_em'])
    since = pd.Timestamp(cheaper_before[0]['coletado_em']) if cheaper_before else pd.Timestamp(series[0]['coletado_em'])
    return dict(status='ok', preco_atual=current, minimo=min(prices), maximo=max(prices),
                faixa_tipica=[low, high], classificacao=level,
                menor_preco_do_periodo=current <= min(previous),
                dias_sem_preco_menor=int((last - since).days),
                simuladas=sum(bool(p.get('simulado')) for p in series), observacoes=len(series))


def black_friday(rows, event_day, now=None, include_products=False):
    """Compara o menor preco da Black Week ate a Cyber Monday com o preco das duas semanas
    anteriores e com o de 3 a 5 semanas antes: separa desconto real de 'maquiagem'
    (preco sobe antes e a promocao so devolve o valor antigo, alerta recorrente dos Procons)."""
    frame = prepare(rows, now)
    day = pd.Timestamp(event_day).tz_localize(BRASILIA)
    windows = dict(outubro=(day - pd.Timedelta(days=34), day - pd.Timedelta(days=20)),
                   antes=(day - pd.Timedelta(days=14), day - pd.Timedelta(days=4)),
                   evento=(day - pd.Timedelta(days=4), day + pd.Timedelta(days=4)))
    base = dict(data=str(event_day), janelas={k: [str(a.date()), str((b - pd.Timedelta(days=1)).date())]
                                              for k, (a, b) in windows.items()})
    products = []
    if not frame.empty:
        when = frame['coletado_em'].dt.tz_convert(BRASILIA)
        frame = frame.assign(janela=np.select(
            [(when >= a) & (when < b) for a, b in windows.values()], list(windows), default=''))
        frame = frame.loc[frame['janela'] != ''].assign(preco=lambda f: f['preco'].astype(float))
        refs = (frame.loc[frame['janela'] != 'evento'].groupby(['produto_id', 'janela'])['preco'].median()
                .unstack().reindex(columns=['outubro', 'antes']))
        event = frame.loc[frame['janela'] == 'evento']
        best = event.loc[event.groupby('produto_id')['preco'].idxmin()].set_index('produto_id')
        last = frame.groupby('produto_id').tail(1).set_index('produto_id')
        table = refs.join(best[['preco', 'coletado_em']], how='inner').dropna(subset=['outubro', 'antes'])
        for pid, row in table.sort_index().iterrows():
            ref_out, ref_before, price = float(row['outubro']), float(row['antes']), float(row['preco'])
            vs_before, vs_october = 1 - price / ref_before, 1 - price / ref_out
            raised = ref_before / ref_out - 1
            if raised >= 0.05 and vs_october < 0.03 and vs_before >= 0.05:
                kind = 'maquiagem'
            elif vs_october >= 0.05 and vs_before >= 0.05:
                kind = 'desconto_real'
            elif abs(vs_before) < 0.03:
                kind = 'sem_desconto'
            else:
                kind = 'variacao_pequena'
            products.append(dict(produto_id=int(pid), nome=str(last.loc[pid, 'nome']), loja=str(last.loc[pid, 'loja']),
                preco_outubro=ref_out, preco_antes=ref_before, preco_black_friday=price,
                dia_menor_preco=str(row['coletado_em'].tz_convert(BRASILIA).date()),
                desconto_vs_antes_percentual=round(vs_before * 100, 2),
                desconto_vs_outubro_percentual=round(vs_october * 100, 2),
                alta_antes_percentual=round(raised * 100, 2), classificacao=kind))
    if not products:
        return dict(base, status='dados_insuficientes', produtos_avaliados=0, mensagem=(
            'Sem histórico suficiente: cada produto precisa de preços em outubro, nas duas semanas '
            'anteriores e durante a Black Week.'))
    kinds = ('desconto_real', 'maquiagem', 'sem_desconto', 'variacao_pequena')
    count = {k: sum(p['classificacao'] == k for p in products) for k in kinds}
    real = [p['desconto_vs_outubro_percentual'] for p in products if p['classificacao'] == 'desconto_real']
    makeup = [p for p in products if p['classificacao'] == 'maquiagem']
    stores = {}
    for p in products:
        stores.setdefault(p['loja'], []).append(p)
    per_store = [dict(loja=store, produtos=len(items),
                      desconto_real_percentual=round(100 * sum(i['classificacao'] == 'desconto_real' for i in items) / len(items), 1),
                      maquiagem_percentual=round(100 * sum(i['classificacao'] == 'maquiagem' for i in items) / len(items), 1),
                      mediana_desconto_vs_outubro=round(float(np.median([i['desconto_vs_outubro_percentual'] for i in items])), 2))
                 for store, items in sorted(stores.items())]
    by_day = pd.Series([p['dia_menor_preco'] for p in products if p['desconto_vs_antes_percentual'] >= 3]).value_counts().sort_index()
    return dict(base, status='ok', produtos_avaliados=len(products), classificacoes=count,
        mediana_desconto_real_percentual=round(float(np.median(real)), 2) if real else None,
        mediana_desconto_anunciado_maquiagem_percentual=round(float(np.median(
            [p['desconto_vs_antes_percentual'] for p in makeup])), 2) if makeup else None,
        dia_do_menor_preco=[dict(dia=d, produtos=int(n)) for d, n in by_day.items()],
        lojas=per_store,
        maiores_descontos_reais=sorted([p for p in products if p['classificacao'] == 'desconto_real'],
                                       key=lambda p: p['desconto_vs_outubro_percentual'], reverse=True)[:10],
        maquiagens=sorted(makeup, key=lambda p: p['alta_antes_percentual'], reverse=True)[:10],
        **(dict(produtos=products) if include_products else {}),
        mensagem=('Desconto real: menor preço da Black Week à Cyber Monday ao menos 5% abaixo do preço '
                  'das duas semanas anteriores e do de outubro. Maquiagem: preço subiu 5% ou mais antes '
                  'e a "promoção" ficou a menos de 3% do preço de outubro.'))


def cluster_products(rows, k=3, now=None):
    if not 2 <= k <= 5:
        raise ValueError('K deve estar entre 2 e 5')
    products = statistics(rows, now)['produtos']
    eligible = [p for p in products if p['observacoes'] >= 3 and p['dias_observados'] >= 2
                and p['disponivel'] and p['atualizado']]
    minimum = max(6, 2*k)
    base = dict(k=k, produtos_elegiveis=len(eligible), minimo_produtos=minimum, features=FEATURES)
    reason = f'K-Means requer pelo menos {minimum} produtos disponíveis e recentes, cada um com 3 observações em 2 dias distintos.'
    if len(eligible) < minimum:
        return dict(base, status='dados_insuficientes', mensagem=reason, grupos=[], produtos=[])
    data = pd.DataFrame(eligible)
    data['log_preco_medio'] = np.log1p(data['preco_medio'])
    features = data[FEATURES].to_numpy(dtype=float)
    if len(np.unique(features, axis=0)) < k+1 or np.count_nonzero(np.std(features, axis=0) > 1e-10) < 2:
        return dict(base, status='dados_insuficientes', mensagem='Diversidade numérica insuficiente: são necessários k+1 vetores distintos e duas características variáveis.', grupos=[], produtos=[])
    # Import tardio: a API legada e estatisticas nao dependem do carregamento do modelo.
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    scaled = StandardScaler().fit_transform(features)
    with threadpool_limits(limits=1):
        labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(scaled)
    # Numeros dos grupos estaveis por media; nao representam qualidade ou recomendacao.
    order = sorted(set(labels), key=lambda label: float(data.loc[labels == label, 'preco_medio'].mean()))
    mapping = {label:i+1 for i,label in enumerate(order)}
    assignments = [dict(p, grupo=mapping[label]) for p,label in zip(eligible,labels)]
    groups = []
    for label in order:
        members = [p for p in assignments if p['grupo'] == mapping[label]]
        groups.append(dict(grupo=mapping[label], produtos=len(members),
            preco_medio=float(np.mean([p['preco_medio'] for p in members])),
            variacao_media_percentual=float(np.mean([p['variacao_percentual'] for p in members]))))
    return dict(base, status='ok', mensagem='Agrupamento exploratório; grupos não identificam produtos equivalentes nem preveem preços.', grupos=groups, produtos=assignments)
