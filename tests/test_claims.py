"""Jede Zahl der Befunde-Tabelle und des Handbeispiels (dazu einzelne Zahlen aus den Abschnitten „Befunde und Korrekturen“ und „Ehrliche Grenzen“) wird aus den eingefrorenen Messzeilen (oder der Rechnung) neu berechnet und im Text der README gesucht.

Ein Satz der README ändert sich nur zusammen mit seinem Test: steht eine Zahl nicht mehr in der README oder weicht die gerechnete ab, bricht ein Test.
Die Auswertung läuft über dieselben Funktionen wie in der App (`kst_evaluation`), nicht über eigene Kopien."""

from pathlib import Path

import pytest

import kst_constants as C
import kst_evaluation as ev
import kst_kennzahlen as KZ
import kst_modell as MO
import kst_module as MOD
from conftest import handbeispiel

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def steht(text: str):
    assert text in README, f"nicht in der README: {text!r}"


def test_ersparnis_der_stufen_im_mittel():
    for g, soll in ((0.999, "0,14"), (0.8, "27,0"), (0.6, "52,0"), (0.5, "61,5")):
        z = ev.zelle_a("gleich", g) if g in C.GAMMA_TABELLE else ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster="gleich", gamma=g))
        assert ev.prozent(z["ersparnis"], 2 if g == 0.999 else 1) == soll
        steht(f"{soll} % bei γ = {ev.gamma_text(g)}")
    gamma1 = ev.waehle(ev.tabellen()["A"], muster="gleich", gamma=1.0)
    assert len(gamma1) == 30 and all(abs(z["c_opt"] - z["c1"]) <= 1e-9 * z["c1"] for z in gamma1)
    steht("bei γ = 1 exakt 0")


def test_obergrenze_und_erreichter_anteil():
    z6, z8 = ev.zelle_a("gleich", 0.6), ev.zelle_a("gleich", 0.8)
    assert ev.prozent(z6["obergrenze"]) == "67,0" and ev.prozent(z6["ersparnis"]) == "52,0" and round(100 * z6["anteil_obergrenze"]) == 78
    assert ev.prozent(z8["obergrenze"]) == "42,6" and round(100 * z8["anteil_obergrenze"]) == 64
    steht("67,0 % bei γ = 0,6; gemessen 52,0 % sind 78 % davon")
    steht("bei γ = 0,8: 42,6 % Obergrenze, 64 % erreicht")


def test_keine_rabattschwelle_zaehlung_bei_gamma_0_999():
    for m in C.MUSTER:
        z = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster=m, gamma=C.GAMMA_SCHEIN))
        assert z["k_gross"] == z["n"] == 30, m
    klein = {d: ev.zelle_k(d)["k_gross"] for d in C.DMAX_KLEIN}
    assert klein == {1: 12, 2: 27, 4: 30, 8: 30}
    steht("in allen 30 Instanzen (je Muster) bei Bedarf 1 bis 8")
    steht("Bei Bedarf 1 je Ware sind es 12 von 30, bei Bedarf 1 bis 2 sind es 27 von 30, bei Bedarf 1 bis 4 sind es 30 von 30")


def test_schwellen_der_last():
    assert MOD.schwelle_gross(0.9) == 4 and MOD.schwelle_gross(0.6) == 3 and MOD.schwelle_gross(1.0) is None
    steht("Ab der Last 4 (unter $\\gamma = \\ln 3 / \\ln 4 \\approx 0{,}7925$ schon ab 3)")
    assert round(__import__("math").log(3) / __import__("math").log(4), 4) == 0.7925
    # Last 3: Schwelle im Exponenten; Last 1 und 2: im ganzen Bereich 0,5 <= γ < 1 nie ein Modul ab 4; ab Last 4: für jedes γ < 1 steht eines
    gammas = [0.5 + 0.01 * i for i in range(50)] + [0.999, 0.9999]
    assert all(MOD.schwelle_gross(g) in (3, 4) for g in gammas)
    assert all(MOD.schwelle_gross(g) == 3 for g in gammas if g < 0.792481) and all(MOD.schwelle_gross(g) == 4 for g in gammas if g >= 0.792482)
    assert MOD.erste_last_mit_modul(0.8, (1, 4, 16, 64), 64) == 49
    steht("Schwelle für ein Modul 64 ist Last 49")


