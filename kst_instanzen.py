"""Erzeuger erfundener Netze (SplitMix64, nur ganze Zahlen, auf jeder Plattform dasselbe Netz).

n Orte liegen auf dem ganzzahligen Gitter 0 bis 99. Kanten: die symmetrisierten drei nächsten Nachbarn jedes Ortes plus ein Minimalgerüst (Kruskal), damit das Netz
zusammenhängt. Die Länge einer Kante ist der auf ganze Zahlen gerundete euklidische Abstand, mindestens 1. Die Netze sind erfunden und stellen keinen echten Ort dar.

Muster der Waren (Ursprung, Ziel, Bedarf; der Bedarf ist ganzzahlig):
  gleich    K Waren mit zufälligen Paaren von Orten, Bedarf 1 bis dmax.
  dominant  K - 1 solche Waren und eine weitere Ware mit der Summe der übrigen, also mit der Hälfte des Gesamtbedarfs.
  senken    ein Ursprung und K verschiedene Senken, Bedarf 1 bis dmax (ein einziges Gut)."""

import math
from dataclasses import dataclass

import kst_constants as C
from kst_rng import SplitMix64


@dataclass(frozen=True)
class Instanz:
    n: int
    kanten: tuple      # ((i, j), ...) mit i < j, aufsteigend sortiert
    laenge: tuple      # ganze Zahlen >= 1, parallel zu `kanten`
    waren: tuple       # ((ursprung, ziel, bedarf), ...)
    punkte: tuple      # ((x, y), ...) auf dem Gitter
    muster: str
    seed: int


def ortsname(i: int) -> str:
    """Orte heißen A, B, C, ... (bis zu 26 Orte)."""
    return chr(ord("A") + i)


def gesamtbedarf(inst: Instanz) -> int:
    return sum(w[2] for w in inst.waren)


def _punkte(rng, n, gitter):
    pts = []
    while len(pts) < n:
        p = (rng.below(gitter), rng.below(gitter))
        if p not in pts:
            pts.append(p)
    return pts


def _kanten(pts, k_nn):
    """Symmetrisierte k_nn nächste Nachbarn (Gleichstand: kleinere Nummer) plus Minimalgerüst (Kruskal, Schlüssel (Abstand², i, j))."""
    n = len(pts)

    def d2(i, j):
        return (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2

    es = set()
    for i in range(n):
        for j in sorted((j for j in range(n) if j != i), key=lambda j: (d2(i, j), j))[:k_nn]:
            es.add((min(i, j), max(i, j)))
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for _, i, j in sorted((d2(i, j), i, j) for i in range(n) for j in range(i + 1, n)):
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b
            es.add((i, j))
    kanten = sorted(es)
    laenge = [max(1, int(math.sqrt(d2(i, j)) + 0.5)) for i, j in kanten]
    return tuple(kanten), tuple(laenge)


def _paar(rng, n):
    """Zufälliges Paar verschiedener Orte (Ursprung, Ziel)."""
    o = rng.below(n)
    t = rng.below(n - 1)
    if t >= o:
        t += 1
    return o, t


def _waren(rng, n, muster, k, dmax):
    waren = []
    if muster in ("gleich", "dominant"):
        k_norm = k if muster == "gleich" else k - 1
        for _ in range(k_norm):
            o, t = _paar(rng, n)
            waren.append((o, t, 1 + rng.below(dmax)))
        if muster == "dominant":
            o, t = _paar(rng, n)
            waren.append((o, t, sum(w[2] for w in waren)))
    elif muster == "senken":
        o = rng.below(n)
        andere = [v for v in range(n) if v != o]
        rng.shuffle(andere)
        for t in andere[:k]:
            waren.append((o, t, 1 + rng.below(dmax)))
    else:
        raise ValueError(f"unbekanntes Muster: {muster}")
    return tuple(waren)


def erzeuge_instanz(muster: str, seed: int, dmax: int = C.DEFAULT_DMAX, k: int = C.DEFAULT_K, n: int = C.N_KNOTEN, k_nn: int = C.K_NACHBARN, gitter: int = C.GITTER) -> Instanz:
    """Ein erfundenes Netz mit Waren; gleiche Eingaben geben dasselbe Netz. Bei `senken` darf k höchstens n - 1 sein."""
    if n < 2 or dmax < 1 or k < 1 or (muster == "senken" and k > n - 1) or (muster == "dominant" and k < 2):
        raise ValueError("ungültige Instanzgröße")
    rng = SplitMix64(seed)
    pts = _punkte(rng, n, gitter)
    kanten, laenge = _kanten(pts, k_nn)
    waren = _waren(rng, n, muster, k, dmax)
    return Instanz(n=n, kanten=kanten, laenge=laenge, waren=waren, punkte=tuple(pts), muster=muster, seed=seed)
