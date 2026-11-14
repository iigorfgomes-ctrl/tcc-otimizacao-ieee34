from math import gamma, pi, sin

# Cada algoritmo recebe ev (Avaliador: ev(X) devolve f para cada linha de X) e rng (gerador aleatório).
# As variáveis estão em [0, 1]^D; D vem da célula 8.1.

def rand_search(ev, rng, N=30):
    while ev.n + N <= ev.max_av:
        ev(rng.random((N, D)))


def pso(ev, rng, N=30):
    X = rng.random((N, D)); V = np.zeros((N, D))
    F = ev(X); pb, pf = X.copy(), F.copy(); g = pb[pf.argmin()].copy()
    T = (ev.max_av - N) // N; t = 0
    while ev.n + N <= ev.max_av:
        w = 0.9 - 0.5 * t / max(T - 1, 1); t += 1
        r1, r2 = rng.random((2, N, D))
        V = np.clip(w * V + 2.0 * r1 * (pb - X) + 2.0 * r2 * (g - X), -0.25, 0.25)
        X = np.clip(X + V, 0, 1)
        F = ev(X)
        imp = F < pf
        pb[imp], pf[imp] = X[imp], F[imp]
        g = pb[pf.argmin()].copy()


def ga(ev, rng, N=30, pc=0.9, pm=1 / D, sigma=0.1, nel=2, alpha=0.3):
    X = rng.random((N, D)); F = ev(X)
    m = N - nel
    while ev.n + m <= ev.max_av:
        o = np.argsort(F)
        elite, elitef = X[o[:nel]].copy(), F[o[:nel]].copy()

        def tour():
            idx = rng.integers(0, N, (m, 3))
            return X[idx[np.arange(m), F[idx].argmin(1)]]
        P1, P2 = tour(), tour()
        lo, hi = np.minimum(P1, P2), np.maximum(P1, P2); d = hi - lo
        child = rng.uniform(lo - alpha * d, hi + alpha * d)          # BLX-alpha
        child = np.where(rng.random((m, 1)) < pc, child, P1)
        child = child + (rng.random((m, D)) < pm) * rng.normal(0, sigma, (m, D))
        child = np.clip(child, 0, 1)
        Fc = ev(child)
        X, F = np.vstack([elite, child]), np.concatenate([elitef, Fc])


def de(ev, rng, N=30, Fm=0.5, CR=0.9):
    X = rng.random((N, D)); F = ev(X)
    ar = np.arange(N)
    while ev.n + N <= ev.max_av:
        idx = np.array([rng.choice(np.delete(ar, i), 3, replace=False) for i in range(N)])
        mutant = np.clip(X[idx[:, 0]] + Fm * (X[idx[:, 1]] - X[idx[:, 2]]), 0, 1)
        cross = rng.random((N, D)) < CR
        cross[ar, rng.integers(0, D, N)] = True
        U = np.where(cross, mutant, X)
        Fu = ev(U)
        imp = Fu <= F
        X[imp], F[imp] = U[imp], Fu[imp]


def gwo(ev, rng, N=30):
    X = rng.random((N, D)); F = ev(X)
    T = (ev.max_av - N) // N; t = 0
    while ev.n + N <= ev.max_av:
        a = 2 - 2 * t / T; t += 1
        leaders = X[np.argsort(F)[:3]].copy()
        Xn = np.zeros_like(X)
        for L in leaders:
            A = 2 * a * rng.random((N, D)) - a
            C = 2 * rng.random((N, D))
            Xn += L - A * np.abs(C * L - X)
        X = np.clip(Xn / 3, 0, 1)
        F = ev(X)


