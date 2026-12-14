"""Eingefrorene Messzeilen: Form der Datei, Kennzahlen aus der Datei, und der schnelle Abgleich `tools/kst_make_tables.py --check --cheap`
(wenige Zeilen neu rechnen und mit der Datei vergleichen). Der volle Abgleich (`--check`, Minuten) läuft nicht in der CI."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import kst_constants as C
import kst_evaluation as ev
import kst_instanzen as I
import kst_kennzahlen as KZ
import kst_pruefer as PR
import kst_wege as W

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "kst_make_tables.py"


@pytest.fixture(scope="module")
def daten():
    return json.loads((ROOT / "data" / "kst_eingefroren.json").read_text(encoding="utf-8"))


def test_form_der_datei(daten):
    assert set(daten) == {"A", "B", "C", "D", "K", "Z", "V", "meta"}
    assert len(daten["A"]) == 3 * C.N_INSTANZEN * (1 + len(C.GAMMA_TABELLE)) and len(daten["B"]) == 3 * C.N_INSTANZEN * 3
    assert len(daten["C"]) == len(C.DMAX_RASTER) * C.N_INSTANZEN and len(daten["D"]) == len(C.STUFENMENGEN) * C.N_INSTANZEN
    assert len(daten["K"]) == len(C.DMAX_KLEIN) * C.N_INSTANZEN and len(daten["Z"]) == 16
    assert set(daten["V"]) == set(C.PRESETS) and all(len(z) == len(C.VOREINST_SEEDS) for z in daten["V"].values())


def test_jede_zeile_ist_bewiesen_und_vom_pruefer_bestaetigt(daten):
    zeilen = [z for s in ("A", "B", "C", "D", "K", "Z") for z in daten[s]] + [z for zs in daten["V"].values() for z in zs]
    assert zeilen and all(z["ok"] for z in zeilen)


def test_eigenschaften_jeder_zeile(daten):
    """Je Zeile: Heuristik >= Optimum; Optimum <= nur 1 (Stufenmenge mit der 1); Optimum <= nur 4 und nur 16; Formel für nur 1 neu gerechnet (Abweichung unter 1e-9)."""
    for s in ("A", "B", "C", "D", "K", "Z"):
        for z in daten[s]:
            assert z["c_sp"] >= z["c_opt"] - 1e-6 * z["c_opt"], z
            assert z["c_opt"] <= z["c1"] + 1e-6 * z["c1"]
            for k in ("c4", "c16"):
                if k in z:
                    assert z["c_opt"] <= z[k] + 1e-6 * z[k]
            assert KZ.ersparnis(z["c_opt"], z["c1"]) <= KZ.obergrenze(z["gamma"], tuple(z.get("stufen", C.STUFEN))) + 1e-9, z


def test_nur1_formel_der_stichprobe_neu_gerechnet(daten):
    for z in daten["A"][::37]:
        inst = I.erzeuge_instanz(z["muster"], z["seed"], dmax=8, k=8)
        assert W.kosten_nur1(inst) == z["c1"]


def test_stichprobe_der_optima_vom_pruefer_neu_gerechnet(daten):
    """Der Prüfer (Fluss je Ware) rechnet den Zielwert einer Stichprobe aus der Datei neu: Entwurf des Modells gegen die gespeicherten Kosten."""
    import kst_modell as MO

    for z in daten["A"][5::59]:
        inst = I.erzeuge_instanz(z["muster"], z["seed"], dmax=8, k=8)
        e = MO.entwurf(inst, MO.loese(inst, z["gamma"]))
        assert PR.pruefe_entwurf(inst, e.y, z["gamma"], C.STUFEN) == pytest.approx(z["c_opt"], rel=1e-6)


def test_zeilen_der_zellen_haben_nur_instanzen_als_zaehleinheit(daten):
    for g in C.GAMMA_TABELLE:
        for m in C.MUSTER:
            z = ev.zelle_a(m, g)
            assert z["n"] == C.N_INSTANZEN and z["heuristik_optimal"] <= z["n"] and z["schnitt"] <= z["vereinigung"]


def test_cheap_check_gegen_die_datei():
    """`--check --cheap` rechnet sieben Zeilen neu (Sekunden) und vergleicht Kosten mit relativer Toleranz 1e-6."""
    r = subprocess.run([sys.executable, "-X", "utf8", "-B", str(TOOL), "--check", "--cheap"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600, cwd=str(ROOT))
    assert r.returncode == 0, r.stdout + r.stderr[-500:]
    assert "0 Abweichungen" in r.stdout


def test_tabellen_pruefung_zaehlt_fehler_und_meldet_sie():
    sys.path.insert(0, str(ROOT / "tools"))
    import kst_make_tables as MT

    gut = {"A": [{"ok": True, "c_sp": 10.0, "c_opt": 9.0, "c1": 12.0, "c4": 10.0, "c16": 11.0, "stufen": [1, 4, 16]}]}
    schlecht = {"A": [{"ok": True, "c_sp": 8.0, "c_opt": 9.0, "c1": 12.0, "c4": 10.0, "c16": 11.0, "stufen": [1, 4, 16]}]}
    assert MT.pruefungen(gut) == (4, 0) and MT.pruefungen(schlecht) == (4, 1)
