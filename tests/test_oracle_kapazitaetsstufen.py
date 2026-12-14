"""Orakel-Test kapazitaetsstufen-demo: das MILP und die Kennzahlen gegen anderen Rechenweg.

Orakel 1: Aufzählung aller Kapazitätsvektoren mit Schnittbedingung (kleine Netze mit einem einzigen Gut, Zufallsnetze aus SplitMix64).
Orakel 2: CP-SAT (OR-Tools) mit ganzzahligen Flüssen je Ware und auf ganze Zahlen gerundeten Kosten als zweiter Löser (importorskip).
Orakel 3: die Formeln LP = s_max^(γ−1) · C(nur 1), Ersparnis <= Obergrenze, Stufen <= jede Einzelstufe, Kosten monoton in γ, Heuristik >= Optimum (Eigenschaften).
Der große Lauf (über 200 Zufallsinstanzen) lief im Scratch-Ordner und steht nicht im Repo; hier die kleine, schnelle Fassung."""

import pytest

import kst_instanzen as I
import kst_kennzahlen as KZ
import kst_modell as MO
import kst_pruefer as PR
import kst_wege as W
from conftest import aufzaehlung_optimum
from kst_rng import SplitMix64

S3 = (1, 4, 16)


def kleines_netz(seed: int):
    """Erfundenes Netz mit 5 Orten, 5 bis 6 Strecken (Baum plus ein oder zwei Zusatzstrecken), zwei bis drei Waren zu einem einzigen Ziel, Gesamtbedarf höchstens 8."""
    rng = SplitMix64(seed)
    kanten = set()
    for v in range(1, 5):
        u = rng.below(v)
        kanten.add((u, v))
    ziel_kanten = 5 + rng.below(2)
    while len(kanten) < ziel_kanten:
        a, b = rng.below(5), rng.below(5)
        if a != b:
            kanten.add((min(a, b), max(a, b)))
    kanten = tuple(sorted(kanten))
    laenge = tuple(1 + rng.below(4) for _ in kanten)
    ziel = rng.below(5)
    quellen = [v for v in range(5) if v != ziel]
    rng.shuffle(quellen)
    waren = tuple((o, ziel, 1 + rng.below(3)) for o in quellen[: 2 + rng.below(2)])
    return I.Instanz(n=5, kanten=kanten, laenge=laenge, waren=waren, punkte=tuple((10 * v, 5 * v) for v in range(5)), muster="klein", seed=seed)


def test_milp_gleich_aufzaehlung_auf_zufallsnetzen():
    """Orakel 1: 16 Zufallsnetze mit höchstens 6 Strecken, je zwei Exponenten und zwei Stufenmengen."""
    n = 0
    for seed in range(1, 17):
        inst = kleines_netz(seed)
        assert I.gesamtbedarf(inst) <= 9 and len(inst.kanten) <= 6
        for g, stufen in ((0.6, S3), (0.9, (1, 4)), (0.5, S3), (0.99, (1, 4, 16))):
            if (seed + int(g * 100)) % 2:
                continue
            assert MO.loese(inst, g, stufen).wert == pytest.approx(aufzaehlung_optimum(inst, g, stufen), abs=1e-6), (seed, g, stufen)
            n += 1
    assert n >= 20


