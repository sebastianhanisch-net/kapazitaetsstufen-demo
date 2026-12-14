"""Unabhängiger Prüfer: rechnet den Wert eines Entwurfs aus den Modulzahlen neu, mit einer anderen Formulierung als das Modell.

Das Modell fasst die Waren mit gleichem Ursprung zusammen; der Prüfer hat einen Fluss je Ware (dichte Matrizen, `linprog`) und prüft damit, ob die Kapazitäten alle Waren
befördern können. Der Wert ist die Summe der Modulkosten aus den Modulzahlen. Ein Optimum gilt in dieser Demo erst, wenn der Löser es bewiesen und dieser Prüfer es bestätigt hat."""

import numpy as np

import kst_module as MOD


def kapazitaeten(y, stufen) -> list:
    """Kapazität je Kante aus den Modulzahlen."""
    return [sum(int(z) * s for z, s in zip(row, stufen)) for row in y]


def modulkosten(inst, y, gamma: float, stufen) -> float:
    """Σ Länge · s^γ · Modulzahl über alle Kanten und Stufen."""
    return sum(inst.laenge[e] * int(z) * MOD.modulpreis(s, gamma) for e, row in enumerate(y) for z, s in zip(row, stufen))


def ist_zulaessig(inst, kap) -> bool:
    """Reichen die Kapazitäten, damit jede Ware ihren Bedarf vom Ursprung zum Ziel befördern kann (gemeinsam, teilbar)? Ein LP mit einem Fluss je Ware."""
    from scipy.optimize import linprog

    n, kanten, waren = inst.n, inst.kanten, inst.waren
    m, k = len(kanten), len(waren)
    if not waren:
        return True
    nv = k * m * 2
    a_eq = np.zeros((k * n, nv))
    b_eq = np.zeros(k * n)
    for w, (o, t, d) in enumerate(waren):
        for e, (i, j) in enumerate(kanten):
            kf, kb = (w * m + e) * 2, (w * m + e) * 2 + 1
            a_eq[w * n + i, kf] += 1; a_eq[w * n + i, kb] -= 1
            a_eq[w * n + j, kf] -= 1; a_eq[w * n + j, kb] += 1
        b_eq[w * n + o] += d
        b_eq[w * n + t] -= d
    a_ub = np.zeros((m, nv))
    for e in range(m):
        for w in range(k):
            a_ub[e, (w * m + e) * 2] = 1
            a_ub[e, (w * m + e) * 2 + 1] = 1
    r = linprog(np.zeros(nv), A_ub=a_ub, b_ub=np.array(kap, float), A_eq=a_eq, b_eq=b_eq, bounds=(0, None), method="highs")
    return r.status == 0


def pruefe_entwurf(inst, y, gamma: float, stufen):
    """Wert des Entwurfs (Modulkosten), wenn die Kapazitäten alle Waren befördern können, sonst None."""
    kap = kapazitaeten(y, stufen)
    if not ist_zulaessig(inst, kap):
        return None
    return modulkosten(inst, y, gamma, stufen)
