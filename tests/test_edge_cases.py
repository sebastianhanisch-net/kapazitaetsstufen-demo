"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): zwei Orte, eine Strecke, Bedarf 0, Baum, γ = 1, Stufenmenge (1), Zeitgrenze, Gleichstand."""

import pytest

import kst_constants as C
import kst_evaluation as ev
import kst_instanzen as I
import kst_modell as MO
import kst_module as MOD
import kst_pruefer as PR
import kst_wege as W
from conftest import einzel_kante


def test_genau_zwei_orte_eine_strecke():
    """n = 2: die kleinste Instanz mit einer Ware; Wege, Modell, Prüfer und Verdikt laufen ohne Sonderzweig."""
    inst = einzel_kante(2, 5)
    assert W.kosten_nur1(inst) == 10 and W.kuerzester_weg(inst, 0, 1) == [0]
    lo = MO.loese(inst, 0.8)
    e = MO.entwurf(inst, lo)
    assert lo.status == "optimal" and e.y == ((1, 1, 0),) and e.kap == (5,) and e.last == pytest.approx((5.0,))      # 4^0,8 + 1 = 4,03 < 5 Einheiten
    assert PR.pruefe_entwurf(inst, e.y, 0.8, C.STUFEN) == pytest.approx(lo.wert)


def test_bedarf_null_und_keine_waren():
    inst = einzel_kante(2, 5)
    leer = type(inst)(n=2, kanten=inst.kanten, laenge=inst.laenge, waren=(), punkte=inst.punkte, muster="hand", seed=0)
    assert W.kosten_nur1(leer) == 0 and W.sp_heuristik(leer, 0.8, C.STUFEN)[0] == 0
    lo = MO.loese(leer, 0.8)
    assert lo.wert == 0.0 and MO.entwurf(leer, lo).kosten == 0.0
    assert PR.pruefe_entwurf(leer, MO.entwurf(leer, lo).y, 0.8, C.STUFEN) == 0.0


def test_baum_hat_nur_einen_weg_der_entwurf_gleicht_der_heuristik():
    """Ein Baum (n − 1 Strecken): jede Ware hat genau einen Weg, Optimum und Kürzeste-Wege-Heuristik stimmen überein, für jedes γ."""
    inst = I.Instanz(n=5, kanten=((0, 1), (1, 2), (1, 3), (3, 4)), laenge=(2, 3, 1, 2), waren=((0, 2, 3), (4, 0, 2), (2, 3, 4)), punkte=tuple((i, i) for i in range(5)), muster="hand", seed=0)
    for g in (1.0, 0.9, 0.6, 0.5):
        lo = MO.loese(inst, g)
        assert lo.status == "optimal" and W.sp_heuristik(inst, g, C.STUFEN)[0] == pytest.approx(lo.wert), g


def test_gamma_1_ersparnis_null_und_stufen_gleich_nur_1():
    for muster in C.MUSTER:
        inst = I.erzeuge_instanz(muster, 4, dmax=6, k=4)
        stufen = MO.loese(inst, 1.0).wert
        assert stufen == pytest.approx(W.kosten_nur1(inst)) and MO.loese(inst, 1.0, (1,)).wert == pytest.approx(stufen)
        e = MO.entwurf(inst, MO.loese(inst, 1.0))
        assert all(row[1:] == (0, 0) for row in e.y)


def test_stufenmenge_nur_1_ist_gleich_der_formel_fuer_jedes_gamma():
    inst = I.erzeuge_instanz("gleich", 2, dmax=5, k=4)
    for g in (0.5, 0.8, 1.0):
        assert MO.loese(inst, g, (1,)).wert == pytest.approx(W.kosten_nur1(inst))


def test_stufenmenge_ohne_einheitsmodul_ueberdeckt_und_ist_zulaessig():
    """Nur 16: Bedarf 3 auf einer Strecke braucht ein ganzes 16er (Überdeckung); der Prüfer bestätigt den Entwurf."""
    inst = einzel_kante(1, 3)
    lo = MO.loese(inst, 0.8, (16,))
    assert lo.wert == pytest.approx(16 ** 0.8) and lo.y == ((1,),)
    assert PR.pruefe_entwurf(inst, lo.y, 0.8, (16,)) == pytest.approx(lo.wert)


def test_zwei_gleiche_wege_gleichstand_ist_deterministisch():
    """Zwei gleich lange Wege: die Heuristik wählt nach der dokumentierten Regel (weniger Kanten, dann kleinerer Vorgänger), jeder Lauf gleich."""
    inst = I.Instanz(n=4, kanten=((0, 1), (0, 2), (1, 3), (2, 3)), laenge=(2, 2, 2, 2), waren=((0, 3, 4),), punkte=((0, 0), (1, 0), (0, 1), (1, 1)), muster="hand", seed=0)
    a = W.kuerzester_weg(inst, 0, 3)
    assert a == W.kuerzester_weg(inst, 0, 3) and len(a) == 2


def test_grenzen_der_regler_inklusive():
    """Grenzen gelten inklusive: γ = 0,5 und 1,0, k = 2 und 8, Bedarf 1 und 32 rechnen ohne Fehler."""
    for g in (C.GAMMA_MIN, C.GAMMA_MAX):
        for k, d in ((C.K_MIN, C.DMAX_MIN), (C.K_MAX, C.DMAX_MAX)):
            a = ev.analysiere(ev.Settings(gamma=g, k=k, dmax=d))
            assert a.bewiesen and a.bestaetigt, (g, k, d)


def test_senken_mit_k_maximal():
    inst = I.erzeuge_instanz("senken", 5, k=C.K_MAX)
    assert len({t for _, t, _ in inst.waren}) == C.K_MAX


def test_zeitgrenze_ersatzergebnis_im_verdikt_nicht_wanduhr(monkeypatch):
    """Der Weg „Zeitgrenze ohne Lösung“ der App-Funktion `analysiere`: milp liefert x = None; die Analyse bricht nicht ab, das Verdikt sagt, dass keine Lösung gefunden wurde."""
    class R:
        status, x, fun = 1, None, 0.0

    monkeypatch.setattr("scipy.optimize.milp", lambda *a, **k: R())
    a = ev.analysiere(ev.Settings())
    assert a.entwurf is None and not a.bewiesen and not a.bestaetigt
    kind, text = ev.verdict_ersparnis(a)
    assert kind == "error" and "keine Lösung" in text


def test_modulpreis_toleranz_und_ungueltiges():
    assert MOD.modulpreis(4, 0.5) == pytest.approx(2.0, abs=1e-12) and MOD.modulpreis(16, 1.0) == pytest.approx(16.0)
    with pytest.raises(ValueError):
        I.erzeuge_instanz("gleich", 1, k=0)
