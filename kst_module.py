"""Module einer einzelnen Kante: die billigste Mischung aus Modulen, die eine Last fasst (Überdeckungs-DP).

Ein Modul der Größe s kostet je Längeneinheit s^γ (`modulpreis`). `deckung` rechnet für jede Last l = 0 bis maxlast die billigste Mischung, die mindestens l
Einheiten fasst. Gleichstandsregel (für alle γ, nötig bei γ = 1 und bei γ = 0,5, wo Mischungen gleich viel kosten): erst die kleinere Kapazität, dann weniger Module der
größeren Stufen. Damit ist die Mischung je Kante bei gegebener Last festgelegt, nicht vom Löser gewählt (welche Kanten die Last bekommen, kann bei gleich teuren Optima vom Löser abhängen)."""

from dataclasses import dataclass

import kst_constants as C


def modulpreis(s: int, gamma: float) -> float:
    """Kosten eines Moduls der Größe s je Längeneinheit: s^γ."""
    return float(s) ** gamma


@dataclass(frozen=True)
class Mischung:
    kosten: float     # je Längeneinheit
    kap: int          # Kapazität der Mischung
    zahl: tuple       # Zahl der Module je Stufe, parallel zu `stufen` (aufsteigend)


def _schluessel(kosten: float, kap: int, zahl: tuple) -> tuple:
    """Vergleichsschlüssel: Kosten (auf 9 Stellen gerundet), kleinere Kapazität, dann weniger Module der größten Stufe, der zweitgrößten, ..."""
    return (round(kosten, 9), kap, tuple(reversed(zahl)))


def deckung(gamma: float, stufen: tuple, maxlast: int) -> list:
    """Liste `m[l]` (l = 0 bis maxlast): die billigste Mischung mit Kapazität >= l (Gleichstandsregel siehe Modulkopf). `stufen` aufsteigend."""
    stufen = tuple(stufen)
    if list(stufen) != sorted(set(stufen)) or stufen[0] < 1:
        raise ValueError("Stufen müssen aufsteigend, verschieden und positiv sein")
    leer = Mischung(0.0, 0, (0,) * len(stufen))
    m = [leer]
    for last in range(1, maxlast + 1):
        beste = None
        for si, s in enumerate(stufen):
            v = m[max(0, last - s)]
            zahl = tuple(z + (1 if j == si else 0) for j, z in enumerate(v.zahl))
            cand = Mischung(v.kosten + modulpreis(s, gamma), v.kap + s, zahl)
            if beste is None or _schluessel(cand.kosten, cand.kap, cand.zahl) < _schluessel(beste.kosten, beste.kap, beste.zahl):
                beste = cand
        m.append(beste)
    return m


def deckungskosten(gamma: float, stufen: tuple, maxlast: int) -> list:
    """Nur die Kosten je Längeneinheit: `g[l]` = billigste Mischung mit Kapazität >= l."""
    return [x.kosten for x in deckung(gamma, stufen, maxlast)]


def erste_last_mit_modul(gamma: float, stufen: tuple, s: int, maxlast: int = 200):
    """Kleinste Last, bei der die billigste Mischung (mit Gleichstandsregel) ein Modul der Größe s enthält; None, wenn es bis `maxlast` keine gibt."""
    si = tuple(stufen).index(s)
    for last, x in enumerate(deckung(gamma, stufen, maxlast)):
        if x.zahl[si] > 0:
            return last
    return None


def schwelle_gross(gamma: float, stufen: tuple = C.STUFEN):
    """Kleinste Last, ab der ein Modul größer als 1 in der billigsten Mischung steht (4 bei jedem γ < 1; unter γ = ln 3 ÷ ln 4 = 0,7925: 3); bei γ = 1 gibt es keine (None)."""
    kandidaten = [erste_last_mit_modul(gamma, stufen, s) for s in stufen if s > 1]
    kandidaten = [x for x in kandidaten if x is not None]
    return min(kandidaten) if kandidaten else None


def mischung_text(zahl: tuple, stufen: tuple) -> str:
    """Kurztext einer Mischung, etwa „16 + 4 + 1“ (größte Module zuerst); „–“ ohne Module."""
    teile = []
    for z, s in sorted(zip(zahl, stufen), key=lambda p: -p[1]):
        teile += [str(s)] * z
    return " + ".join(teile) if teile else "–"
