"""Gemeinsame Fixtures: das Handbeispiel (von Hand nachrechenbar, DEMO-PLAYBOOK §1b) und Hilfen für die Orakel-Aufzählung."""

import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kst_instanzen import Instanz  # noqa: E402


def handbeispiel() -> Instanz:
    """Sechs erfundene Orte 0 bis 5. Strecken: e0 (0,3) Länge 2, e1 (1,3) 2, e2 (2,3) 2, Stamm e3 (3,4) 3, e4 (4,5) 2, Direktstrecke e5 (0,5) 6.
    Waren 0→5: 3, 1→5: 4, 2→5: 5 (Gesamtbedarf 12). Stufen 1, 4, 16; bei γ = 0,5 kosten die Module je Längeneinheit 1, 2, 4."""
    return Instanz(n=6, kanten=((0, 3), (1, 3), (2, 3), (3, 4), (4, 5), (0, 5)), laenge=(2, 2, 2, 3, 2, 6), waren=((0, 5, 3), (1, 5, 4), (2, 5, 5)),
                   punkte=((10, 10), (10, 50), (10, 90), (50, 50), (80, 50), (80, 10)), muster="hand", seed=0)


@pytest.fixture
def hand():
    return handbeispiel()


def einzel_kante(laenge: float, bedarf: int) -> Instanz:
    """Zwei Orte, eine Strecke, eine Ware: der Fall, den die Aufzählung der Modulzahlen vollständig überprüft."""
    return Instanz(n=2, kanten=((0, 1),), laenge=(laenge,), waren=((0, 1, bedarf),), punkte=((0, 0), (10, 0)), muster="hand", seed=0)


def aufzaehlung_optimum(inst: Instanz, gamma: float, stufen: tuple, plateau: bool = True) -> float:
    """Orakel: Aufzählung aller Kapazitätsvektoren (je Kante 0 bis Gesamtbedarf), Kosten = Σ Länge · f(Kapazität) mit f = billigste Mischung (eigene Aufzählung der Modulzahlen),
    zulässig nach der Schnittbedingung (alle Waren haben dasselbe Ziel: ein einziges Gut, Max-Flow-Min-Cut). Der erste zulässige Vektor in der Reihenfolge der Kosten ist das Optimum.
    `plateau`: je Kante nur die Kapazitäten, nach denen die Kosten steigen (mehr Kapazität zum selben Preis schadet nie; spart Zeit, ändert das Optimum nicht)."""
    D = sum(w[2] for w in inst.waren)
    ziele = {w[1] for w in inst.waren}
    assert len(ziele) == 1, "die Schnittbedingung gilt nur für ein einziges Gut (gleiches Ziel)"
    f = [0.0]
    for c in range(1, D + 1):
        best = math.inf
        for zahl in itertools.product(*[range(math.ceil(D / s) + 1) for s in stufen]):
            if sum(z * s for z, s in zip(zahl, stufen)) >= c:
                best = min(best, sum(z * float(s) ** gamma for z, s in zip(zahl, stufen)))
        f.append(best)
    erlaubt = [c for c in range(D + 1) if (not plateau) or c == D or f[c] < f[c + 1] - 1e-12]
    b = [0] * inst.n
    for o, t, d in inst.waren:
        b[o] += d
        b[t] -= d
    schnitte = []
    for S in range(1, 2 ** (inst.n - 1)):
        bs = abs(sum(b[v] for v in range(inst.n) if (S >> v) & 1))
        if bs > 0:
            kreuz = [e for e, (i, j) in enumerate(inst.kanten) if ((S >> i) & 1) != ((S >> j) & 1)]
            schnitte.append((kreuz, bs))
    m = len(inst.kanten)
    erl = np.array(erlaubt, dtype=np.int64)
    kos = np.array([f[c] for c in erlaubt])
    idx = np.indices((len(erl),) * m).reshape(m, -1)
    kap = erl[idx]
    kosten = sum(inst.laenge[e] * kos[idx[e]] for e in range(m))
    gut = np.ones(kosten.shape[0], bool)
    for kreuz, bs in schnitte:
        gut &= kap[kreuz].sum(0) >= bs
    return float(kosten[gut].min())
