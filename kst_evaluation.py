"""Auswertung: Einstellungen, Analyse einer Instanz (ein MILP), Auswertung der eingefrorenen Messzeilen und die Verdikte der App.

Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`. Zahlen in den Texten kommen aus der Rechnung oder aus den
eingefrorenen Messzeilen (`data/kst_eingefroren.json`, erzeugt von `tools/kst_make_tables.py`), nie aus festen Werten im Text."""

import functools
import json
import math
from dataclasses import dataclass
from pathlib import Path

import kst_constants as C
import kst_instanzen as I
import kst_kennzahlen as KZ
import kst_messung as ME
import kst_modell as MO
import kst_module as MOD
import kst_pruefer as PR
import kst_wege as W

DATEI = Path(__file__).resolve().parent / "data" / "kst_eingefroren.json"


def zahl(x: float, nd: int = 1) -> str:
    """Zahl mit Dezimalkomma und `nd` Stellen (die Anzeige ist deutsch)."""
    return f"{x:.{nd}f}".replace(".", ",")


def prozent(x: float, nd: int = 1) -> str:
    """Anteil (0 bis 1) als Prozentzahl mit Dezimalkomma, ohne Prozentzeichen."""
    return zahl(100.0 * x, nd)


def gamma_text(gamma: float) -> str:
    """γ mit so vielen Stellen wie nötig (höchstens drei), mit Komma."""
    return f"{gamma:.3f}".rstrip("0").rstrip(".").replace(".", ",")


# ----------------------------------------------------------------------------------------------- Einstellungen und Analyse einer Instanz
@dataclass(frozen=True)
class Settings:
    gamma: float = C.DEFAULT_GAMMA
    muster: str = "gleich"
    k: int = C.DEFAULT_K
    dmax: int = C.DEFAULT_DMAX
    seed: int = C.DEFAULT_SEED

    def instanz(self):
        return I.erzeuge_instanz(self.muster, self.seed, dmax=self.dmax, k=self.k)


def preset_settings(name: str) -> Settings:
    p = C.PRESETS[name]
    return Settings(gamma=p["gamma"], muster=p["muster"], k=p["k"], dmax=p["dmax"], seed=p["seed"])


@dataclass(frozen=True)
class Analyse:
    settings: Settings
    inst: I.Instanz
    c1: float                  # C(nur 1) = Σ Bedarf · kürzester Abstand
    loesung: MO.Loesung        # Stufen (1, 4, 16)
    entwurf: object            # Entwurf (None ohne Lösung)
    pruefer: object            # vom Prüfer neu gerechneter Wert (None, wenn unzulässig oder ohne Lösung)
    bestaetigt: bool           # Löserwert und Prüferwert stimmen überein
    c_sp: float                # Kürzeste-Wege-Heuristik
    y_sp: tuple
    last_sp: tuple
    schwelle: object           # kleinste Last mit Modul > 1 in der billigsten Mischung (None bei γ = 1)

    @property
    def bewiesen(self) -> bool:
        return self.loesung.status == "optimal"

    @property
    def c_opt(self) -> float:
        return self.entwurf.kosten if self.entwurf is not None else float("nan")

    @property
    def ersparnis(self) -> float:
        return KZ.ersparnis(self.c_opt, self.c1)

    @property
    def obergrenze(self) -> float:
        return KZ.obergrenze(self.settings.gamma, C.STUFEN)

    @property
    def aufschlag(self) -> float:
        return KZ.aufschlag(self.c_sp, self.c_opt)

    @property
    def geholt(self):
        return KZ.geholte_ersparnis(self.c1, self.c_sp, self.c_opt)

    @property
    def lp(self) -> float:
        return KZ.lp_schranke(self.settings.gamma, C.STUFEN, self.c1)

    @property
    def max_last(self) -> float:
        return max(self.entwurf.last) if self.entwurf is not None else float("nan")

    @property
    def n_inst(self) -> int:
        return len(KZ.installierte_kanten(self.entwurf.y)) if self.entwurf is not None else 0

    @property
    def n_inst_sp(self) -> int:
        return len(KZ.installierte_kanten(self.y_sp))

    @property
    def hat_grosses_modul(self) -> bool:
        return self.entwurf is not None and KZ.hat_grosses_modul(self.entwurf.y, C.STUFEN)