def test_steigung_ersparnis_geteilt_durch_rabatt():
    z999 = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster="gleich", gamma=C.GAMMA_SCHEIN))
    z8, z6 = ev.zelle_a("gleich", 0.8), ev.zelle_a("gleich", 0.6)
    assert [ev.zahl(x, 2) for x in (z999["steigung"], z8["steigung"], z6["steigung"])] == ["1,37", "1,35", "1,30"]
    assert ev.zahl(z999["steigung_vorhersage"], 2) == "1,32" and z999["steigung_vorhersage"] < z999["steigung"]
    z5 = ev.zelle_a("gleich", 0.5)
    d999, d5 = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster="dominant", gamma=C.GAMMA_SCHEIN)), ev.zelle_a("dominant", 0.5)
    assert [ev.zahl(x["steigung"], 2) for x in (z5, d999, d5)] == ["1,23", "1,88", "1,33"]
    steht("1,37 (γ = 0,999), 1,35 (γ = 0,8), 1,30 (γ = 0,6) und 1,23 (γ = 0,5)")
    steht("von 1,88 (γ = 0,999) auf 1,33 (γ = 0,5)")
    steht("(1,32 bei γ = 0,999)")
    for m in C.MUSTER:
        z = ev.zelle_kurz(ev.waehle(ev.tabellen()["B"], muster=m, gamma=C.GAMMA_SCHEIN))
        assert z["vorhersage_unter_messung"] == 30     # die Vorhersage ist in jeder Instanz eine Untergrenze


def test_wegwahl_gemeinsame_kanten_und_kantenzahl():
    g8, g6 = ev.zelle_a("gleich", 0.8), ev.zelle_a("gleich", 0.6)
    assert round(100 * g8["anteil_schnitt"]) == 67 and round(100 * g6["anteil_schnitt"]) == 55
    steht("91 % bei γ = 1 (gleich lange Wege), 67 % bei γ = 0,8 und 55 % bei γ = 0,6")
    steht("(bis γ = 0,6) weicht der Entwurf des Optimums stärker von dem der Kürzeste-Wege-Heuristik ab (Muster *gleich*: gemeinsame Kanten 91 % bei $\\gamma = 1$, wo gleich lange Wege den Unterschied machen, 55 % bei $\\gamma = 0{,}6$")
    for m in C.MUSTER:   # ohne Rabatt teilen Optimum und Heuristik nur 91 % der Kanten (gleich lange Wege), mit wachsendem Rabatt sinkt der Anteil
        folge = [ev.zelle_voll(ev.waehle(ev.tabellen()["A"], muster=m, gamma=g))["anteil_schnitt"] for g in (1.0, 0.9, 0.8, 0.6)]   # bei γ = 0,5 steigt er in gleich minimal (55 % wie bei 0,6)
        assert round(100 * folge[0]) == 91 and all(x >= y for x, y in zip(folge, folge[1:])), (m, folge)
    r9, r6 = ev.zelle_a("gleich", 0.9)["last_ratio"], ev.zelle_a("gleich", 0.6)["last_ratio"]
    assert round(100 * (r9 - 1)) == 1 and round(100 * (r6 - 1)) == 8 and ev.zelle_voll(ev.waehle(ev.tabellen()["A"], muster="gleich", gamma=1.0))["last_ratio"] == pytest.approx(1.0)
    steht("nur um 1 % (γ = 0,9) bis 8 % (γ = 0,6) länger")
    z700001 = [z for z in ev.waehle(ev.tabellen()["A"], muster="gleich", gamma=0.6) if z["seed"] == 700001]
    assert [(z["schnitt"], z["vereinigung"]) for z in z700001] == [(4, 7)]
    steht("Beispiel Zufalls-Seed 700001, Muster *gleich*, γ = 0,6: gemeinsame Kanten 4 von 7")
    anteile = {m: round(100 * ev.zelle_a(m, 0.6)["anteil_schnitt"]) for m in C.MUSTER}
    assert anteile == {"gleich": 55, "dominant": 60, "senken": 51}
    steht("51 % (*senken*), 55 % (*gleich*) und 60 % (*dominant*)")
    assert (ev.zahl(g6["n_inst"]), ev.zahl(g6["n_inst_1"])) == ("8,3", "9,3")
    s6 = ev.zelle_a("senken", 0.6)
    assert (ev.zahl(s6["n_inst"]), ev.zahl(s6["n_inst_1"])) == ("9,2", "8,3")
    c32 = ev.zelle_c(32)
    assert (ev.zahl(c32["n_inst"]), ev.zahl(c32["n_inst_1"])) == ("10,5", "9,1")
    # Grenzen-Satz: im Mittel weniger Kanten nur bei γ <= 0,6 (gleich, dominant); sonst mehr oder gleich viele (senken: mehr)
    for m, g, weniger in (("gleich", 0.6, True), ("gleich", 0.5, True), ("dominant", 0.6, True), ("dominant", 0.5, True),
                          ("gleich", 0.9, False), ("gleich", 0.8, False), ("dominant", 0.9, False), ("dominant", 0.8, False),
                          ("senken", 0.9, False), ("senken", 0.8, False), ("senken", 0.6, False), ("senken", 0.5, False)):
        z = ev.zelle_a(m, g)
        assert (z["n_inst"] < z["n_inst_1"]) == weniger, (m, g, z["n_inst"], z["n_inst_1"])
    assert c32["n_inst"] > c32["n_inst_1"]
    steht("liegt im Mittel erst bei starkem Rabatt (γ ≤ 0,6, Muster *gleich* und *dominant*) unter der auf kürzesten Wegen")
    steht("8,3 im Optimum gegen 9,3 auf kürzesten Wegen")
    steht("bei *senken* dagegen 9,2 gegen 8,3 (mehr Kanten)")
    steht("Bei Bedarf 1 bis 32 (γ = 0,8): 10,5 gegen 9,1 Kanten")


