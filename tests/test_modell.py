"""Modell und Entwurf am Handbeispiel (Handwerte von Hand nachgerechnet) und an Einzelkanten; Statuspfade des Lösers; Gleichstandsregel."""

import math

import pytest

import kst_modell as MO
import kst_pruefer as PR
import kst_wege as W
from conftest import aufzaehlung_optimum, einzel_kante

S3 = (1, 4, 16)


def test_handbeispiel_gamma_0_5_alle_handwerte(hand):
    """γ = 0,5: Modulpreise 1, 2, 4 je Längeneinheit. Optimum 4 + 4 + 6 + 12 + 8 = 34 mit den Kapazitäten 4, 4, 5, 16, 16, 0."""
    lo = MO.loese(hand, 0.5)
    assert lo.status == "optimal" and lo.wert == pytest.approx(34.0, abs=1e-6)
    e = MO.entwurf(hand, lo)
    assert e.kap == (4, 4, 5, 16, 16, 0)
    assert e.y == ((0, 1, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (0, 0, 1), (0, 0, 0))
    assert 2 * 2 + 2 * 2 + 2 * (2 + 1) + 3 * 4 + 2 * 4 == 34                           # Handrechnung
    assert e.kosten == pytest.approx(34.0)
    assert W.kosten_nur1(hand) == 3 * 6 + 4 * 7 + 5 * 7 == 81                             # nur Einheitsmodule: Weg 0→5 direkt (6), die anderen über den Stamm (7)
    assert W.sp_heuristik(hand, 0.5, S3)[0] == pytest.approx(42.0)                       # 6 · 2 + 2 · 2 + 2 · 3 + 3 · 4 + 2 · 4
    assert 6 * 2 + 2 * 2 + 2 * 3 + 3 * 4 + 2 * 4 == 42
    assert PR.pruefe_entwurf(hand, e.y, 0.5, S3) == pytest.approx(34.0)


def test_handbeispiel_einzelstufen_und_gammareihe(hand):
    assert MO.loese(hand, 0.5, (4,)).wert == pytest.approx(46.0, abs=1e-6)               # 4 + 4 + 8 + 18 + 12
    assert MO.loese(hand, 0.5, (16,)).wert == pytest.approx(44.0, abs=1e-6)              # 8 + 8 + 8 + 12 + 8
    assert MO.loese(hand, 0.5, (1,)).wert == pytest.approx(81.0, abs=1e-6)
    reihe = {1.0: 81.0, 0.999: 80.9224, 0.9: 73.644, 0.8: 64.6287, 0.6: 42.1745, 0.5: 34.0}
    for g, soll in reihe.items():
        assert MO.loese(hand, g).wert == pytest.approx(soll, abs=6e-5), g
    assert 1 - 34.0 / 81.0 == pytest.approx(0.580247, abs=1e-6)                          # Ersparnis 58,02 %


def test_handbeispiel_gegen_aufzaehlung_aller_kapazitaetsvektoren(hand):
    """Orakel: Aufzählung aller Kapazitätsvektoren mit Schnittbedingung (anderer Rechenweg als das MILP)."""
    for g, stufen in ((0.5, S3), (0.6, S3), (0.9, S3), (0.5, (4,)), (0.5, (16,)), (0.8, (1, 4))):
        assert MO.loese(hand, g, stufen).wert == pytest.approx(aufzaehlung_optimum(hand, g, stufen), abs=1e-6), (g, stufen)


def test_lp_schranke_ist_eine_formel(hand):
    """Mit stetigen Modulzahlen kostet jede Einheit mindestens s_max^(γ−1) je Längeneinheit: LP = s_max^(γ−1) · C(nur 1) = 0,25 · 81 = 20,25 bei γ = 0,5."""
    assert MO.loese(hand, 0.5, S3, ganzzahlig=False).wert == pytest.approx(20.25, abs=1e-6)
    for g in (0.9, 0.6, 0.55):
        assert MO.loese(hand, g, S3, ganzzahlig=False).wert == pytest.approx(16 ** (g - 1) * 81, abs=1e-6)


def test_struktur_bei_gamma_0_6_ist_eindeutig_und_gleich_wie_bei_0_5(hand):
    e = MO.entwurf(hand, MO.loese(hand, 0.6))
    assert e.kap == (4, 4, 5, 16, 16, 0) and e.kosten == pytest.approx(42.1745, abs=1e-4)
    assert sum(e.last) < sum(e.kap)                                                      # Kapazität ohne Last: 4er und 16er sind größer als die Last 3, 4, 5, 12, 12


def test_eine_kante_gegen_aufzaehlung():
    """Eine Kante (Länge 1,5, Bedarf 10, γ = 0,6): ein 16er, 1,5 · 16^0,6 = 7,917047; zehn Einheitsmodule kosten 15; zwei 4er und zwei Einheiten teurer."""
    inst = einzel_kante(1.5, 10)
    lo = MO.loese(inst, 0.6)
    assert lo.y == ((0, 0, 1),) and lo.wert == pytest.approx(1.5 * 16 ** 0.6) and lo.wert == pytest.approx(7.917047, abs=5e-7)
    assert 1.5 * 10 == 15.0 and 1.5 * (2 + 2 * 4 ** 0.6) > lo.wert
    for laenge in (1, 2, 3):
        for bedarf in (1, 3, 4, 5, 8, 9, 13, 16, 20):
            for g in (0.5, 0.6, 0.8, 0.9, 0.999):
                best = min(laenge * (a + b * 4 ** g + c * 16 ** g) for a in range(bedarf + 1) for b in range(bedarf // 4 + 2) for c in range(bedarf // 16 + 2) if a + 4 * b + 16 * c >= bedarf)
                assert MO.loese(einzel_kante(laenge, bedarf), g).wert == pytest.approx(best, abs=1e-6), (laenge, bedarf, g)


def test_last_3_bei_gamma_0_9_kein_4er_bei_0_6_ein_4er():
    """Gegenprobe zu „keine Rabattschwelle“: bei Last 3 steht bei γ = 0,9 kein Modul 4 im Optimum, bei γ = 0,6 eines (Grenze γ = ln 3 ÷ ln 4 = 0,7925)."""
    inst = einzel_kante(2, 3)
    assert MO.entwurf(inst, MO.loese(inst, 0.9)).y == ((3, 0, 0),)
    assert MO.entwurf(inst, MO.loese(inst, 0.6)).y == ((0, 1, 0),)
    assert math.log(3) / math.log(4) == pytest.approx(0.7925, abs=1e-4)


def test_gamma_1_kein_modul_groesser_als_1_und_ersparnis_null(hand):
    """Gleichstandsregel: bei γ = 1 kostet ein 4er so viel wie vier Einheiten; der Entwurf nimmt die Einheiten."""
    e = MO.entwurf(hand, MO.loese(hand, 1.0))
    assert all(row[1] == 0 and row[2] == 0 for row in e.y) and e.kosten == pytest.approx(81.0)


def test_ohne_waren_ist_alles_leer():
    inst = einzel_kante(2, 3)
    leer = type(inst)(n=2, kanten=inst.kanten, laenge=inst.laenge, waren=(), punkte=inst.punkte, muster="hand", seed=0)
    lo = MO.loese(leer, 0.8)
    assert lo.status == "optimal" and lo.wert == 0.0 and lo.y == ((0, 0, 0),)


def test_bedarf_1_je_ware_nur_einheitsmodule(hand):
    inst = type(hand)(n=6, kanten=hand.kanten, laenge=hand.laenge, waren=((0, 5, 1),), punkte=hand.punkte, muster="hand", seed=0)
    lo = MO.loese(inst, 0.5)
    assert lo.wert == pytest.approx(6.0) and sum(sum(r) for r in lo.y) == 1             # Direktstrecke 6 gegen 7 über den Stamm, ein Einheitsmodul


def _fake_milp(status, x=None, fun=0.0):
    class R:
        pass

    def milp(*a, **k):
        r = R()
        r.status, r.x, r.fun = status, x, fun
        return r
    return milp


def test_statuspfade_zeitgrenze_ohne_und_mit_loesung(hand, monkeypatch):
    """Zeitgrenze mit und ohne Lösung, unzulässig: eigener Status, nie „optimal“ (DEMO-PLAYBOOK §1d)."""
    import numpy as np

    echt = MO.loese(hand, 0.5)
    monkeypatch.setattr("scipy.optimize.milp", _fake_milp(1, None))
    assert MO.loese(hand, 0.5).status == "keine_loesung"
    monkeypatch.setattr("scipy.optimize.milp", _fake_milp(2, None))
    lo = MO.loese(hand, 0.5)
    assert lo.status == "unzulaessig" and math.isnan(lo.wert) and lo.y == ()
    c, A, lo_, hi_, integer, ub = MO.baue_modell(hand, 0.5, S3)
    x = np.zeros(len(c))
    x[:len(hand.kanten) * 3] = np.array(echt.y).ravel()
    monkeypatch.setattr("scipy.optimize.milp", _fake_milp(1, x, 99.0))
    lim = MO.loese(hand, 0.5)
    assert lim.status == "zeitgrenze" and lim.wert == 99.0 and lim.y == echt.y


def test_kleinste_last_und_zu_kleine_kapazitaet(hand):
    assert MO.kleinste_last(hand, [0, 4, 5, 9, 9, 3]) == pytest.approx((0, 4, 5, 9, 9, 3))     # Ware 0 muss direkt (Weg 0→5)
    assert MO.kleinste_last(hand, [4, 4, 5, 16, 11, 0]) is None                               # 11 auf e4 reicht für den Bedarf 12 nicht


def test_groessen_des_modells(hand):
    """Drei Ursprünge (0, 1, 2) und sechs Orte: 18 Gleichungen der Flusserhaltung, dazu je Kante eine Kapazitätszeile; ganzzahlig sind nur die 6 · 3 Modulzahlen."""
    c, A, lo, hi, integer, ub = MO.baue_modell(hand, 0.5, S3)
    assert A.shape == (6 * 3 + len(hand.kanten), 6 * 3 + 2 * 6 * 3) and int(integer.sum()) == len(hand.kanten) * 3
    assert (lo[:18] == hi[:18]).all() and (hi[18:] == 0).all() and (lo[18:] == -float("inf")).all()
    assert [round(x, 9) for x in c[:3]] == [2.0, 4.0, 8.0]                                 # Kante e0 (Länge 2): Module 1, 4, 16 kosten 2 · (1, 2, 4)