def analysiere(settings: Settings) -> Analyse:
    """Ein MILP für die Stufen (1, 4, 16); „nur 1“, Heuristik, LP-Schranke und Obergrenze sind Formeln."""
    inst = settings.instanz()
    gamma = settings.gamma
    c1 = float(W.kosten_nur1(inst))
    c_sp, y_sp, last_sp = W.sp_heuristik(inst, gamma, C.STUFEN)
    lo = MO.loese(inst, gamma, C.STUFEN)
    ent = MO.entwurf(inst, lo) if lo.status in ("optimal", "zeitgrenze") else None
    pr = PR.pruefe_entwurf(inst, ent.y, gamma, C.STUFEN) if ent is not None else None
    ok = pr is not None and abs(pr - lo.wert) <= ME.ABWEICHUNG * max(1.0, lo.wert)
    return Analyse(settings, inst, c1, lo, ent, pr, bool(ok), c_sp, y_sp, last_sp, MOD.schwelle_gross(gamma))


def kategorie(gamma: float, c_opt: float, c1: float) -> str:
    """Kategorie des Ergebnisses im gerechneten Optimum (Grundlage der Voreinstellungsprüfung):
    „kein Rabatt“ (γ = 1), „ungenutzt“ (Ersparnis 0: kein Modul größer als 1), „wenig“ (unter 2 %), „spart“ (2 bis unter 40 %), „spart stark“ (ab 40 %)."""
    if gamma >= 1.0:
        return "kein Rabatt"
    e = KZ.ersparnis(c_opt, c1)
    if e < 1e-9:
        return "ungenutzt"
    if e < C.SCHWELLE_WENIG:
        return "wenig"
    if e < C.SCHWELLE_STARK:
        return "spart"
    return "spart stark"


# ----------------------------------------------------------------------------------------------- eingefrorene Messzeilen
@functools.lru_cache(maxsize=1)
def tabellen() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def waehle(zeilen, **kv) -> list:
    """Zeilen mit den genannten Werten (`gamma` mit Toleranz, `stufen` als Tupel)."""
    out = []
    for z in zeilen:
        gut = True
        for k, v in kv.items():
            if k == "gamma":
                gut = gut and math.isclose(z["gamma"], v, abs_tol=1e-9)
            elif k == "stufen":
                gut = gut and tuple(z["stufen"]) == tuple(v)
            else:
                gut = gut and z[k] == v
        if gut:
            out.append(z)
    return out


def beste_einzelstufe(z: dict) -> int:
    """Billigste Einzelstufe (nur 1, nur 4, nur 16) einer Zeile; bei Gleichstand (relative Abweichung unter 1e-9) die kleinere."""
    best = 1
    wert = z["c1"]
    for s, f in ((4, "c4"), (16, "c16")):
        if z[f] < wert * (1 - 1e-9):
            best, wert = s, z[f]
    return best


def zelle_voll(zeilen: list) -> dict:
    """Kennzahlen einer Zelle (ein Muster, ein γ, ein Bedarfsmaßstab) aus Zeilen von `kst_messung.zeile_voll`; Zähleinheit: Instanzen."""
    n = len(zeilen)
    gamma = zeilen[0]["gamma"]
    ers = [KZ.ersparnis(z["c_opt"], z["c1"]) for z in zeilen]
    auf = [KZ.aufschlag(z["c_sp"], z["c_opt"]) for z in zeilen]
    geh = [g for g in (KZ.geholte_ersparnis(z["c1"], z["c_sp"], z["c_opt"]) for z in zeilen) if g is not None]
    ober = KZ.obergrenze(gamma, C.STUFEN)
    m_ers, se_ers = ME.mittel_se(ers)
    einzel = {s: sum(1 for z in zeilen if beste_einzelstufe(z) == s) for s in (1, 4, 16)}
    return {
        "n": n, "gamma": gamma, "ersparnis": m_ers, "ersparnis_se": se_ers, "ersparnis_sp": ME.mittel(KZ.ersparnis(z["c_sp"], z["c1"]) for z in zeilen), "obergrenze": ober, "anteil_obergrenze": m_ers / ober if ober > 0 else float("nan"),
        "aufschlag": ME.mittel(auf), "geholt": ME.mittel(geh) if geh else float("nan"), "geholt_min": min(geh) if geh else float("nan"), "n_geholt": len(geh),
        "heuristik_optimal": sum(1 for z in zeilen if z["c_sp"] <= z["c_opt"] * (1 + 1e-9)),
        "n_inst": ME.mittel(z["n_inst"] for z in zeilen), "n_inst_1": ME.mittel(z["n_inst_1"] for z in zeilen),
        "schnitt": sum(z["schnitt"] for z in zeilen), "vereinigung": sum(z["vereinigung"] for z in zeilen),
        "anteil_schnitt": sum(z["schnitt"] for z in zeilen) / sum(z["vereinigung"] for z in zeilen),
        "last_ratio": ME.mittel(z["last_ratio"] for z in zeilen), "last_ratio_max": max(z["last_ratio"] for z in zeilen),
        "kap_last": ME.mittel(z["kap_last"] for z in zeilen),
        "einzel": einzel, "k_gross": sum(1 for z in zeilen if z["max_modul"] >= 4),
        "steigung": m_ers / (1.0 - gamma) if gamma < 1 else float("nan"),
        "alle_ok": all(z["ok"] for z in zeilen),
    }