def test_aufschlag_der_heuristik_und_geholte_ersparnis():
    auf6 = {m: ev.prozent(ev.zelle_a(m, 0.6)["aufschlag"]) for m in C.MUSTER}
    auf9 = {m: ev.prozent(ev.zelle_a(m, 0.9)["aufschlag"]) for m in C.MUSTER}
    assert auf6 == {"gleich": "17,5", "dominant": "12,2", "senken": "10,2"}, auf6
    assert auf9 == {"gleich": "1,8", "dominant": "1,1", "senken": "1,7"}, auf9
    steht("17,5 % (*gleich*), 12,2 % (*dominant*), 10,2 % (*senken*)")
    steht("1,8 %, 1,1 % und 1,7 %")
    geholt = [ev.zelle_a(m, g)["geholt"] for m in C.MUSTER for g in (0.9, 0.8, 0.6, 0.5)]
    assert round(100 * min(geholt)) == 83 and round(100 * max(geholt)) == 95
    steht("Sie holt im Mittel je Zelle 83 bis 95 % der Ersparnis des Optimums (γ von 0,5 bis 0,9; in einzelnen Instanzen bis herab zu 53 %)")
    assert round(100 * min(ev.zelle_a(m, g)["geholt_min"] for m in C.MUSTER for g in (0.9, 0.8, 0.6, 0.5))) == 53


def test_beste_einzelstufe():
    e = {g: ev.zelle_a("gleich", g)["einzel"] for g in C.GAMMA_TABELLE}
    assert e[0.9][4] == 24 and e[0.8][4] == 25 and e[0.6][16] == 25 and e[0.5][16] == 28
    assert ev.zelle_c(2)["einzel"][1] == 25 and ev.zelle_c(32)["einzel"][16] == 30
    steht("die 4 in 24 von 30 Instanzen bei γ = 0,9 und in 25 von 30 bei γ = 0,8, die 16 in 25 von 30 bei γ = 0,6 und in 28 von 30 bei γ = 0,5")
    steht("Bei γ = 0,8 und Bedarf 1 bis 2 ist es die 1 (25 von 30), bei Bedarf 1 bis 32 die 16 in allen 30 Instanzen (30 von 30)")


