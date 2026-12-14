"""Module einer Kante: Handwerte (von Hand nachgerechnet), Aufzählung aller Mischungen als Orakel, Schwellen, Gleichstandsregel."""

import itertools
import math

import pytest

import kst_module as MOD

S3 = (1, 4, 16)


def _alle_mischungen(gamma, stufen, last):
    """Orakel: Aufzählung aller Modulzahlen (0 bis ceil(last / s) je Stufe) mit Kapazität >= last; Schlüssel wie die Gleichstandsregel der Demo
    (Kosten auf 9 Stellen, kleinere Kapazität, weniger Module der größeren Stufen). Rückgabe die kleinste (Schlüssel, Zahlen)."""
    best = None
    for zahl in itertools.product(*[range(math.ceil(max(last, 1) / s) + 1) for s in stufen]):
        kap = sum(z * s for z, s in zip(zahl, stufen))
        if kap < last:
            continue
        kosten = sum(z * float(s) ** gamma for z, s in zip(zahl, stufen))
        schluessel = (round(kosten, 9), kap, tuple(reversed(zahl)))
        if best is None or schluessel < best[0]:
            best = (schluessel, zahl)
    return best


def test_handwerte_gamma_0_6():
    m = MOD.deckung(0.6, S3, 40)
    assert m[3].zahl == (0, 1, 0) and m[3].kosten == pytest.approx(4 ** 0.6)            # 4^0,6 = 2,297 < 3: ein 4er statt drei Einheiten
    assert m[8].zahl == (0, 2, 0) and m[8].kosten == pytest.approx(2 * 4 ** 0.6)        # 4,595 < 16^0,6 = 5,278
    assert m[9].zahl == (0, 0, 1) and m[9].kosten == pytest.approx(16 ** 0.6)           # 2 · 4^0,6 + 1 = 5,595 > 5,278
    assert m[0].zahl == (0, 0, 0) and m[0].kosten == 0.0 and m[0].kap == 0
    assert m[1].zahl == (1, 0, 0) and m[2].zahl == (2, 0, 0)                            # 2 < 4^0,6: zwei Einheiten billiger als ein 4er


def test_handwerte_gamma_0_9_und_1():
    m = MOD.deckung(0.9, S3, 20)
    assert m[3].zahl == (3, 0, 0) and m[4].zahl == (0, 1, 0)                            # 4^0,9 = 3,48: das 4er gewinnt erst ab Last 4
    g1 = MOD.deckung(1.0, S3, 40)
    assert all(x.zahl[1] == 0 and x.zahl[2] == 0 and x.kosten == l for l, x in enumerate(g1))   # bei γ = 1 gewinnt bei Gleichstand die kleinere Stufe


def test_gleichstand_bei_gamma_0_5():
    """4^0,5 = 2 = 2 · 1^0,5 und 16^0,5 = 4 = 2 · 4^0,5: gleiche Kosten, dann gilt die kleinere Kapazität, dann weniger große Module."""
    m = MOD.deckung(0.5, S3, 40)
    assert m[2].zahl == (2, 0, 0) and m[2].kap == 2                                     # zwei Einheiten (Kapazität 2) vor einem 4er (Kapazität 4)
    assert m[3].zahl == (0, 1, 0) and m[4].zahl == (0, 1, 0)
    assert m[8].zahl == (0, 2, 0) and m[8].kap == 8                                     # zwei 4er (Kapazität 8) vor einem 16er (Kapazität 16)
    assert m[9].zahl == (0, 0, 1)                                                       # 3 · 4^0,5 = 6 > 4: jetzt das 16er


GAMMAS = (1.0, 0.999, 0.99, 0.9, 0.8, 0.7925, 0.7, 0.6, 0.55, 0.5)


@pytest.mark.parametrize("stufen", [S3, (1, 4), (1, 2, 4, 8, 16), (1, 4, 16, 64), (1, 16)])
def test_deckung_gleich_aufzaehlung(stufen):
    maxlast = 12 if len(stufen) >= 5 else 24 if max(stufen) < 64 else 14
    for gamma in GAMMAS:
        m = MOD.deckung(gamma, stufen, maxlast)
        for last in range(maxlast + 1):
            if last == 0:
                assert m[0].zahl == (0,) * len(stufen)
                continue
            (key, zahl) = _alle_mischungen(gamma, stufen, last)
            assert m[last].zahl == zahl and m[last].kap == key[1], (stufen, gamma, last)
            assert m[last].kosten == pytest.approx(key[0], abs=1e-8)


def test_kosten_steigen_mit_der_last_und_sind_unterhalb_von_einheitsmodulen():
    for gamma in GAMMAS:
        g = MOD.deckungskosten(gamma, S3, 60)
        assert all(g[l] <= g[l + 1] + 1e-12 for l in range(60))                         # mehr Last kostet nie weniger
        assert all(g[l] <= l + 1e-9 for l in range(61))                                 # nie teurer als l Einheitsmodule


def test_schwelle_gross_ist_die_kleinste_ganze_zahl_ueber_4_hoch_gamma():
    """Ein Modul der Größe 4 steht ab der Last l in der billigsten Mischung, wenn 4^γ < l; bei γ = 1 nie."""
    for gamma in (0.999, 0.99, 0.9, 0.8, 0.7925, 0.7, 0.6, 0.55, 0.5):
        assert MOD.schwelle_gross(gamma) == math.floor(4 ** gamma) + 1, gamma
    assert MOD.schwelle_gross(1.0) is None
    assert MOD.schwelle_gross(0.9) == 4 and MOD.schwelle_gross(0.6) == 3
    assert MOD.schwelle_gross(0.79) == 3 and MOD.schwelle_gross(0.80) == 4                # ln 3 ÷ ln 4 = 0,7925


def test_schwellenlasten_der_stufen():
    """Kleinste Last mit einem 16er bzw. 64er in der billigsten Mischung (Gleichstand: kleinere Module)."""
    assert MOD.erste_last_mit_modul(0.6, S3, 16) == 9
    assert MOD.erste_last_mit_modul(0.8, S3, 16) == 13
    assert MOD.erste_last_mit_modul(0.99, S3, 16) == 16
    s4 = (1, 4, 16, 64)
    assert MOD.erste_last_mit_modul(0.6, s4, 64) == 34
    assert MOD.erste_last_mit_modul(0.8, s4, 64) == 49
    assert MOD.erste_last_mit_modul(0.95, s4, 64) == 59


def test_ungueltige_stufen_und_text():
    with pytest.raises(ValueError):
        MOD.deckung(0.8, (4, 1), 5)
    with pytest.raises(ValueError):
        MOD.deckung(0.8, (1, 1, 4), 5)
    assert MOD.mischung_text((1, 2, 1), S3) == "16 + 4 + 4 + 1" and MOD.mischung_text((0, 0, 0), S3) == "–"
    assert MOD.erste_last_mit_modul(0.9, (1,), 1, 10) == 1