def zelle_kurz(zeilen: list) -> dict:
    """Kennzahlen einer Zelle aus Zeilen von `kst_messung.zeile_kurz`; Zähleinheit: Instanzen."""
    n = len(zeilen)
    gamma = zeilen[0]["gamma"]
    ers = [KZ.ersparnis(z["c_opt"], z["c1"]) for z in zeilen]
    pred = [KZ.ersparnis(z["c_sp"], z["c1"]) for z in zeilen]
    m_ers, se_ers = ME.mittel_se(ers)
    m_pred = ME.mittel(pred)
    return {"n": n, "gamma": gamma, "ersparnis": m_ers, "ersparnis_se": se_ers, "vorhersage": m_pred,
            "steigung": m_ers / (1 - gamma) if gamma < 1 else float("nan"), "steigung_vorhersage": m_pred / (1 - gamma) if gamma < 1 else float("nan"),
            "vorhersage_unter_messung": sum(1 for a, b in zip(pred, ers) if a <= b + 1e-9),
            "k_gross": sum(1 for z in zeilen if z.get("max_modul", 0) >= 4), "max_last_sp": ME.mittel(z["max_last_sp"] for z in zeilen),
            "alle_ok": all(z["ok"] for z in zeilen)}


def kurve(muster: str) -> list:
    """Ersparnis-Kurve eines Musters über alle Exponenten der Reihen A und B (nach γ absteigend): Liste von Zellen (`zelle_kurz`-Form mit k_gross)."""
    t = tabellen()
    out = []
    for g in C.GAMMA_RASTER:
        quelle = t["B"] if g in (C.GAMMA_SCHEIN, 0.99, 0.95) else t["A"]
        zs = waehle(quelle, muster=muster, gamma=g)
        out.append(zelle_kurz(zs) if g in (C.GAMMA_SCHEIN, 0.99, 0.95) else {**zelle_kurz(zs), "k_gross": sum(1 for z in zs if z["max_modul"] >= 4)})
    return out


def zelle_a(muster: str, gamma: float) -> dict:
    return zelle_voll(waehle(tabellen()["A"], muster=muster, gamma=gamma))


def zelle_c(dmax: int) -> dict:
    return zelle_voll(waehle(tabellen()["C"], dmax_p=dmax))


def zelle_d(stufen: tuple) -> dict:
    """Reihe D (γ = 0,8, Muster gleich): Ersparnis, größte Last je Kante im Optimum, Zahl der Instanzen mit der größten Stufe im Optimum."""
    zs = waehle(tabellen()["D"], stufen=stufen)
    ers = [KZ.ersparnis(z["c_opt"], z["c1"]) for z in zs]
    smax = max(stufen)
    m, se = ME.mittel_se(ers)
    return {"n": len(zs), "stufen": tuple(stufen), "ersparnis": m, "ersparnis_se": se, "max_last_min": min(z["max_last"] for z in zs),
            "max_last_max": max(z["max_last"] for z in zs), "k_groesste": sum(1 for z in zs if z["max_modul"] == smax), "alle_ok": all(z["ok"] for z in zs)}


def zelle_k(dmax: int) -> dict:
    """Reihe K (kleiner Bedarf, γ = 0,999, Muster gleich): in k von n Instanzen steht ein Modul >= 4 im Optimum."""
    zs = waehle(tabellen()["K"], dmax_p=dmax)
    return {"n": len(zs), "dmax": dmax, "k_gross": sum(1 for z in zs if z["max_modul"] >= 4), "max_last_sp": ME.mittel(z["max_last_sp"] for z in zs),
            "ersparnis": ME.mittel(KZ.ersparnis(z["c_opt"], z["c1"]) for z in zs), "alle_ok": all(z["ok"] for z in zs)}