def test_stufenmengen_und_stufe_64():
    zd = {s: ev.zelle_d(s) for s in C.STUFENMENGEN}
    assert [ev.prozent(zd[s]["ersparnis"]) for s in C.STUFENMENGEN] == ["20,3", "19,1", "26,7", "30,5", "26,7"]
    steht("Ersparnis 20,3 % mit (1, 4), 19,1 % mit (1, 16), 26,7 % mit (1, 4, 16) und 30,5 % mit (1, 2, 4, 8, 16)")
    z64 = zd[(1, 4, 16, 64)]
    assert z64["k_groesste"] == 0 and z64["max_last_max"] == 40
    steht("in keiner der 30 Instanzen gewählt (größte Last 40")
    zz = [z for z in ev.tabellen()["Z"] if tuple(z["stufen"]) == (1, 4, 16, 64)]
    assert len(zz) == 8 and all(z["max_modul"] == 64 for z in zz) and all(z["ok"] for z in zz)
    steht("steht die 64 in 8 von 8 Instanzen im Optimum")


def test_voreinstellungen_treffer():
    soll = {C.DEFAULT_PRESET: 100, "Starker Rabatt": 98, "Schwacher Rabatt": 96, "Ein dominanter Strom": 99, "Eine Quelle, viele Senken": 100, "Kein Rabatt": 100,
            "Wenig Verkehr": 100, "Kleiner Bedarf": 99, "Großer Bedarf": 100}
    for name, n in soll.items():
        assert ev.voreinstellung_zaehlung(name)["treffer"] == n, name
    steht("Netz mit Rabatt 100, Starker Rabatt 98, Schwacher Rabatt 96, Ein dominanter Strom 99, Eine Quelle viele Senken 100, Kein Rabatt 100, Wenig Verkehr 100, Kleiner Bedarf 99, Großer Bedarf 100")
    assert ev.voreinstellung_zaehlung("Großer Bedarf")["kategorien"]["spart"] == 78
    steht("nur „spart“ trifft in 78 zu")
    assert ev.voreinstellung_zaehlung("Starker Rabatt")["aufschlag_2"] == 94 and ev.voreinstellung_zaehlung("Schwacher Rabatt")["aufschlag_2"] == 0
    steht("Aufschlag der Heuristik ab 2 % bei „Starker Rabatt“: 94 von 100; unter 2 % bei „Schwacher Rabatt“: 100 von 100")
    steht("Plan-Erwartung")                          # Hinweis auf die Korrektur der Voreinstellung (Abschnitt „Befunde und Korrekturen“)


def test_handbeispiel_zahlen():
    inst = handbeispiel()
    w = {k: MO.loese(inst, 0.5, s).wert for k, s in (("opt", (1, 4, 16)), ("c4", (4,)), ("c16", (16,)), ("c1", (1,)))}
    assert [round(w[k], 6) for k in ("opt", "c1", "c4", "c16")] == [34.0, 81.0, 46.0, 44.0]
    assert round(MO.loese(inst, 0.5, (1, 4, 16), ganzzahlig=False).wert, 6) == 20.25
    reihe = [round(MO.loese(inst, g).wert, 4) for g in (1.0, 0.999, 0.9, 0.8, 0.6, 0.5)]
    assert reihe == [81.0, 80.9224, 73.644, 64.6287, 42.1745, 34.0]
    steht("kostet das Optimum 34 (Kapazitäten 4, 4, 5, 16, 16, 0), nur Einheitsmodule 81, nur Module der Größe 4: 46, nur 16: 44, die Kürzeste-Wege-Heuristik 42, die LP-Schranke 20,25")
    steht("sind 81, 80,9224, 73,644, 64,6287, 42,1745 und 34")