def _cpsat_optimum(inst, gamma, stufen):
    """Zweiter Löser: CP-SAT, Flüsse je Ware ganzzahlig (bei einem Ursprung gibt es immer einen ganzzahligen Fluss), Kosten · 10^6 auf ganze Zahlen gerundet."""
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    E, K, D = len(inst.kanten), len(inst.waren), sum(w[2] for w in inst.waren)
    y = [[m.NewIntVar(0, -(-D // s), f"y{e}_{s}") for s in stufen] for e in range(E)]
    f = [[[m.NewIntVar(0, D, f"f{k}_{e}_{d}") for d in (0, 1)] for e in range(E)] for k in range(K)]
    for k, (o, t, d) in enumerate(inst.waren):
        for v in range(inst.n):
            ab = sum(f[k][e][0] for e, (i, j) in enumerate(inst.kanten) if i == v) + sum(f[k][e][1] for e, (i, j) in enumerate(inst.kanten) if j == v)
            zu = sum(f[k][e][1] for e, (i, j) in enumerate(inst.kanten) if i == v) + sum(f[k][e][0] for e, (i, j) in enumerate(inst.kanten) if j == v)
            m.Add(ab - zu == (d if v == o else -d if v == t else 0))
    for e in range(E):
        m.Add(sum(f[k][e][d] for k in range(K) for d in (0, 1)) <= sum(s * y[e][si] for si, s in enumerate(stufen)))
    m.Minimize(sum(round(1e6 * inst.laenge[e] * float(s) ** gamma) * y[e][si] for e in range(E) for si, s in enumerate(stufen)))
    sol = cp_model.CpSolver()
    sol.parameters.num_workers = 1
    sol.parameters.max_time_in_seconds = 30
    assert sol.Solve(m) == cp_model.OPTIMAL
    return sol.ObjectiveValue() / 1e6


def test_milp_gleich_cpsat_auf_senken_netzen():
    """Orakel 2: HiGHS gegen CP-SAT auf vier Netzen (ein Ursprung, mehrere Senken); die Kosten stimmen bis auf die Rundung der CP-SAT-Kosten."""
    pytest.importorskip("ortools")
    for seed, g in ((1, 0.6), (2, 0.9), (3, 0.5), (4, 0.8)):
        inst = I.erzeuge_instanz("senken", seed, n=6, k=3, dmax=5)
        assert MO.loese(inst, g).wert == pytest.approx(_cpsat_optimum(inst, g, S3), abs=1e-4), (seed, g)


def test_entwurf_kostet_so_viel_wie_die_loesung_und_ist_zulaessig():
    """Gleichstandsregel und Prüfer: der Entwurf mit festgelegter Struktur hat dieselben Kosten wie die Lösung des Modells (auch bei γ = 1 und 0,5 mit Gleichständen)."""
    for seed in range(1, 7):
        inst = I.erzeuge_instanz("gleich", seed, n=6, k=4, dmax=7)
        for g in (1.0, 0.999, 0.7925, 0.6, 0.5):
            lo = MO.loese(inst, g)
            e = MO.entwurf(inst, lo)
            assert lo.status == "optimal" and e.kosten == pytest.approx(lo.wert, rel=1e-9)
            assert PR.pruefe_entwurf(inst, e.y, g, S3) == pytest.approx(lo.wert, rel=1e-9)
            assert all(e.last[i] <= e.kap[i] + 1e-6 for i in range(len(e.kap)))


def test_formeln_und_eigenschaften_auf_zufallsnetzen():
    """Orakel 3 auf 12 Netzen: LP = s_max^(γ−1) · C(nur 1); Ersparnis <= Obergrenze; Stufen <= jede Einzelstufe; Heuristik >= Optimum; γ = 1 gibt Ersparnis 0."""
    for seed in range(1, 13):
        muster = ("gleich", "dominant", "senken")[seed % 3]
        inst = I.erzeuge_instanz(muster, seed, n=6, k=4, dmax=6)
        c1 = W.kosten_nur1(inst)
        for g in (0.9, 0.6):
            lp = MO.loese(inst, g, S3, ganzzahlig=False).wert
            assert lp == pytest.approx(16 ** (g - 1) * c1, rel=1e-7)
            lo = MO.loese(inst, g)
            assert KZ.ersparnis(lo.wert, c1) <= KZ.obergrenze(g, S3) + 1e-9 and lo.wert >= lp - 1e-7
            for einzeln in ((1,), (4,), (16,)):
                assert lo.wert <= MO.loese(inst, g, einzeln).wert + 1e-7
            assert W.sp_heuristik(inst, g, S3)[0] >= lo.wert - 1e-7
        assert KZ.ersparnis(MO.loese(inst, 1.0).wert, c1) == pytest.approx(0.0, abs=1e-12)


def test_kosten_fallen_mit_gamma():
    for seed in (1, 2, 3):
        inst = I.erzeuge_instanz("gleich", seed, n=6, k=4, dmax=7)
        werte = [MO.loese(inst, g).wert for g in (1.0, 0.999, 0.9, 0.8, 0.6, 0.5)]
        assert all(a >= b - 1e-9 for a, b in zip(werte, werte[1:])) and werte[0] > werte[-1] and werte[0] == pytest.approx(W.kosten_nur1(inst))


def test_mehr_stufen_sind_nie_teurer():
    """Eine Obermenge der Stufen kostet nie mehr (jede Lösung der kleineren Menge ist auch eine der größeren)."""
    for seed in (1, 2, 3, 4):
        inst = I.erzeuge_instanz("gleich", seed, n=6, k=5, dmax=9)
        w = {s: MO.loese(inst, 0.8, s).wert for s in ((1, 4), (1, 4, 16), (1, 2, 4, 8, 16), (1, 4, 16, 64))}
        assert w[(1, 4, 16)] <= w[(1, 4)] + 1e-7 and w[(1, 2, 4, 8, 16)] <= w[(1, 4, 16)] + 1e-7 and w[(1, 4, 16, 64)] <= w[(1, 4, 16)] + 1e-7