def voreinstellung_zaehlung(name: str) -> dict:
    """Zählung der Kategorien einer Voreinstellung über die Zufalls-Seeds 1 bis 100 (eingefrorene Reihe V) und der Aufschlag der Heuristik >= 2 %."""
    zs = tabellen()["V"][name]
    gamma = C.PRESETS[name]["gamma"]
    zaehl = {}
    for z in zs:
        k = kategorie(gamma, z["c_opt"], z["c1"])
        zaehl[k] = zaehl.get(k, 0) + 1
    return {"n": len(zs), "kategorien": zaehl, "erwartet": C.PRESET_ERWARTUNG[name], "treffer": sum(zaehl.get(k, 0) for k in C.PRESET_ERWARTUNG[name]),
            "aufschlag_2": sum(1 for z in zs if KZ.aufschlag(z["c_sp"], z["c_opt"]) >= 0.02), "alle_ok": all(z["ok"] for z in zs)}


# ----------------------------------------------------------------------------------------------- Verdikte (reine Funktionen: (Art, Text))
def schwelle_text(gamma: float, l: int) -> str:
    return f"4^γ = {zahl(4.0 ** gamma, 2)} < {l}"


def verdict_ersparnis(a: Analyse):
    """Kernfrage der Hauptansicht: Was sparen die Stufen in dieser Instanz? Fünf Fälle: ohne Lösung oder nicht bewiesen, γ = 1, Stufen ungenutzt, wenig Ersparnis, Ersparnis."""
    g = a.settings.gamma
    if a.entwurf is None:
        return "error", f"Der Löser hat in {zahl(C.ZEITGRENZE, 0)} s keine Lösung gefunden; ob eine existiert, ist offen. Bitte eine kleinere Instanz wählen."
    if not a.bewiesen:
        return "warning", (f"Der Löser hat das Optimum in {zahl(C.ZEITGRENZE, 0)} s nicht bewiesen: gezeigt ist die beste gefundene Lösung, eine obere Schranke der Kosten. "
                           f"Die Ersparnis von mindestens {prozent(a.ersparnis)} % ist daher eine Untergrenze.")
    if not a.bestaetigt:
        return "error", "Der unabhängige Prüfer bestätigt den Wert des Lösers nicht: das Ergebnis wird nicht angezeigt."
    if g >= 1.0:
        return "info", ("Exponent γ = 1: ein Modul der Größe s kostet genau so viel wie s Einheitsmodule, es gibt keinen Rabatt. "
                        "Die Ersparnis ist exakt 0, und der Entwurf besteht aus Einheitsmodulen auf kürzesten Wegen.")
    if not a.hat_grosses_modul:
        l = a.schwelle
        return "info", (f"Stufen ungenutzt: im gerechneten Optimum steht kein Modul größer als 1. Ein Modul der Größe 4 ersetzt Einheitsmodule erst ab einer Last von {l} Einheiten "
                        f"je Kante ({schwelle_text(g, l)}); die größte Last dieser Instanz ist {zahl(a.max_last, 1)}.")
    if a.ersparnis < C.SCHWELLE_WENIG:
        return "info", (f"Wenig Ersparnis: {prozent(a.ersparnis)} % gegenüber nur Einheitsmodulen (Kosten {zahl(a.c_opt)} statt {zahl(a.c1)}). Bei γ = {gamma_text(g)} kann kein Entwurf "
                        f"mehr als {prozent(a.obergrenze)} % sparen; es gibt Module ab Last {a.schwelle}, aber der Rabatt ist klein.")
    return "success", (f"Die Stufen sparen {prozent(a.ersparnis)} % gegenüber nur Einheitsmodulen (Kosten {zahl(a.c_opt)} statt {zahl(a.c1)}); {a.n_inst} Kanten sind installiert, "
                       f"auf den kürzesten Wegen wären es {a.n_inst_sp}. Obergrenze bei γ = {gamma_text(g)}: {prozent(a.obergrenze)} %, erreicht sind "
                       f"{prozent(a.ersparnis / a.obergrenze, 0)} % davon.")


