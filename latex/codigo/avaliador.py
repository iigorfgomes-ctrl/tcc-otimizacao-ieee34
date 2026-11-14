import time

N_GD = 2                                  # número de GDs (trifásicas, fp unitário)
V_MIN, V_MAX = 0.95, 1.05 + 1e-3          # mesma tolerância da seção 7: os reguladores já deixam a saída em 1,05 pu
PESO_V, PESO_P, PESO_C, PESO_NC = 1e4, 10.0, 1e3, 1e5   # penalidades: tensão, penetração, carregamento, não convergência

resolver(dss)

# Carga total e barras trifásicas candidatas (as mesmas da seção 7)
P_CARGA = 0.0
dss.loads.first()
for _ in range(dss.loads.count):
    P_CARGA += dss.loads.kw
    dss.loads.next()

CANDIDATAS = {}                           # barra -> kV linha-linha
for b in dss.circuit.buses_names:
    dss.circuit.set_active_bus(b)
    if {1, 2, 3} <= set(dss.bus.nodes) and b.lower() != "sourcebus":
        CANDIDATAS[b] = dss.bus.kv_base * np.sqrt(3)
BARRAS = list(CANDIDATAS)
NB, D = len(BARRAS), 2 * N_GD             # D = dimensão do problema (barra e potência de cada GD)

# Elementos verificados no carregamento: (nome, fases, corrente nominal) e (nome, terminais, kVA)
LINHAS = []
dss.lines.first()
for _ in range(dss.lines.count):
    LINHAS.append((dss.lines.name, dss.lines.phases, dss.lines.norm_amps))
    dss.lines.next()
TRAFOS = []
for nome in dss.transformers.names:
    dss.transformers.name = nome
    dss.circuit.set_active_element("Transformer." + nome)
    TRAFOS.append((nome, dss.cktelement.num_terminals, dss.transformers.kva))

CACHE = {}


def preparar_circuito():
    """Recompila o circuito, cria as GDs (com 0 kW) e guarda os taps dos reguladores no caso base.
    Chame de novo se outra seção recompilar o circuito (resolver/simular apagam as GDs)."""
    global TAPS_BASE
    resolver(dss)
    for i in range(1, N_GD + 1):
        dss.text(f"new generator.GD{i} bus1=800.1.2.3 phases=3 kv=24.9 kw=0 pf=1")
    dss.solution.solve()
    TAPS_BASE = []
    dss.regcontrols.first()
    for _ in range(dss.regcontrols.count):
        trafo, wdg = dss.regcontrols.transformer, dss.regcontrols.winding
        dss.transformers.name = trafo
        dss.transformers.wdg = wdg
        TAPS_BASE.append((trafo, wdg, dss.transformers.tap))
        dss.regcontrols.next()
    CACHE.clear()


def avaliar_gd(barras, kws, tans=None):
    """Coloca as GDs nas barras com as potências dadas (kW), resolve o fluxo e devolve f e os indicadores.
    tans: Q/P de cada GD (seção 9; None = fp unitário, como nesta seção). Q > 0 fornece e Q < 0 absorve reativo."""
    tans = (0.0,) * len(kws) if tans is None else tans
    for i, (b, kw, tg) in enumerate(zip(barras, kws, tans), 1):
        dss.text(f"edit generator.GD{i} bus1={b}.1.2.3 kv={CANDIDATAS[b]:.4f} kw={kw:.0f} kvar={kw * tg:.2f}")
    for trafo, wdg, tap in TAPS_BASE:     # reguladores sempre partem da mesma posição -> resultado determinístico
        dss.transformers.name = trafo
        dss.transformers.wdg = wdg
        dss.transformers.tap = tap
    dss.solution.solve()

    v = np.array(dss.circuit.buses_vmag_pu)
    perdas = dss.circuit.losses[0] / 1000
    carreg = 0.0
    for nome, nf, i_nom in LINHAS:
        dss.circuit.set_active_element("Line." + nome)
        carreg = max(carreg, max(dss.cktelement.currents_mag_ang[0:2 * nf:2]) / i_nom)
    for nome, nt, kva in TRAFOS:
        dss.circuit.set_active_element("Transformer." + nome)
        s = np.array(dss.cktelement.powers).reshape(nt, -1, 2).sum(axis=1)   # (P, Q) total por terminal
        carreg = max(carreg, np.hypot(s[:, 0], s[:, 1]).max() / kva)

    viol_v = np.maximum(0, V_MIN - v).sum() + np.maximum(0, v - V_MAX).sum()
    excesso = max(0.0, sum(kws) - P_CARGA)
    conv = bool(dss.solution.converged)
    f = perdas + PESO_V * viol_v + PESO_P * excesso + PESO_C * max(0.0, carreg - 1) + (0 if conv else PESO_NC)
    return dict(f=f, perdas=perdas, vmin=v.min(), vmax=v.max(), carreg=100 * carreg, convergiu=conv)


