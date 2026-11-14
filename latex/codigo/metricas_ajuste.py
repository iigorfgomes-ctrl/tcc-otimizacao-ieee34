def rodar(alg, params, problema="fp", sem0=SEMENTES_AJUSTE, execucoes=None, max_av=None):
    """Executa (ou carrega do disco) as execuções de um algoritmo com uma configuração."""
    execucoes, max_av = execucoes or EXEC9, max_av or MAX_AV9
    p = {**PADRAO9[alg], **params}
    rot = "_".join(f"{k}={p[k]:g}" for k in sorted(p))
    arq = PASTA_9 / f"{problema}_{alg}_{rot}_{execucoes}x{max_av}_s{sem0}.npz"
    if arq.exists():
        z = np.load(arq, allow_pickle=True)
        return dict(hist=z["hist"], sols=z["sols"], tempos=z["tempos"])
    func, dim, decod = PROBLEMAS[problema]
    if len(CACHE9) + len(CACHE) > 200_000:      # limita a memória do cache (cada entrada ~0,5 kB)
        CACHE9.clear(); CACHE.clear()
    hist, sols, tempos = np.zeros((execucoes, max_av)), np.empty(execucoes, dtype=object), np.zeros(execucoes)
    for r in range(execucoes):
        rng = np.random.default_rng(sem0 + r)
        ev = Avaliador(max_av, func=func, dim=dim)
        t0 = time.perf_counter()
        FUNC9[alg](ev, rng, **p)
        tempos[r] = time.perf_counter() - t0
        hist[r], sols[r] = ev.historico(), decod(ev.x_melhor)
    np.savez(arq, hist=hist, sols=sols, tempos=tempos)
    return dict(hist=hist, sols=sols, tempos=tempos)


def metricas(hist, fref):
    """Precisão, confiabilidade e velocidade de um conjunto de execuções (hist: execuções x avaliações)."""
    gap = 100 * (hist[:, -1] - fref) / fref
    m = {"desvio mediano [%]": np.median(gap), "desvio p90 [%]": np.percentile(gap, 90)}
    for tol, rot in ((0.01, "1 %"), (0.001, "0,1 %")):
        hit = hist <= fref * (1 + tol) + 1e-9
        ok = hit[:, -1]
        gasto = np.where(ok, hit.argmax(1) + 1, hist.shape[1])
        m[f"sucesso {rot} [%]"] = 100 * ok.mean()
        m[f"ERT {rot}"] = gasto.sum() / ok.sum() if ok.any() else np.inf
    return m


def chave_ajuste(m):
    """Critério de escolha: menor ERT a 1 %, desempate pelo desvio mediano."""
    return (m["ERT 1 %"], m["desvio mediano [%]"])
