"""Kürzeste Wege, Prüfer (Fluss je Ware) und Kennzahlen: Mini-Instanz von Hand, networkx und Schnittbedingung als Orakel."""

import pytest

import kst_constants as C
import kst_instanzen as I
import kst_kennzahlen as KZ
import kst_modell as MO
import kst_pruefer as PR
import kst_wege as W

S3 = (1, 4, 16)


# ----------------------------------------------------------------------------------------------- Wege
def test_handbeispiel_kuerzeste_wege(hand):
    assert W.kuerzester_weg(hand, 0, 5) == [5]                         # Direktstrecke 6 gegen 2 + 3 + 2 = 7 über den Stamm
    assert W.kuerzester_weg(hand, 1, 5) == [1, 3, 4] and W.kuerzester_weg(hand, 2, 5) == [2, 3, 4]
    assert W.lasten_kuerzeste_wege(hand) == [0, 4, 5, 9, 9, 3]


def test_gleichstand_der_wege_weniger_kanten_dann_kleinerer_vorgaenger():
    """Zwei gleich lange Wege von A nach C: direkt (Länge 4, eine Kante) gegen über B (2 + 2, zwei Kanten): der mit weniger Kanten gewinnt."""
    inst = I.Instanz(n=3, kanten=((0, 1), (1, 2), (0, 2)), laenge=(2, 2, 4), waren=((0, 2, 1),), punkte=((0, 0), (5, 0), (10, 0)), muster="hand", seed=0)
    assert W.kuerzester_weg(inst, 0, 2) == [2]


def test_abstaende_gegen_networkx_und_nur1_gegen_milp():
    nx = pytest.importorskip("networkx")
    for muster in C.MUSTER:
        for seed in range(1, 9):
            inst = I.erzeuge_instanz(muster, seed, dmax=6, k=5)
            g = nx.Graph()
            for (i, j), l in zip(inst.kanten, inst.laenge):
                g.add_edge(i, j, weight=l)
            erwartet = sum(d * nx.shortest_path_length(g, o, t, weight="weight") for o, t, d in inst.waren)
            assert W.kosten_nur1(inst) == erwartet
            weg_laengen = [sum(inst.laenge[e] for e in w) for w in W.kuerzeste_wege(inst)]
            assert weg_laengen == [nx.shortest_path_length(g, o, t, weight="weight") for o, t, _ in inst.waren]
    inst = I.erzeuge_instanz("gleich", 3, dmax=4, k=4)
    assert MO.loese(inst, 0.6, (1,)).wert == pytest.approx(W.kosten_nur1(inst))   # nur Einheitsmodule: das MILP kostet genau Σ Bedarf · Abstand


def test_heuristik_ist_zulaessig_und_nie_billiger_als_das_optimum():
    for muster, seed in (("gleich", 1), ("gleich", 2), ("dominant", 3), ("senken", 4), ("senken", 5)):
        inst = I.erzeuge_instanz(muster, seed, dmax=6, k=5)
        for g in (0.9, 0.6):
            c_sp, y, last = W.sp_heuristik(inst, g, S3)
            assert PR.pruefe_entwurf(inst, y, g, S3) == pytest.approx(c_sp)       # zulässig, die Kosten stimmen
            lo = MO.loese(inst, g)
            assert lo.status == "optimal" and c_sp >= lo.wert - 1e-9


def test_heuristik_am_handbeispiel(hand):
    c, y, last = W.sp_heuristik(hand, 0.5, S3)
    assert c == pytest.approx(42.0) and last == [0, 4, 5, 9, 9, 3]
    assert y[3] == (0, 0, 1) and y[5] == (0, 1, 0) and y[0] == (0, 0, 0)          # Stamm ein 16er, Direktstrecke ein 4er, e0 leer
    assert KZ.aufschlag(42.0, 34.0) == pytest.approx(8 / 34)


