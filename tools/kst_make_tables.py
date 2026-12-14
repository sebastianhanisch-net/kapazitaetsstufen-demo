"""Erzeugt data/kst_eingefroren.json (die eingefrorenen Messzeilen der Demo) und prüft sie.

    python tools/kst_make_tables.py --serie A,B,C,D,K,Z,V   # Serien neu rechnen und in die Datei schreiben (A, C, V je mehrere Minuten, ein Rechenprozess)
    python tools/kst_make_tables.py --check --cheap         # wenige Zeilen neu rechnen und mit der Datei vergleichen (Sekunden; so ruft tests/test_tables.py es auf)
    python tools/kst_make_tables.py --check                 # alles neu rechnen und vergleichen (Kosten mit relativer Toleranz 1e-6, Zählungen der Modulstruktur exakt)

ENTSCHEIDUNGSKRITERIEN (vor dem Lauf festgelegt, AUFTRAG-BAU und DEMO-PLAYBOOK §4):
* Instanzen: Reihe A und B Muster gleich, dominant, senken mit den Zufalls-Seeds 700001 bis 700030 (8 Waren, Bedarf 1 bis 8); Reihe C Muster gleich, γ = 0,8, Bedarf 1 bis dmax
  (dmax 2, 4, 8, 16, 32), Seeds 720001 bis 720030; Reihe D Stufenmengen, γ = 0,8, Seeds 730001 bis 730030; Reihe K kleiner Bedarf bei γ = 0,999, Seeds 720001 bis 720030;
  Reihe Z (Zweig-Test der Stufe 64) Muster dominant, Bedarf bis 16, γ = 0,8, Seeds 700001 bis 700008; Reihe V (Voreinstellungsprüfung) die Zufalls-Seeds 1 bis 100 der Oberfläche.
  Abstimm-Seeds (ab 9000) und Mess-Seeds (ab 100000) kommen hier nicht vor; nichts wurde auf diesen Instanzen abgestimmt.
* Optimum heißt nur: HiGHS (`mip_rel_gap = 0`) meldet `status 0` und der unabhängige Prüfer (Fluss je Ware) rechnet den Wert mit relativer Abweichung unter 1e-6 neu; sonst ist `ok` falsch.
* „nur 1“ ist die Formel Σ Bedarf · kürzester Abstand, die Kürzeste-Wege-Heuristik die kürzesten Wege mit der billigsten Modulmischung je Kante (obere Schranke).
* Kategorien der Voreinstellungsprüfung (Kopf von kst_evaluation.kategorie): „kein Rabatt“ (γ = 1), „ungenutzt“ (Ersparnis 0), „wenig“ (< 2 %), „spart“ (2 bis < 40 %), „spart stark“ (>= 40 %);
  tauglich = die behauptete Kategorie in mindestens 90 von 100 Zufalls-Seeds; Experiment 3 prüft zusätzlich „Aufschlag der Heuristik >= 2 %“ für „Starker Rabatt“ (der erste Versuch
  der Planung, >= 5 %, scheiterte in 52 von 60 und wurde nicht stillschweigend ersetzt).
* Eine Kernbotschaft, die in der Messung nicht hält, wird geändert, nicht die Messung zurechtgesucht."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import kst_constants as C  # noqa: E402
import kst_instanzen as I  # noqa: E402
import kst_messung as ME  # noqa: E402

JSON_PATH = ROOT / "data" / "kst_eingefroren.json"
SERIEN = ("A", "B", "C", "D", "K", "Z", "V")
KOSTENFELDER = ("c_opt", "c1", "c4", "c16", "c_sp")
STRUKTURFELDER = ("n_inst", "n_inst_1", "schnitt", "vereinigung", "max_modul", "max_last_sp", "max_last")


def _log(text):
    print(text, flush=True)


def build_A(n=C.N_INSTANZEN):
    zeilen = []
    for muster in C.MUSTER:
        for i in range(n):
            inst = I.erzeuge_instanz(muster, C.SEED_REIHE_A + i, dmax=8, k=8)
            for gamma in (1.0,) + C.GAMMA_TABELLE:
                zeilen.append({"reihe": "A", "dmax_p": 8, **ME.zeile_voll(inst, gamma)})
        _log(f"A {muster} fertig")
    return zeilen


def build_B(n=C.N_INSTANZEN):
    zeilen = []
    for muster in C.MUSTER:
        for i in range(n):
            inst = I.erzeuge_instanz(muster, C.SEED_REIHE_A + i, dmax=8, k=8)
            for gamma in (C.GAMMA_SCHEIN, 0.99, 0.95):
                zeilen.append({"reihe": "B", "dmax_p": 8, **ME.zeile_kurz(inst, gamma)})
        _log(f"B {muster} fertig")
    return zeilen


def build_C(n=C.N_INSTANZEN):
    zeilen = []
    for dmax in C.DMAX_RASTER:
        for i in range(n):
            inst = I.erzeuge_instanz("gleich", C.SEED_REIHE_C + i, dmax=dmax, k=8)
            zeilen.append({"reihe": "C", "dmax_p": dmax, **ME.zeile_voll(inst, 0.8)})
        _log(f"C dmax {dmax} fertig")
    return zeilen


def build_D(n=C.N_INSTANZEN):
    zeilen = []
    for stufen in C.STUFENMENGEN:
        for i in range(n):
            inst = I.erzeuge_instanz("gleich", C.SEED_REIHE_D + i, dmax=8, k=8)
            zeilen.append({"reihe": "D", "dmax_p": 8, **ME.zeile_kurz(inst, 0.8, stufen)})
        _log(f"D {stufen} fertig")
    return zeilen


def build_K(n=C.N_INSTANZEN):
    zeilen = []
    for dmax in C.DMAX_KLEIN:
        for i in range(n):
            inst = I.erzeuge_instanz("gleich", C.SEED_REIHE_C + i, dmax=dmax, k=8)
            zeilen.append({"reihe": "K", "dmax_p": dmax, **ME.zeile_kurz(inst, C.GAMMA_SCHEIN)})
        _log(f"K dmax {dmax} fertig")
    return zeilen


def build_Z(n=8):
    zeilen = []
    for stufen in ((1, 4, 16), (1, 4, 16, 64)):
        for i in range(n):
            inst = I.erzeuge_instanz("dominant", C.SEED_REIHE_A + i, dmax=16, k=8)
            zeilen.append({"reihe": "Z", "dmax_p": 16, **ME.zeile_kurz(inst, 0.8, stufen)})
    return zeilen


def build_V(seeds=C.VOREINST_SEEDS):
    out = {}
    for name, p in C.PRESETS.items():
        zeilen = []
        for seed in seeds:
            inst = I.erzeuge_instanz(p["muster"], seed, dmax=p["dmax"], k=p["k"])
            zeilen.append({"reihe": "V", "preset": name, "dmax_p": p["dmax"], **ME.zeile_kurz(inst, p["gamma"])})
        out[name] = zeilen
        _log(f"V {name} fertig")
    return out


BUILDER = {"A": build_A, "B": build_B, "C": build_C, "D": build_D, "K": build_K, "Z": build_Z, "V": build_V}


def schluessel(z):
    return (z.get("reihe"), z.get("preset", ""), z["muster"], z["seed"], z["gamma"], tuple(z.get("stufen", ())), z["dmax_p"])


def vergleiche(neu, alt, struktur):
    """Abweichungen zwischen neu gerechneten und gespeicherten Zeilen (Zeit gehört nicht dazu)."""
    diffs = []
    for k, z in neu.items():
        if k not in alt:
            diffs.append(f"{k}: fehlt in der Datei")
            continue
        a = alt[k]
        if z["ok"] != a["ok"]:
            diffs.append(f"{k}: ok {z['ok']} gegen {a['ok']}")
        for f in KOSTENFELDER:
            if f in z and f in a and not math.isclose(z[f], a[f], rel_tol=1e-6, abs_tol=1e-9):
                diffs.append(f"{k}: {f} {z[f]} gegen {a[f]}")
        if struktur:
            for f in STRUKTURFELDER:
                if f in z and f in a and z[f] != a[f]:
                    diffs.append(f"{k}: {f} {z[f]} gegen {a[f]}")
    return diffs


def alle_zeilen(daten):
    """Flache Liste aller Zeilen einer Datenstruktur {serie: [zeilen]} bzw. {"V": {preset: [zeilen]}}."""
    out = []
    for serie, inhalt in daten.items():
        if serie == "meta":
            continue
        if isinstance(inhalt, dict):
            for zs in inhalt.values():
                out += zs
        else:
            out += inhalt
    return out


def pruefungen(daten):
    """(Zahl der Prüfungen, Zahl der Fehler) über alle Zeilen: bewiesen und bestätigt, Heuristik >= Optimum, Optimum <= nur 1 und <= jede Einzelstufe."""
    n = f = 0
    for z in alle_zeilen(daten):
        for ok in (z["ok"], z["c_sp"] >= z["c_opt"] - 1e-6, z["c_opt"] <= z["c1"] + 1e-6 or tuple(z.get("stufen", C.STUFEN))[0] != 1,
                   all(z["c_opt"] <= z[k] + 1e-6 for k in ("c4", "c16") if k in z)):
            n += 1
            f += 0 if ok else 1
    return n, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serie", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cheap", action="store_true")
    args = ap.parse_args()
    if args.check:
        stored = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        alt = {schluessel(z): z for z in alle_zeilen(stored)}
        neu = {}
        if args.cheap:
            for muster in C.MUSTER:
                inst = I.erzeuge_instanz(muster, C.SEED_REIHE_A, dmax=8, k=8)
                for gamma in (0.6, 1.0):
                    z = {"reihe": "A", "dmax_p": 8, **ME.zeile_voll(inst, gamma)}
                    neu[schluessel(z)] = z
            inst = I.erzeuge_instanz("gleich", C.SEED_REIHE_A, dmax=8, k=8)
            z = {"reihe": "B", "dmax_p": 8, **ME.zeile_kurz(inst, C.GAMMA_SCHEIN)}
            neu[schluessel(z)] = z
        else:
            neu_daten = {s: BUILDER[s]() for s in SERIEN}
            neu = {schluessel(z): z for z in alle_zeilen(neu_daten)}
        diffs = vergleiche(neu, alt, struktur=not args.cheap)
        print(f"GESAMT: {len(neu)} Zeilen neu gerechnet, {len(diffs)} Abweichungen")
        for d in diffs[:20]:
            print(" ", d)
        sys.exit(1 if diffs else 0)
    serien = [s for s in args.serie.split(",") if s] or list(SERIEN)
    daten = json.loads(JSON_PATH.read_text(encoding="utf-8")) if JSON_PATH.exists() else {"meta": {}}
    for s in serien:
        t0 = time.perf_counter()
        daten[s] = BUILDER[s]()
        _log(f"Serie {s}: {round(time.perf_counter() - t0)} s")
        JSON_PATH.parent.mkdir(exist_ok=True)
        JSON_PATH.write_text(json.dumps(daten, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    n, f = pruefungen({k: v for k, v in daten.items() if k != "meta"})
    daten["meta"].update(seeds_a=C.SEED_REIHE_A, seeds_c=C.SEED_REIHE_C, seeds_d=C.SEED_REIHE_D, n_instanzen=C.N_INSTANZEN, zeitgrenze_je_milp=60.0)
    JSON_PATH.write_text(json.dumps(daten, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print(f"GESAMT: {n} Prüfungen, {f} Fehler (alle Serien der Datei)")


if __name__ == "__main__":
    main()