def woa(ev, rng, N=30, b=1.0):
    X = rng.random((N, D)); F = ev(X)
    T = (ev.max_av - N) // N; t = 0
    while ev.n + N <= ev.max_av:
        a = 2 - 2 * t / T; a2 = -1 - t / T; t += 1
        best = ev.x_melhor
        A = 2 * a * rng.random((N, 1)) - a
        C = 2 * rng.random((N, 1))
        p = rng.random((N, 1))
        l = (a2 - 1) * rng.random((N, 1)) + 1
        Xr = X[rng.integers(0, N, N)]
        enc = np.where(np.abs(A) < 1, best - A * np.abs(C * best - X), Xr - A * np.abs(C * Xr - X))
        spiral = np.abs(best - X) * np.exp(b * l) * np.cos(2 * pi * l) + best
        X = np.clip(np.where(p < 0.5, enc, spiral), 0, 1)
        F = ev(X)


def abc(ev, rng, SN=15, limit=30):
    X = rng.random((SN, D)); F = ev(X); trial = np.zeros(SN, int)

    def neighbor(src):
        m = len(src)
        k = rng.integers(0, SN - 1, m); k = k + (k >= src)
        j = rng.integers(0, D, m)
        V = X[src].copy()
        V[np.arange(m), j] += rng.uniform(-1, 1, m) * (X[src, j] - X[k, j])
        return np.clip(V, 0, 1)

    while ev.n + 2 * SN + 1 <= ev.max_av:
        idx = np.arange(SN)
        V = neighbor(idx); Fv = ev(V)                       # abelhas empregadas
        imp = Fv < F
        X[imp], F[imp] = V[imp], Fv[imp]
        trial[imp] = 0; trial[~imp] += 1
        fit = (F.max() - F) + 1e-9; p = fit / fit.sum()     # roleta com fitness normalizado
        src = rng.choice(SN, SN, p=p)
        V = neighbor(src); Fv = ev(V)                       # abelhas observadoras
        for s in range(SN):
            i = src[s]
            if Fv[s] < F[i]:
                X[i], F[i], trial[i] = V[s], Fv[s], 0
            else:
                trial[i] += 1
        j = trial.argmax()                                   # abelha exploradora (scout)
        if trial[j] > limit:
            X[j] = rng.random(D); F[j] = ev(X[j])[0]; trial[j] = 0


def csa(ev, rng, n=15, pa=0.25, alpha=0.1, beta=1.5):
    X = rng.random((n, D)); F = ev(X)
    sig = (gamma(1 + beta) * sin(pi * beta / 2) / (gamma((1 + beta) / 2) * beta * 2 ** ((beta - 1) / 2))) ** (1 / beta)
    while ev.n + 2 * n <= ev.max_av:
        best = X[F.argmin()]
        step = rng.normal(0, sig, (n, D)) / np.abs(rng.normal(0, 1, (n, D))) ** (1 / beta)   # Lévy (Mantegna)
        Xn = np.clip(X + alpha * step * (X - best) + 0.01 * step, 0, 1)
        Fn = ev(Xn); imp = Fn < F
        X[imp], F[imp] = Xn[imp], Fn[imp]
        mask = rng.random((n, D)) < pa                       # abandono de ninhos
        Xn = np.clip(X + rng.random((n, 1)) * (X[rng.permutation(n)] - X[rng.permutation(n)]) * mask, 0, 1)
        Fn = ev(Xn); imp = Fn < F
        X[imp], F[imp] = Xn[imp], Fn[imp]


def tlbo(ev, rng, N=15):
    X = rng.random((N, D)); F = ev(X)
    ar = np.arange(N)
    while ev.n + 2 * N <= ev.max_av:
        teacher, mean = X[F.argmin()], X.mean(0)             # fase do professor
        TF = rng.integers(1, 3, (N, 1))
        Xn = np.clip(X + rng.random((N, D)) * (teacher - TF * mean), 0, 1)
        Fn = ev(Xn); imp = Fn < F
        X[imp], F[imp] = Xn[imp], Fn[imp]
        part = rng.integers(0, N - 1, N); part = part + (part >= ar)   # fase do aprendiz
        r = rng.random((N, D)); better = (F < F[part])[:, None]
        Xn = np.clip(np.where(better, X + r * (X - X[part]), X + r * (X[part] - X)), 0, 1)
        Fn = ev(Xn); imp = Fn < F
        X[imp], F[imp] = Xn[imp], Fn[imp]