def test_zeitgrenze_und_testzahl_stehen_in_der_readme():
    assert C.ZEITGRENZE == 10.0
    steht("10 Sekunden je MILP statt 20")
    steht("der Knopf in Experiment 4c rechnet bis zu drei MILPs, also bis zu 30 Sekunden")
    assert KZ.obergrenze(0.6, C.STUFEN) == pytest.approx(1 - 16 ** -0.4)


def test_readme_hat_keine_offenen_marken_und_die_nicht_schreiben_liste_wird_eingehalten():
    for verboten in ("TODO", "geplant", "folgt", "Rabattschwelle lohnt", "Stufen lohnen immer", "es werden weniger Kanten gebaut", "Wegwahl ändert sich kaum", "trägt", "tragen", "Schwanz", "Saatwert"):
        assert verboten not in README.replace("Die Demo ist das erste Stück", ""), verboten
    assert "Wegwahl" in README and "Zufalls-Seed" in README


def test_netzdaten_des_handbeispiels_stehen_in_der_readme():
    """Die Strecken und Waren des Handbeispiels stehen in der README so, wie sie der Test-Fixture heißen."""
    inst = handbeispiel()
    strecken = ", ".join(f"({i},{j}) Länge {int(l)}" for (i, j), l in zip(inst.kanten, inst.laenge))
    steht("sechs Orte 0 bis 5 mit den Strecken (0,3) Länge 2, (1,3) Länge 2, (2,3) Länge 2, (3,4) Länge 3, (4,5) Länge 2 und (0,5) Länge 6")
    assert strecken == "(0,3) Länge 2, (1,3) Länge 2, (2,3) Länge 2, (3,4) Länge 3, (4,5) Länge 2, (0,5) Länge 6"
    assert [(o, t, d) for o, t, d in inst.waren] == [(0, 5, 3), (1, 5, 4), (2, 5, 5)]
    steht("drei Waren mit Bedarf 3, 4 und 5 von den Orten 0, 1 und 2 zum selben Ziel 5")


def test_zeitgrenze_der_eingefrorenen_reihen_steht_in_der_readme():
    assert ev.tabellen()["meta"]["zeitgrenze_je_milp"] == 60.0 and C.ZEITGRENZE == 10.0
    steht("Zeitgrenze 60 Sekunden je MILP beim Erzeugen der Reihen, in der App 10 Sekunden")


def test_welche_module_stehen_wechselt_bei_weiteren_lasten_im_gamma():
    """Die Schwelle im γ gibt es für die Frage „Modul ab 4 ja oder nein“ nur bei Last 3; bei Last 9 wechselt die Mischung bei γ = ln(1 + √2) ÷ ln 4 ≈ 0,636 vom 16er zu 1 + 4 + 4."""
    import math
    grenze = math.log(1 + math.sqrt(2)) / math.log(4)
    assert round(grenze, 3) == 0.636
    for g in (0.5, 0.6, 0.63):
        assert MOD.deckung(g, C.STUFEN, 20)[9].zahl == (0, 0, 1), g
    for g in (0.64, 0.7, 0.9, 0.99):
        assert MOD.deckung(g, C.STUFEN, 20)[9].zahl == (1, 2, 0), g
    # ab der Schwelle steht bei jedem γ < 1 ein Modul ab 4; bei Last 16 steht ein 16er, kein 4er
    for g in (0.5, 0.6, 0.7, 0.8, 0.9):
        assert sum(MOD.deckung(g, C.STUFEN, 20)[16].zahl[1:]) >= 1 and MOD.deckung(g, C.STUFEN, 20)[16].zahl == (0, 0, 1), g
    steht("bei Last 9 etwa steht für $4^{\\gamma} < 1 + \\sqrt 2$ ein 16er, darüber ein Einheitsmodul und zwei 4er")
    steht("bei Last 16 etwa ein 16er")


def test_literatur_nennt_die_gelesene_quelle_und_die_voraussetzung():
    steht("arXiv 2611.06894")
    steht("die dort zitierten Originalarbeiten sind nicht selbst gelesen")
    steht("sofern NP nicht in $\\mathrm{ZPTIME}(n^{\\mathrm{polylog}\\,n})$ liegt")
