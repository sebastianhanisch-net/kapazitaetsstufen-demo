"""Kennzahlen eines Entwurfs und Vergleichsgrößen (Zähler und Nenner stehen in jedem Docstring).

Linie-Regel: Ersparnis = 1 − Neu ÷ Alt, Aufschlag = Alt ÷ Neu − 1, gepaart je Instanz. „Alt“ der Ersparnis ist der Entwurf mit nur Einheitsmodulen (C(nur 1)).
Installierte Kante = Kante mit mindestens einem Modul. Last = längengewichteter Fluss bei kleinster Last."""

import kst_constants as C


def ersparnis(c_stufen: float, c_nur1: float) -> float:
    """1 − C(Stufen) ÷ C(nur 1): Anteil, den die Stufen gegenüber dem Entwurf mit lauter Einheitsmodulen sparen (gleiche Instanz, gleicher Preis der Stufe 1)."""
    return 0.0 if c_nur1 == 0 else 1.0 - c_stufen / c_nur1


def aufschlag(c_heuristik: float, c_opt: float) -> float:
    """C(Heuristik) ÷ C(Optimum) − 1: wie viel teurer die Kürzeste-Wege-Heuristik als das beste bekannte Optimum ist (Nenner: das Optimum)."""
    return 0.0 if c_opt == 0 else c_heuristik / c_opt - 1.0


def geholte_ersparnis(c_nur1: float, c_heuristik: float, c_opt: float):
    """(C(nur 1) − C(Heuristik)) ÷ (C(nur 1) − C(Optimum)): welcher Anteil der möglichen Ersparnis die Heuristik holt; None, wenn es nichts zu sparen gibt."""
    moeglich = c_nur1 - c_opt
    return None if moeglich <= C.TOL * max(1.0, c_nur1) else (c_nur1 - c_heuristik) / moeglich


def obergrenze(gamma: float, stufen: tuple) -> float:
    """1 − s_max^(γ−1): mehr kann kein Entwurf sparen (bei stetigen Modulzahlen kostet jede Einheit mindestens s_max^(γ−1) je Längeneinheit)."""
    return 1.0 - float(max(stufen)) ** (gamma - 1.0)


def lp_schranke(gamma: float, stufen: tuple, c_nur1: float) -> float:
    """LP-Schranke = s_max^(γ−1) · C(nur 1): Wert des Modells mit stetigen Modulzahlen (Formel, kein Löser)."""
    return float(max(stufen)) ** (gamma - 1.0) * c_nur1


def installierte_kanten(y) -> frozenset:
    """Indizes der Kanten mit mindestens einem Modul."""
    return frozenset(e for e, row in enumerate(y) if any(z > 0 for z in row))


def kantenmenge(y_a, y_b) -> tuple:
    """(|A ∩ B|, |A ∪ B|) der installierten Kanten zweier Entwürfe."""
    a, b = installierte_kanten(y_a), installierte_kanten(y_b)
    return len(a & b), len(a | b)


def groesstes_modul(y, stufen) -> int:
    """Größe des größten verwendeten Moduls (0 ohne Module)."""
    return max([s for row in y for z, s in zip(row, stufen) if z > 0] or [0])


def hat_grosses_modul(y, stufen) -> bool:
    """Steht irgendwo ein Modul der Größe >= 4?"""
    return groesstes_modul(y, stufen) >= 4


def gewichtete_last(inst, last) -> float:
    """Σ Länge · Last über alle Kanten (längengewichtete Gesamtlast)."""
    return sum(inst.laenge[e] * last[e] for e in range(len(last)))


def gewichtete_kapazitaet(inst, kap) -> float:
    """Σ Länge · Kapazität über alle Kanten."""
    return sum(inst.laenge[e] * kap[e] for e in range(len(kap)))


def last_verhaeltnis(inst, last_entwurf, last_sp) -> float:
    """Gesamtlast des Entwurfs ÷ Gesamtlast der kürzesten Wege (mindestens 1: kürzere Wege gibt es nicht). Über 1 heißt: der Entwurf nimmt Umwege."""
    return gewichtete_last(inst, last_entwurf) / gewichtete_last(inst, last_sp)


def kapazitaet_je_last(inst, kap, last) -> float:
    """Σ Länge · Kapazität ÷ Σ Länge · Last: über 1 steht Kapazität ohne Last."""
    return gewichtete_kapazitaet(inst, kap) / gewichtete_last(inst, last)
