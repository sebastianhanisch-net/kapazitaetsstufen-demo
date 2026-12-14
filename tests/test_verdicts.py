"""Verdikte (reine Funktionen): jede Kategorie mit einer Testeingabe, auch die ohne Beweis (Ersatz-Ergebnis, nie die Wanduhr)."""

import dataclasses

import pytest

import kst_constants as C
import kst_evaluation as ev
import kst_kennzahlen as KZ
import kst_modell as MO


def analyse(**kw):
    return ev.analysiere(ev.Settings(**kw))


def test_gamma_1_ist_info_ohne_ersparnis():
    kind, text = ev.verdict_ersparnis(analyse(gamma=1.0))
    assert kind == "info" and "γ = 1" in text and "exakt 0" in text


def test_stufen_ungenutzt_nennt_schwelle_und_groesste_last():
    a = analyse(gamma=0.9, muster="gleich", k=3, dmax=1, seed=C.DEFAULT_SEED)
    assert not a.hat_grosses_modul
    kind, text = ev.verdict_ersparnis(a)
    assert kind == "info" and "Stufen ungenutzt" in text and "4^γ = 3,48 < 4" in text and f"{ev.zahl(a.max_last, 1)}" in text


def test_wenig_ersparnis():
    kind, text = ev.verdict_ersparnis(analyse(gamma=0.99))
    assert kind == "info" and text.startswith("Wenig Ersparnis")


def test_ersparnis_success_mit_kanten_und_obergrenze():
    a = analyse(gamma=0.8)
    kind, text = ev.verdict_ersparnis(a)
    assert kind == "success" and "Die Stufen sparen" in text and f"{a.n_inst} Kanten" in text and "Obergrenze" in text


def test_nicht_bewiesen_ist_warnung_obere_schranke():
    a = analyse(gamma=0.8)
    a2 = dataclasses.replace(a, loesung=dataclasses.replace(a.loesung, status="zeitgrenze"))
    assert not a2.bewiesen
    kind, text = ev.verdict_ersparnis(a2)
    assert kind == "warning" and "nicht bewiesen" in text and "Untergrenze" in text


def test_ohne_loesung_ist_fehler():
    a = analyse(gamma=0.8)
    a3 = dataclasses.replace(a, loesung=MO.Loesung("keine_loesung", float("nan"), (), 10.0, C.STUFEN, 0.8), entwurf=None, pruefer=None, bestaetigt=False)
    kind, text = ev.verdict_ersparnis(a3)
    assert kind == "error" and "keine Lösung" in text


def test_pruefer_widerspricht_ist_fehler():
    a = dataclasses.replace(analyse(gamma=0.8), bestaetigt=False)
    assert ev.verdict_ersparnis(a)[0] == "error"


def test_schwelle_drei_faelle():
    klein = [ev.zelle_k(d) for d in C.DMAX_KLEIN]
    z999 = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster="gleich", gamma=C.GAMMA_SCHEIN))
    assert ev.verdict_schwelle(analyse(gamma=1.0), klein, z999)[0] == "info"
    kind, text = ev.verdict_schwelle(analyse(gamma=0.9, k=3, dmax=1), klein, z999)
    assert kind == "info" and "Hier lohnt kein größeres Modul" in text
    kind, text = ev.verdict_schwelle(analyse(gamma=0.8), klein, z999)
    assert kind == "success" and "Für Strecken mit Last ab 4 gibt es keine Rabattschwelle" in text and f"{z999['k_gross']} von {z999['n']}" in text and f"{klein[0]['k_gross']} von {klein[0]['n']}" in text


def test_steigung_nennt_vorhersage_als_untergrenze():
    z = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster="gleich", gamma=C.GAMMA_SCHEIN))
    kind, text = ev.verdict_steigung("gleich", z)
    assert kind == "info" and "Vorhersage" in text and "Untergrenze" in text and z["steigung"] >= z["steigung_vorhersage"]


def test_kanten_drei_faelle_und_gamma_1():
    a = analyse(gamma=0.8)
    for n_opt, n_sp, wort in ((8, 8, "kaum"), (6, 9, "weniger"), (10, 7, "mehr")):
        # Entwürfe mit der gewünschten Zahl installierter Kanten über das Ersatz-Ergebnis: die Funktion liest nur n_inst und n_inst_sp
        fake = type("A", (), {"entwurf": a.entwurf, "n_inst": n_opt, "n_inst_sp": n_sp, "y_sp": a.y_sp, "settings": a.settings})()
        kind, text = ev.verdict_kanten(fake)
        assert kind == "info" and wort in text, (n_opt, n_sp, text)
    a1 = analyse(gamma=1.0)
    schnitt, verein = KZ.kantenmenge(a1.entwurf.y, a1.y_sp)
    assert ("dieselben" in ev.verdict_kanten(a1)[1]) == (schnitt == verein)