def verdict_schwelle(a: Analyse, klein: list, z999: list):
    """Experiment 2, Kernaussage „keine Rabattschwelle im γ, sondern in der Last je Kante“. Drei Fälle: γ = 1; Eigeninstanz ohne großes Modul (Last unter der Schwelle); sonst die Messung.
    `klein`: Zellen der Reihe K (Bedarf 1 bis dmax bei γ = 0,999), `z999`: Zellen der Reihe B (γ = 0,999) des gewählten Musters."""
    g = a.settings.gamma
    k1 = klein[0]
    if g >= 1.0:
        return "info", ("γ = 1: kein Rabatt, es gibt keine Last, ab der ein Modul größer als 1 sich lohnt; das Verhältnis der Preise je Einheit ist überall 1. "
                        "Die Schwelle in der Last gibt es erst für γ < 1.")
    l = a.schwelle
    if a.entwurf is not None and a.bewiesen and not a.hat_grosses_modul:
        return "info", (f"Hier lohnt kein größeres Modul: Ein Modul der Größe 4 ist erst ab der Last {l} je Kante billiger als Einheitsmodule ({schwelle_text(g, l)}), die größte Last im Optimum dieser Instanz ist "
                        f"{zahl(a.max_last, 1)}. Kleinerer Verkehr oder weniger Waren erzeugen diesen Fall auch bei kleinem γ.")
    zz = z999[0] if isinstance(z999, list) else z999
    return "success", (f"Für Strecken mit Last ab 4 gibt es keine Rabattschwelle im Exponenten: Ab der Last {l} je Kante steht in der billigsten Mischung ein Modul ab 4 ({schwelle_text(g, l)}; unter γ = 0,7925 schon ab 3). "
                       f"Bei γ = 0,999, also fast ohne Rabatt, steht in {zz['k_gross']} von {zz['n']} Instanzen mit Bedarf 1 bis 8 ein Modul ab 4 im Optimum (die Ersparnis ist dort klein), "
                       f"bei Bedarf 1 je Ware nur in {k1['k_gross']} von {k1['n']}. Entscheidend ist die Last je Kante, nicht der Rabatt.")


def verdict_steigung(muster: str, z: list):
    """Experiment 2: die Ersparnis wächst ungefähr linear in 1 − γ, zu kleinem γ hin flacher. Die Vorhersage aus den Lasten der kürzesten Wege ist eine Untergrenze (zwei Fälle: Messung über der Vorhersage / gleich)."""
    zz = z[0] if isinstance(z, list) else z
    abstand = zz["steigung"] - zz["steigung_vorhersage"]
    return "info", (f"Muster „{muster}“, γ = 0,999 (je {zz['n']} Instanzen): Die Ersparnis ist {prozent(zz['ersparnis'], 2)} %, das sind {zahl(zz['steigung'], 2)} je Einheit von 1 − γ. "
                    f"Die Vorhersage aus den Lasten der kürzesten Wege ergibt {zahl(zz['steigung_vorhersage'], 2)}"
                    + (f"; die Messung liegt um {zahl(abstand, 2)} darüber, weil das Optimum unter gleich langen Wegen die Last bündelt." if abstand > 0.005 else "; Messung und Vorhersage stimmen überein.")
                    + f" Die Vorhersage liegt in {zz['vorhersage_unter_messung']} von {zz['n']} Instanzen nicht über der Messung (Untergrenze).")