def chave(idx, kws):
    """(índices das barras, potências) -> (barras, potências em passos de 1 kW), com as GDs em ordem.
    Trocar GD1 e GD2 dá a mesma rede, então as duas ordens viram a mesma chave do cache."""
    par = sorted(zip((int(i) for i in idx), np.round(np.asarray(kws, float))))
    return tuple(BARRAS[i] for i, _ in par), tuple(float(k) for _, k in par)


def avaliar_cache(ch):
    if ch not in CACHE:
        CACHE[ch] = avaliar_gd(*ch)
    return CACHE[ch]


def decodificar(x):
    """x em [0,1]^D -> chave (barras, potências em kW)."""
    x = np.clip(x, 0.0, 1.0)
    return chave(np.minimum((x[:N_GD] * NB).astype(int), NB - 1), x[N_GD:] * P_CARGA)


def avaliar_x(x):
    return avaliar_cache(decodificar(x))["f"]


class Avaliador:
    """Conta as avaliações (orçamento), registra o melhor valor após cada avaliação e guarda a melhor solução.
    func e dim permitem usar outra função objetivo (seção 9); o padrão é o problema desta seção."""
    def __init__(self, max_av, func=None, dim=None):
        self.max_av, self.n, self.melhor, self.x_melhor = max_av, 0, np.inf, None
        self.func = avaliar_x if func is None else func
        self.D = D if dim is None else dim
        self.hist = np.empty(max_av)

    def __call__(self, X):
        X = np.atleast_2d(X)
        f = np.array([self.func(x) for x in X])
        m = min(len(f), self.max_av - self.n)
        if m > 0:
            self.hist[self.n:self.n + m] = np.minimum.accumulate(np.concatenate(([self.melhor], f[:m])))[1:]
            i = int(np.argmin(f[:m]))
            if f[i] < self.melhor:
                self.melhor, self.x_melhor = f[i], X[i].copy()
        self.n += len(f)
        return f

    def historico(self):
        if self.n < self.max_av:
            self.hist[self.n:] = self.melhor
        return self.hist


# ---- Extensão para fator de potência variável (Estudo 2) ----
FP_MIN = 0.90                                   # NBR 16149: fp ajustável de 0,90 fornecendo a 0,90 absorvendo
TAN_MAX = float(np.tan(np.arccos(FP_MIN)))      # |Q/P| máximo = 0,484
D9 = 3 * N_GD                                   # barra, potência e Q/P de cada GD
CACHE9 = {}


def chave9(idx, kws, tans):
    """Chave canônica: GDs em ordem, potência em passos de 1 kW e Q/P em passos de 0,001."""
    trio = sorted(zip((int(i) for i in idx), np.round(np.asarray(kws, float)), np.round(np.asarray(tans, float), 3)))
    return (tuple(BARRAS[i] for i, _, _ in trio), tuple(float(k) for _, k, _ in trio),
            tuple(float(t) + 0.0 for _, _, t in trio))


def avaliar_cache9(ch):
    if ch not in CACHE9:
        CACHE9[ch] = avaliar_gd(*ch)
    return CACHE9[ch]


def decodificar9(x):
    """x em [0,1]^6 -> chave (barras, potências em kW, Q/P)."""
    x = np.clip(x, 0.0, 1.0)
    return chave9(np.minimum((x[:N_GD] * NB).astype(int), NB - 1), x[N_GD:2 * N_GD] * P_CARGA,
                  (2 * x[2 * N_GD:] - 1) * TAN_MAX)


def avaliar_x9(x):
    return avaliar_cache9(decodificar9(x))["f"]
