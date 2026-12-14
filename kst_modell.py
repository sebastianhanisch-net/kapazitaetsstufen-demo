"""Das Modell als gemischt-ganzzahliges Programm (scipy.optimize.milp, HiGHS) und der Entwurf zu seiner Lösung.

Variablen: y[e, s] ganzzahlige Zahl der Module der Größe s auf der Kante e; je Ursprung o und Kante e ein Fluss in jeder der beiden Richtungen (stetig, teilbar).
Nebenbedingungen: Flusserhaltung je Ursprung und Ort (Waren mit gleichem Ursprung sind zusammengefasst; das ist exakt, weil sich ein Fluss mit mehreren Senken in Flüsse je Senke
zerlegen lässt); Kapazität je Kante: Fluss in beide Richtungen zusammen höchstens Σ s · y[e, s]. Ziel: Σ Länge · s^γ · y[e, s].

Die Modulzahlen eines Optimums sind bei Gleichständen (γ = 1, γ = 0,5) Wahl des Lösers. `entwurf` macht daraus den Entwurf mit festgelegter (deterministischer) Struktur: kleinste Last bei den
installierten Kapazitäten (Fluss mit kleinster Gesamtlänge), dazu je Kante die billigste Mischung für diese Last mit der Gleichstandsregel aus `kst_module`.
Die Kosten sind eindeutig; bei gleich teuren Optima hängt die Kantenwahl vom Löser ab."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import math
import time
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp

import kst_constants as C
import kst_module as MOD


@dataclass(frozen=True)
class Loesung:
    status: str        # "optimal" (bewiesen), "zeitgrenze" (Lösung, nicht bewiesen), "keine_loesung" (Zeitgrenze ohne Lösung), "unzulaessig"
    wert: float        # Zielwert (bei "zeitgrenze": obere Schranke), sonst nan
    y: tuple           # y[e] = Modulzahlen je Stufe (leer ohne Lösung)
    zeit: float        # Sekunden Rechenzeit des Lösers
    stufen: tuple
    gamma: float


@dataclass(frozen=True)
class Entwurf:
    y: tuple           # Modulzahlen je Kante und Stufe
    kap: tuple         # Kapazität je Kante
    last: tuple        # kleinste Last je Kante bei diesen Kapazitäten (Fluss mit kleinster Gesamtlänge)
    kosten: float      # Modulkosten des Entwurfs
    kosten_loeser: float


def _ursprungs_bedarf(inst):
    """{ursprung: {ziel: bedarf}} (Waren mit gleichem Ursprung und Ziel addiert)."""
    dem = {}
    for o, t, d in inst.waren:
        dem.setdefault(o, {})
        dem[o][t] = dem[o].get(t, 0) + d
    return dem


def _fluss_index(oi, e, m, richtung):
    return (oi * m + e) * 2 + richtung


def add_flusserhaltung(inst, nmod, ursprunge, dem, zeilen):
    """Je Ursprung und Ort: Zufluss minus Abfluss = Angebot (am Ursprung die Summe, an einer Senke minus ihr Bedarf, sonst 0)."""
    m = len(inst.kanten)
    r = zeilen["r"]
    for oi, o in enumerate(ursprunge):
        aus = sum(dem[o].values())
        for v in range(inst.n):
            for e, (i, j) in enumerate(inst.kanten):
                kf = nmod + _fluss_index(oi, e, m, 0)
                kb = nmod + _fluss_index(oi, e, m, 1)
                if i == v:
                    zeilen["z"] += [r, r]; zeilen["s"] += [kf, kb]; zeilen["w"] += [1.0, -1.0]
                if j == v:
                    zeilen["z"] += [r, r]; zeilen["s"] += [kf, kb]; zeilen["w"] += [-1.0, 1.0]
            rhs = float(aus) if v == o else -float(dem[o].get(v, 0))
            zeilen["lo"].append(rhs); zeilen["hi"].append(rhs)
            r += 1
    zeilen["r"] = r


def add_kapazitaet(inst, stufen, nmod, ursprunge, zeilen):
    """Je Kante: Fluss in beide Richtungen aller Ursprünge zusammen <= Σ s · y[e, s]."""
    m = len(inst.kanten)
    S = len(stufen)
    r = zeilen["r"]
    for e in range(m):
        for oi in range(len(ursprunge)):
            for d in (0, 1):
                zeilen["z"].append(r); zeilen["s"].append(nmod + _fluss_index(oi, e, m, d)); zeilen["w"].append(1.0)
        for si, s in enumerate(stufen):
            zeilen["z"].append(r); zeilen["s"].append(e * S + si); zeilen["w"].append(-float(s))
        zeilen["lo"].append(-np.inf); zeilen["hi"].append(0.0)
        r += 1
    zeilen["r"] = r


def add_ziel(inst, gamma, stufen, nvar):
    """Zielfunktion Σ Länge · s^γ · y[e, s] (die Flüsse kosten nichts)."""
    c = np.zeros(nvar)
    S = len(stufen)
    for e in range(len(inst.kanten)):
        for si, s in enumerate(stufen):
            c[e * S + si] = inst.laenge[e] * MOD.modulpreis(s, gamma)
    return c


def baue_modell(inst, gamma, stufen):
    """Setzt die Familien der Nebenbedingungen zusammen; Rückgabe (c, A, lo, hi, integer, ub)."""
    m, S = len(inst.kanten), len(stufen)
    dem = _ursprungs_bedarf(inst)
    ursprunge = sorted(dem)
    nmod = m * S
    nvar = nmod + 2 * m * len(ursprunge)
    total = sum(w[2] for w in inst.waren)
    zeilen = {"r": 0, "z": [], "s": [], "w": [], "lo": [], "hi": []}
    add_flusserhaltung(inst, nmod, ursprunge, dem, zeilen)
    add_kapazitaet(inst, stufen, nmod, ursprunge, zeilen)
    A = sp.coo_matrix((zeilen["w"], (zeilen["z"], zeilen["s"])), shape=(zeilen["r"], nvar)).tocsr()
    integer = np.zeros(nvar)
    integer[:nmod] = 1
    ub = np.full(nvar, np.inf)
    for e in range(m):
        for si, s in enumerate(stufen):
            ub[e * S + si] = math.ceil(total / s)
    return add_ziel(inst, gamma, stufen, nvar), A, np.array(zeilen["lo"]), np.array(zeilen["hi"]), integer, ub


def loese(inst, gamma: float, stufen: tuple = C.STUFEN, zeitgrenze: float = C.ZEITGRENZE, ganzzahlig: bool = True) -> Loesung:
    """Löst das Modell mit HiGHS (`mip_rel_gap = 0`, ein Faden). Nur `status == "optimal"` heißt bewiesen. Ohne Bedarf: leerer Entwurf, Wert 0."""
    from scipy.optimize import Bounds, LinearConstraint, milp

    stufen = tuple(stufen)
    m, S = len(inst.kanten), len(stufen)
    if not inst.waren:
        return Loesung("optimal", 0.0, tuple((0,) * S for _ in range(m)), 0.0, stufen, gamma)
    c, A, lo, hi, integer, ub = baue_modell(inst, gamma, stufen)
    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=integer if ganzzahlig else np.zeros_like(integer),
               bounds=Bounds(np.zeros(len(c)), ub), options={"mip_rel_gap": 0.0, "time_limit": float(zeitgrenze), "presolve": True})
    dt = time.perf_counter() - t0
    if res.status == 2:
        return Loesung("unzulaessig", float("nan"), (), dt, stufen, gamma)
    if res.x is None:
        return Loesung("keine_loesung", float("nan"), (), dt, stufen, gamma)
    y = np.rint(res.x[:m * S]).astype(int).reshape(m, S) if ganzzahlig else res.x[:m * S].reshape(m, S)
    status = "optimal" if res.status == 0 else "zeitgrenze"
    return Loesung(status, float(res.fun), tuple(tuple(int(v) for v in row) for row in y), dt, stufen, gamma)


def kleinste_last(inst, kap) -> tuple:
    """Last je Kante bei den Kapazitäten `kap`: ein Fluss mit kleinster Gesamtlänge (Σ Länge · Fluss), der alle Waren befördert (ein Fluss je Ursprung).
    Rückgabe die Last je Kante (beide Richtungen zusammen); None, wenn die Kapazitäten nicht reichen."""
    from scipy.optimize import linprog

    m = len(inst.kanten)
    dem = _ursprungs_bedarf(inst)
    ursprunge = sorted(dem)
    if not ursprunge:
        return tuple(0.0 for _ in range(m))
    nvar = 2 * m * len(ursprunge)
    zeilen = {"r": 0, "z": [], "s": [], "w": [], "lo": [], "hi": []}
    add_flusserhaltung(inst, 0, ursprunge, dem, zeilen)
    n_eq = zeilen["r"]
    A_eq = sp.coo_matrix((zeilen["w"], (zeilen["z"], zeilen["s"])), shape=(n_eq, nvar)).tocsr()
    b_eq = np.array(zeilen["lo"])
    z, s, w = [], [], []
    for e in range(m):
        for oi in range(len(ursprunge)):
            for d in (0, 1):
                z.append(e); s.append(_fluss_index(oi, e, m, d)); w.append(1.0)
    A_ub = sp.coo_matrix((w, (z, s)), shape=(m, nvar)).tocsr()
    c = np.zeros(nvar)
    for oi in range(len(ursprunge)):
        for e in range(m):
            for d in (0, 1):
                c[_fluss_index(oi, e, m, d)] = inst.laenge[e]
    r = linprog(c, A_ub=A_ub, b_ub=np.array(kap, float), A_eq=A_eq, b_eq=b_eq, bounds=(0, None), method="highs")
    if r.status != 0:
        return None
    last = [float(sum(r.x[_fluss_index(oi, e, m, d)] for oi in range(len(ursprunge)) for d in (0, 1))) for e in range(m)]
    return tuple(last)


def entwurf(inst, loesung: Loesung) -> Entwurf:
    """Entwurf mit festgelegter Modulstruktur zu einer Lösung des Modells (Beschreibung siehe Modulkopf). Die Kosten ändern sich dabei nicht (bis auf Rundung)."""
    stufen, gamma = loesung.stufen, loesung.gamma
    m = len(inst.kanten)
    kap_roh = [sum(loesung.y[e][si] * s for si, s in enumerate(stufen)) for e in range(m)]
    last = kleinste_last(inst, kap_roh)
    if last is None:
        raise ValueError("die Kapazitäten der Lösung reichen nicht")
    last_int = [int(round(x)) if abs(x - round(x)) < 1e-6 else math.ceil(x - 1e-9) for x in last]
    mix = MOD.deckung(gamma, stufen, max(last_int + [0]))
    y = tuple(mix[l].zahl for l in last_int)
    kap = tuple(mix[l].kap for l in last_int)
    kosten = sum(inst.laenge[e] * mix[last_int[e]].kosten for e in range(m))
    return Entwurf(y=y, kap=kap, last=tuple(last), kosten=kosten, kosten_loeser=loesung.wert)