def test_kanten_gamma_1_behauptet_gleiche_kantenmengen_nur_wenn_sie_gleich_sind():
    """Fehlerfall aus der Prüfung: Reihe A, γ = 1, Muster gleich, Zufalls-Seed 700001 hat gleich viele Kanten (6 und 6), aber verschiedene Mengen (gemeinsam 5 von 7);
    der alte Text sagte „beide Entwürfe haben dieselben Kanten“. Die Mengen sind in 18 von 30 Instanzen gleich."""
    zeilen = ev.waehle(ev.tabellen()["A"], muster="gleich", gamma=1.0)
    verschieden = next(z for z in zeilen if z["seed"] == C.SEED_REIHE_A)
    assert (verschieden["schnitt"], verschieden["vereinigung"], verschieden["n_inst"], verschieden["n_inst_1"]) == (5, 7, 6, 6)
    a = analyse(gamma=1.0, muster="gleich", k=8, dmax=8, seed=C.SEED_REIHE_A)
    assert KZ.kantenmenge(a.entwurf.y, a.y_sp) == (5, 7) and a.n_inst == a.n_inst_sp == 6
    kind, text = ev.verdict_kanten(a)
    assert kind == "info" and "dieselben" not in text and "unterscheiden sich" in text and "Gemeinsame Kanten: 5 von 7" in text
    gleiche = next(z for z in zeilen if z["schnitt"] == z["vereinigung"])
    b = analyse(gamma=1.0, muster="gleich", k=8, dmax=8, seed=gleiche["seed"])
    kind, text = ev.verdict_kanten(b)
    assert kind == "info" and "in dieser Instanz verwenden beide Entwürfe dieselben" in text and "unterscheiden sich" not in text
    assert sum(1 for z in zeilen if z["schnitt"] == z["vereinigung"]) == 18


def test_heuristik_gleich_und_aufschlag():
    a = analyse(gamma=0.8)
    z = ev.zelle_a("gleich", 0.8)
    gleich = dataclasses.replace(a, c_sp=a.c_opt)
    kind, text = ev.verdict_heuristik(gleich, z)
    assert kind == "success" and "trifft hier das Optimum" in text and "nur für diese Heuristik" in text
    kind, text = ev.verdict_heuristik(dataclasses.replace(a, c_sp=a.c_opt * 1.05), None)
    assert kind == "info" and "5,0 % über dem Optimum" in text and "nicht für die ganze Klasse" in text


def test_einzelstufe_wechselt():
    zg = [ev.zelle_a("gleich", g) for g in C.GAMMA_TABELLE]
    zc = [ev.zelle_c(d) for d in C.DMAX_RASTER]
    kind, text = ev.verdict_einzelstufe(zg, zc)
    assert kind == "success" and "wechselt" in text
    gleich = [dict(z, einzel={1: 0, 4: z["n"], 16: 0}) for z in zg + zc]
    assert ev.verdict_einzelstufe(gleich[:4], gleich[4:])[0] == "info"


def test_stufenmengen_und_64_und_gleichstand():
    zd = [ev.zelle_d(s) for s in C.STUFENMENGEN]
    f = ev.fuenf_gegen_drei()
    assert ev.verdict_stufenmengen(zd, f)[0] == "success" and f["differenz"] > 0
    assert ev.verdict_stufenmengen(zd, dict(f, differenz=0.0))[0] == "info"
    kind, text = ev.verdict_64(zd)
    assert kind == "info" and "in keiner dieser 30 Instanzen gewählt" in text and "Schwelle" in text and " 49 " in text


def test_eigene_stufenmenge_fuenf_faelle():
    a = analyse(gamma=0.8)
    inst = a.inst
    e = (MO.loese(inst, 0.8, (1, 2, 8)),)
    e = (e[0], MO.entwurf(inst, e[0]), e[0].wert)
    e4 = (MO.loese(inst, 0.8, (4,)),)
    e4 = (e4[0], MO.entwurf(inst, e4[0]), e4[0].wert)
    kind, text = ev.verdict_eigene(a, (1, 2, 8), e, e4, e4)
    assert kind in ("success", "info") and "Zum Vergleich" in text and "nur 4" in text
    zeit = (dataclasses.replace(e[0], status="zeitgrenze"), e[1], e[2])
    assert ev.verdict_eigene(a, (1, 2, 8), zeit, e4, e4)[0] == "warning"
    keine = (dataclasses.replace(e[0], status="keine_loesung"), None, None)
    assert ev.verdict_eigene(a, (1, 2, 8), keine, e4, e4)[0] == "error"
    falsch = (e[0], e[1], e[2] + 1.0)
    assert ev.verdict_eigene(a, (1, 2, 8), falsch, e4, e4)[0] == "error"
    gleich = (MO.loese(inst, 0.8, C.STUFEN),)
    gleich = (gleich[0], MO.entwurf(inst, gleich[0]), gleich[0].wert)
    assert "genauso viel" in ev.verdict_eigene(a, C.STUFEN, gleich, e4, e4)[1]


def test_kategorie_grenzen():
    assert ev.kategorie(1.0, 80.0, 100.0) == "kein Rabatt"
    assert ev.kategorie(0.9, 100.0, 100.0) == "ungenutzt"
    assert ev.kategorie(0.9, 99.0, 100.0) == "wenig" and ev.kategorie(0.9, 98.0, 100.0) == "spart"
    assert ev.kategorie(0.7, 59.0, 100.0) == "spart stark" and ev.kategorie(0.7, 61.0, 100.0) == "spart"


@pytest.mark.parametrize("x, text", [(0.5, "50,0"), (0.12345, "12,3")])
def test_prozent_mit_komma(x, text):
    assert ev.prozent(x) == text
    assert ev.gamma_text(0.6) == "0,6" and ev.gamma_text(0.999) == "0,999" and ev.gamma_text(1.0) == "1"