def verdict_kanten(a: Analyse):
    """Experiment 3, Kantenmenge: drei Fälle (Kantenzahl gleich ±1: Menge verschoben; weniger Kanten; mehr Kanten). Keine allgemeine Aussage: nur diese Instanz."""
    if a.entwurf is None:
        return "error", "Ohne Lösung gibt es keinen Entwurf zum Vergleichen."
    schnitt, verein = KZ.kantenmenge(a.entwurf.y, a.y_sp)
    d = a.n_inst - a.n_inst_sp
    teil = f"Gemeinsame Kanten: {schnitt} von {verein} insgesamt verwendeten ({prozent(schnitt / verein, 0) if verein else '–'} %)."
    if a.settings.gamma >= 1.0:
        if schnitt == verein:
            return "info", f"γ = 1: kein Rabatt, der Entwurf nimmt Einheitsmodule auf kürzesten Wegen; in dieser Instanz verwenden beide Entwürfe dieselben {a.n_inst} Kanten. {teil}"
        return "info", (f"γ = 1: kein Rabatt, der Entwurf nimmt Einheitsmodule auf kürzesten Wegen. Gleich lange Wege können verschieden gewählt werden: im Optimum sind {a.n_inst} Kanten installiert, "
                        f"auf den kürzesten Wegen {a.n_inst_sp}, und die Kantenmengen unterscheiden sich in dieser Instanz. {teil}")
    if abs(d) <= 1:
        return "info", f"In dieser Instanz sind im Optimum {a.n_inst} Kanten installiert, auf den kürzesten Wegen {a.n_inst_sp}: die Zahl ändert sich kaum, die Auswahl der Kanten schon. {teil}"
    if d < 0:
        return "info", f"In dieser Instanz sind im Optimum {a.n_inst} Kanten installiert, auf den kürzesten Wegen {a.n_inst_sp}: weniger. {teil}"
    return "info", f"In dieser Instanz sind im Optimum {a.n_inst} Kanten installiert, auf den kürzesten Wegen nur {a.n_inst_sp}: mehr, weil Umwege vorhandene Kanten auslasten. {teil}"


def verdict_heuristik(a: Analyse, z: dict | None):
    """Experiment 3, Heuristik gegen Optimum: zwei Fälle (Heuristik trifft das Optimum / Aufschlag) und der Mittelwert über die eingefrorenen 30 Instanzen, wenn die Zelle vorliegt.
    Aussage nur für diese Heuristik (kürzeste Wege plus billigste Mischung je Kante), nicht für die Methodenklasse."""
    if a.entwurf is None:
        return "error", "Ohne Lösung gibt es keinen Vergleich."
    gleich = a.c_sp <= a.c_opt * (1 + 1e-9)
    kopf = (f"Die Kürzeste-Wege-Heuristik trifft hier das Optimum (Kosten {zahl(a.c_sp)})." if gleich
            else f"Die Kürzeste-Wege-Heuristik kostet {zahl(a.c_sp)}, das sind {prozent(a.aufschlag)} % über dem {'Optimum' if a.bewiesen else 'besten gefundenen Entwurf'} "
                 f"({zahl(a.c_opt)}); sie holt {prozent(a.geholt, 0) if a.geholt is not None else '–'} % der Ersparnis des Optimums.")
    if z is None:
        return ("success" if gleich else "info"), kopf + " Das gilt nur für diese Heuristik, nicht für die ganze Klasse der Verfahren."
    return ("success" if gleich else "info"), (kopf + f" Im Mittel über {z['n']} Instanzen (Muster {a.settings.muster}, γ = {gamma_text(z['gamma'])}): Aufschlag {prozent(z['aufschlag'])} %, "
                                              f"{prozent(z['geholt'], 0)} % der Ersparnis des Optimums geholt, optimal in {z['heuristik_optimal']} von {z['n']}. "
                                              "Das gilt nur für diese Heuristik, nicht für die ganze Klasse der Verfahren.")


def verdict_einzelstufe(zg: list, zc: list):
    """Experiment 4a: welche Einzelstufe (nur 1, nur 4, nur 16) ist je Zelle am billigsten? Zwei Fälle: sie wechselt / sie bleibt gleich. Zähleinheit: Instanzen je Zelle."""
    def vorn(z):
        return max((1, 4, 16), key=lambda s: (z["einzel"][s], -s))

    stufen = {vorn(z) for z in zg + zc}
    teile_g = [f"γ = {gamma_text(z['gamma'])}: {vorn(z)} ({z['einzel'][vorn(z)]} von {z['n']})" for z in zg]
    teile_c = [f"Bedarf 1 bis {d}: {vorn(z)} ({z['einzel'][vorn(z)]} von {z['n']})" for d, z in zip(C.DMAX_RASTER, zc)]
    if len(stufen) > 1:
        return "success", ("Die beste einzelne Stufe wechselt. Je Rabattexponent (Bedarf 1 bis 8): " + "; ".join(teile_g) + ". Je Bedarfsmaßstab (γ = 0,8): " + "; ".join(teile_c) + ".")
    s = stufen.pop()
    return "info", f"In allen gezeigten Zellen ist die Einzelstufe {s} am billigsten (je {zg[0]['n']} Instanzen)."