# ----------------------------------------------------------------------------------------------- Prüfer
def test_pruefer_handbeispiel(hand):
    assert PR.kapazitaeten(((0, 1, 0), (1, 0, 1)), S3) == [4, 17]
    assert PR.ist_zulaessig(hand, [4, 4, 5, 16, 16, 0]) and not PR.ist_zulaessig(hand, [4, 4, 5, 16, 11, 0])      # Kapazität 11 bei Bedarf 12
    assert PR.ist_zulaessig(hand, [0, 4, 5, 9, 9, 3]) and not PR.ist_zulaessig(hand, [0, 4, 5, 9, 8, 3])
    y = ((0, 1, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (0, 0, 1), (0, 0, 0))
    assert PR.pruefe_entwurf(hand, y, 0.5, S3) == pytest.approx(34.0)
    assert PR.pruefe_entwurf(hand, ((0, 1, 0),) * 6, 0.5, S3) is None             # nur Kapazität 4 je Kante: der Stamm reicht für den Bedarf 12 nicht


def test_pruefer_gegen_schnittbedingung_auf_zufallsvektoren(hand):
    """Ein Gut (alle Waren zum selben Ziel): zulässig genau dann, wenn jeder Schnitt mindestens den Netto-Bedarf seiner Seite hat (Max-Flow-Min-Cut)."""
    from kst_rng import SplitMix64
    rng = SplitMix64(11)
    b = [0] * hand.n
    for o, t, d in hand.waren:
        b[o] += d
        b[t] -= d
    schnitte = []
    for S in range(1, 2 ** (hand.n - 1)):
        bs = abs(sum(b[v] for v in range(hand.n) if (S >> v) & 1))
        if bs:
            schnitte.append(([e for e, (i, j) in enumerate(hand.kanten) if ((S >> i) & 1) != ((S >> j) & 1)], bs))
    n_zul = 0
    for _ in range(60):
        kap = [rng.below(15) for _ in range(6)]
        schnitt_ok = all(sum(kap[e] for e in kreuz) >= bs for kreuz, bs in schnitte)
        assert PR.ist_zulaessig(hand, kap) == schnitt_ok, kap
        n_zul += schnitt_ok
    assert 0 < n_zul < 60                                                        # beide Fälle kommen vor


def test_pruefer_ohne_waren_ist_zulaessig(hand):
    leer = I.Instanz(n=hand.n, kanten=hand.kanten, laenge=hand.laenge, waren=(), punkte=hand.punkte, muster="hand", seed=0)
    assert PR.ist_zulaessig(leer, [0] * 6)


# ----------------------------------------------------------------------------------------------- Kennzahlen
def test_formeln_der_kennzahlen():
    assert KZ.ersparnis(34.0, 81.0) == pytest.approx(0.580247, abs=1e-6)          # Ersparnis = 1 − Neu ÷ Alt
    assert KZ.aufschlag(42.0, 34.0) == pytest.approx(0.235294, abs=1e-6)          # Aufschlag = Alt ÷ Neu − 1
    assert KZ.geholte_ersparnis(81.0, 42.0, 34.0) == pytest.approx((81 - 42) / (81 - 34))
    assert KZ.geholte_ersparnis(81.0, 81.0, 81.0) is None                         # nichts zu sparen: kein Anteil
    assert KZ.obergrenze(0.8, S3) == pytest.approx(1 - 16 ** -0.2)
    assert KZ.obergrenze(0.5, S3) == pytest.approx(0.75) and KZ.obergrenze(1.0, S3) == 0.0
    assert KZ.lp_schranke(0.5, S3, 81.0) == pytest.approx(20.25)
    assert KZ.ersparnis(0.0, 0.0) == 0.0 and KZ.aufschlag(0.0, 0.0) == 0.0


def test_kantenmengen_und_module():
    ya = ((0, 1, 0), (0, 0, 0), (1, 0, 0))
    yb = ((0, 0, 1), (1, 0, 0), (0, 0, 0))
    assert KZ.installierte_kanten(ya) == frozenset({0, 2}) and KZ.kantenmenge(ya, yb) == (1, 3)
    assert KZ.groesstes_modul(ya, S3) == 4 and KZ.groesstes_modul(yb, S3) == 16 and KZ.groesstes_modul(((0, 0, 0),), S3) == 0
    assert KZ.hat_grosses_modul(ya, S3) and not KZ.hat_grosses_modul(((3, 0, 0),), S3)


def test_last_und_kapazitaet_am_handbeispiel(hand):
    e = MO.entwurf(hand, MO.loese(hand, 0.5))
    sp = W.lasten_kuerzeste_wege(hand)
    assert KZ.gewichtete_last(hand, sp) == 81 == W.kosten_nur1(hand)
    assert KZ.last_verhaeltnis(hand, e.last, sp) == pytest.approx((2 * 3 + 2 * 4 + 2 * 5 + 3 * 12 + 2 * 12) / 81)      # 84 ÷ 81
    assert KZ.kapazitaet_je_last(hand, e.kap, e.last) == pytest.approx((2 * 4 + 2 * 4 + 2 * 5 + 3 * 16 + 2 * 16) / 84)  # 106 ÷ 84
    assert KZ.last_verhaeltnis(hand, e.last, sp) >= 1.0
