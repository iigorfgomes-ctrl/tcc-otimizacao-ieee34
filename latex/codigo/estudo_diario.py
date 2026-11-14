def medir():
    """Indicadores da rede na solução atual do fluxo de potência."""
    v = np.array(dss.circuit.buses_vmag_pu)
    carreg = 0.0
    for nome, nf, i_nom in LINHAS:
        dss.circuit.set_active_element("Line." + nome)
        carreg = max(carreg, max(dss.cktelement.currents_mag_ang[0:2 * nf:2]) / i_nom)
    for nome, nt, kva in TRAFOS:
        dss.circuit.set_active_element("Transformer." + nome)
        s = np.array(dss.cktelement.powers).reshape(nt, -1, 2).sum(axis=1)
        carreg = max(carreg, np.hypot(s[:, 0], s[:, 1]).max() / kva)
    return dict(perdas=dss.circuit.losses[0] / 1000, vmin=v.min(), vmax=v.max(),
                subtensao=np.maximum(0, V_MIN - v).sum(), sobretensao=np.maximum(0, v - V_MAX).sum(), carreg=carreg,
                p_sub=-dss.circuit.total_power[0], convergiu=bool(dss.solution.converged))


def ajustar_taps(taps):
    for trafo, wdg, tap in taps:
        dss.transformers.name = trafo; dss.transformers.wdg = wdg; dss.transformers.tap = tap


def ler_taps():
    taps = []
    for trafo, wdg, _ in TAPS_BASE:
        dss.transformers.name = trafo; dss.transformers.wdg = wdg
        taps.append((trafo, wdg, dss.transformers.tap))
    return taps


def simular_dia(barras, kwp, tans, cen, horas=HORAS, taps0=None):
    """Simula as horas em sequência no cenário cen; devolve um DataFrame com os indicadores por hora."""
    carga, fv = CENARIOS[cen]
    ajustar_taps(TAPS_BASE if taps0 is None else taps0)
    linhas = []
    for h in horas:
        dss.text(f"set loadmult={carga[h]:.4f}")
        for i, (b, k, t) in enumerate(zip(barras, kwp, tans), 1):
            p = k * fv[h]
            dss.text(f"edit generator.GD{i} bus1={b}.1.2.3 kv={CANDIDATAS[b]:.4f} kw={p:.3f} kvar={p * t:.3f}")
        dss.solution.solve()
        linhas.append({"hora": h, "p_fv": sum(k * fv[h] for k in kwp), **medir()})
    dss.text("set loadmult=1")                  # as funções das seções 8 e 9 assumem carga nominal
    return pd.DataFrame(linhas).set_index("hora")


def avaliar_dia(barras, kwp, tans):
    """Energia perdida no dia típico + penalidades (horas com sol, cenários típico e crítico)."""
    e_perdas, pen_v, pen_c, conv = E_NOITE["típico"], 0.0, 0.0, True
    vmax = 0.0
    for cen in CENARIOS:
        d = simular_dia(barras, kwp, tans, cen, horas=HORAS_SOL, taps0=TAPS_6H[cen])
        b = BASE_DIA[cen].loc[HORAS_SOL]
        if cen == "típico":
            e_perdas += d.perdas.sum()
        pen_v += (np.maximum(0, d.sobretensao - b.sobretensao) + np.maximum(0, d.subtensao - b.subtensao)).sum()
        pen_c += np.maximum(0, d.carreg - np.maximum(1, b.carreg)).sum()
        conv &= bool(d.convergiu.all())
        vmax = max(vmax, d.vmax.max())
    excesso = max(0.0, sum(kwp) - P_CARGA)
    f = e_perdas + PESO_V10 * pen_v + PESO_C * pen_c + PESO_P * excesso + (0 if conv else PESO_NC)
    return dict(f=f, perdas=e_perdas, vmax=vmax, convergiu=conv)


def avaliar_x10(x):
    ch = decodificar9(x)                        # mesma codificação da seção 9 (barras, kWp, Q/P)
    if ch not in CACHE10:
        CACHE10[ch] = avaliar_dia(*ch)
    return CACHE10[ch]["f"]