def fuenf_gegen_drei() -> dict:
    """Reihe D: Ersparnis der Stufen (1,2,4,8,16) und (1,4,16) im Mittel und Abstand."""
    z5, z3 = zelle_d((1, 2, 4, 8, 16)), zelle_d((1, 4, 16))
    return {"fuenf": z5["ersparnis"], "drei": z3["ersparnis"], "differenz": z5["ersparnis"] - z3["ersparnis"], "n": z5["n"]}


def verdict_stufenmengen(zd: list, f: dict):
    """Experiment 4b: zwei Fälle: fünf Stufen sparen mehr als drei / kein erkennbarer Unterschied (Abstand unter 0,5 Prozentpunkten). Mittel über die Instanzen der Reihe D."""
    if f["differenz"] < 0.005:
        return "info", f"Die fünf Stufen (1, 2, 4, 8, 16) sparen im Mittel {prozent(f['fuenf'])} %, die drei (1, 4, 16) {prozent(f['drei'])} %: kein erkennbarer Unterschied."
    return "success", (f"Fünf Stufen (1, 2, 4, 8, 16) sparen im Mittel {prozent(f['fuenf'])} % gegenüber nur Einheitsmodulen, drei Stufen (1, 4, 16) {prozent(f['drei'])} % "
                       f"(γ = 0,8, Bedarf 1 bis 8, Muster gleich, {f['n']} Instanzen). Eine Obermenge von Stufen kostet nie mehr, weil jede Lösung der kleineren Menge auch zur größeren gehört.")


def verdict_64(zd: list):
    """Experiment 4b: Stufe 64: zwei Fälle (wird nicht gewählt: größte Last unter der Schwelle / wird gewählt)."""
    z = next(x for x in zd if x["stufen"] == (1, 4, 16, 64))
    schw = MOD.erste_last_mit_modul(0.8, (1, 4, 16, 64), 64)
    if z["k_groesste"] == 0:
        return "info", (f"Die 64 wird in keiner dieser {z['n']} Instanzen gewählt: die größte Last je Kante im Optimum ist höchstens {zahl(z['max_last_max'], 0)}, die Schwelle für ein Modul 64 liegt bei Last {schw} "
                        f"(γ = 0,8). Bei größerem Bedarf wird die 64 gewählt, siehe die Tests.")
    return "success", f"Die 64 steht in {z['k_groesste']} von {z['n']} Instanzen im Optimum (größte Last bis {zahl(z['max_last_max'], 0)}, Schwelle {schw})."


def _kosten_zeile(e):
    lo, ent, pr = e
    return lo.status, (ent.kosten if ent is not None else float("nan")), pr


def verdict_eigene(a: Analyse, stufen: tuple, e: tuple, e4: tuple, e16: tuple):
    """Experiment 4c: eigene Stufenmenge für diese Instanz; Fälle: nicht bewiesen / Prüfer widerspricht / gleich viel wie (1,4,16) / billiger / teurer als (1,4,16)."""
    status, c, pr = _kosten_zeile(e)
    if e[1] is None:
        return "error", "Für diese Stufenmenge hat der Löser keine Lösung gefunden."
    if status != "optimal":
        return "warning", f"Das Optimum der Stufenmenge {stufen} ist in {zahl(C.ZEITGRENZE, 0)} s nicht bewiesen: Kosten {zahl(c)} sind eine obere Schranke."
    if pr is None or abs(pr - e[0].wert) > ME.ABWEICHUNG * max(1.0, e[0].wert):
        return "error", "Der unabhängige Prüfer bestätigt den Wert des Lösers nicht."
    ref = a.c_opt
    teile = "; ".join(f"{name} {zahl(w)}" for name, w in (("nur 1", a.c1), ("nur 4", e4[0].wert if e4[1] is not None else float('nan')), ("nur 16", e16[0].wert if e16[1] is not None else float('nan'))))
    if abs(c - ref) <= 1e-7 * max(1.0, ref):
        return "info", f"Die Stufen {stufen} kosten {zahl(c)}, genauso viel wie (1, 4, 16). Zum Vergleich: {teile}."
    if c < ref:
        return "success", f"Die Stufen {stufen} kosten {zahl(c)}, das sind {prozent(1 - c / ref)} % weniger als (1, 4, 16) ({zahl(ref)}). Zum Vergleich: {teile}."
    return "info", f"Die Stufen {stufen} kosten {zahl(c)}, das sind {prozent(c / ref - 1)} % mehr als (1, 4, 16) ({zahl(ref)}). Zum Vergleich: {teile}."
