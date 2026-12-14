"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Voreinstellungen (Presets).

Das Modell (Network Loading mit Kapazitätsstufen): ungerichtetes Netz, je Kante ganzzahlige Modulzahlen, Modulgrößen 1, 4, 16; ein Modul der Größe s kostet
Länge · s^γ, es gibt keine Fixkosten je Modul oder Kante; die Waren sind teilbar, der Bedarf ist ganzzahlig. γ ist ein Modell, kein Marktpreis."""

N_KNOTEN = 10                       # Orte je Netz (feste Annahme; n = 11 und 12 sind nicht gemessen)
STUFEN = (1, 4, 16)                 # Modulgrößen der Hauptansicht
STUFEN_WAHL = (1, 2, 4, 8, 16, 32, 64)   # Auswahl für Experiment 4 (die Stufe 1 ist immer dabei)
MAX_STUFEN = 5                      # höchstens fünf Stufen in Experiment 4
MUSTER = ("gleich", "dominant", "senken")
MUSTER_TEXT = {
    "gleich": "gleich: zufällige Paare von Orten",
    "dominant": "dominant: ein Strom mit der Hälfte des Bedarfs",
    "senken": "senken: ein Ursprung, viele Senken",
}

GAMMA_MIN, GAMMA_MAX, GAMMA_STEP, DEFAULT_GAMMA = 0.5, 1.0, 0.01, 0.8
K_MIN, K_MAX, DEFAULT_K = 2, 8, 8          # Zahl der Waren (bei „senken“: Zahl der Senken)
DMAX_MIN, DMAX_MAX, DEFAULT_DMAX = 1, 32, 8   # Bedarf je Ware liegt gleichverteilt in 1..dmax
SEED_MAX, DEFAULT_SEED = 999999, 35
GITTER = 100                        # die Orte liegen auf dem ganzzahligen Gitter 0 bis 99
K_NACHBARN = 3                      # Kanten: symmetrisierte 3 nächste Nachbarn plus ein Minimalgerüst

ZEITGRENZE = 10.0                   # Sekunden je MILP in der App; ohne Beweis heißt das Ergebnis „beste gefundene Lösung“ (obere Schranke)
TOL = 1e-9                          # Toleranz beim Vergleich von Kosten
SCHWELLE_WENIG = 0.02               # Ersparnis unter 2 % heißt „wenig“
SCHWELLE_STARK = 0.40               # Ersparnis ab 40 % heißt „spart stark“
GAMMA_SCHEIN = 0.999                # „Fast kein Rabatt“ (Reihe B und Steigung)

# Feste Zufalls-Seeds der eingefrorenen Messreihen: Abstimm-Seeds (ab 9000) und Mess-Seeds (ab 100000) getrennt von den Zufalls-Seeds der Oberfläche (1 bis 100).
SEED_REIHE_A = 700001               # Reihe A und B: 3 Muster x 30 Instanzen
SEED_REIHE_C = 720001               # Reihe C (Bedarfsmaßstab) und kleiner Bedarf
SEED_REIHE_D = 730001               # Reihe D (Stufenmengen)
N_INSTANZEN = 30
VOREINST_SEEDS = tuple(range(1, 101))   # Zufalls-Seeds der Voreinstellungsprüfung (eingefroren, nicht im CI gerechnet)
VOREINST_MIN = 0.90                 # tauglich = Kategorie in mindestens 90 % der Seeds

GAMMA_RASTER = (1.0, 0.999, 0.99, 0.95, 0.9, 0.8, 0.6, 0.5)   # Raster der Ersparnis-Kurve (Experiment 2)
GAMMA_TABELLE = (0.9, 0.8, 0.6, 0.5)                          # Spalten der Tabellen (Reihe A)
DMAX_RASTER = (2, 4, 8, 16, 32)                               # Bedarfsmaßstab (Reihe C)
DMAX_KLEIN = (1, 2, 4, 8)                                     # kleiner Bedarf bei γ = 0,999
STUFENMENGEN = ((1, 4), (1, 16), (1, 4, 16), (1, 2, 4, 8, 16), (1, 4, 16, 64))   # Reihe D

COLOR_KANTE = "#9aa0a6"
COLOR_GROSS = "#2F6B65"
COLOR_KNOTEN = "#33414e"
COLOR_OPT = "#2F6B65"
COLOR_SP = "#c4571a"
COLOR_NUR1 = "#4c78a8"
COLOR_BAND = "rgba(47,107,101,0.18)"
MUSTER_FARBE = {"gleich": "#2F6B65", "dominant": "#c4571a", "senken": "#4c78a8"}
STUFEN_FARBE = {1: "#9aa0a6", 2: "#bcd0cc", 4: "#5b9c8f", 8: "#3b7f73", 16: "#2F6B65", 32: "#1d4a45", 64: "#10302d"}

# Voreinstellungen. Jede nennt ihre Aussage (`PRESET_ERWARTUNG`), die `tools/kst_make_tables.py` in den Zufalls-Seeds 1 bis 100 prüft
# und `tests/test_presets.py` am Seed der Voreinstellung.
DEFAULT_PRESET = "Netz mit Rabatt (Voreinstellung)"
PRESETS = {
    DEFAULT_PRESET: {"gamma": 0.8, "muster": "gleich", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Starker Rabatt": {"gamma": 0.6, "muster": "gleich", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Schwacher Rabatt": {"gamma": 0.99, "muster": "gleich", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Ein dominanter Strom": {"gamma": 0.8, "muster": "dominant", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Eine Quelle, viele Senken": {"gamma": 0.8, "muster": "senken", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Kein Rabatt": {"gamma": 1.0, "muster": "gleich", "k": 8, "dmax": 8, "seed": DEFAULT_SEED},
    "Wenig Verkehr": {"gamma": 0.9, "muster": "gleich", "k": 3, "dmax": 1, "seed": DEFAULT_SEED},
    "Kleiner Bedarf": {"gamma": 0.8, "muster": "gleich", "k": 8, "dmax": 2, "seed": DEFAULT_SEED},
    "Großer Bedarf": {"gamma": 0.8, "muster": "gleich", "k": 8, "dmax": 32, "seed": DEFAULT_SEED},
}
# Kategorie des Entwurfs im gerechneten Optimum, die der Name der Voreinstellung behauptet (Definition in kst_evaluation.kategorie).
PRESET_ERWARTUNG = {
    DEFAULT_PRESET: ("spart",),
    "Starker Rabatt": ("spart stark",),
    "Schwacher Rabatt": ("wenig",),
    "Ein dominanter Strom": ("spart",),
    "Eine Quelle, viele Senken": ("spart",),
    "Kein Rabatt": ("kein Rabatt",),
    "Wenig Verkehr": ("ungenutzt",),
    "Kleiner Bedarf": ("spart",),
    "Großer Bedarf": ("spart", "spart stark"),   # die Ersparnis liegt nahe der Grenze 40 %: beide Kategorien gelten
}
PRESET_HELP = {
    DEFAULT_PRESET: "Gleich verteilte Paare, Rabattexponent 0,8, Bedarf 1 bis 8: ein Netz mit Mengenrabatt, in dem Stufen merklich sparen.",
    "Starker Rabatt": "Rabattexponent 0,6: große Module sind je Einheit viel billiger. Die Ersparnis ist groß, und die Wegwahl verschiebt sich.",
    "Schwacher Rabatt": "Rabattexponent 0,99: fast kein Rabatt. Die Ersparnis ist klein, aber nicht null.",
    "Ein dominanter Strom": "Ein Strom mit der Hälfte des Gesamtbedarfs, dazu sieben kleine: die Last konzentriert sich auf wenige Kanten.",
    "Eine Quelle, viele Senken": "Ein Ursprung, acht Senken: die kürzesten Wege bilden einen Baum, nahe dem Ursprung laufen alle Waren zusammen.",
    "Kein Rabatt": "Exponent 1: ein Modul der Größe s kostet genau s mal so viel wie ein Einheitsmodul. Die Ersparnis ist exakt null.",
    "Wenig Verkehr": "Drei Waren mit Bedarf 1, Exponent 0,9: keine Kante nimmt vier Einheiten auf, Stufen bleiben ungenutzt.",
    "Kleiner Bedarf": "Bedarf 1 bis 2 je Ware, Exponent 0,8: wenig Last je Kante, die 16 ist hier nicht die beste einzelne Stufe.",
    "Großer Bedarf": "Bedarf 1 bis 32 je Ware, Exponent 0,8: die Last je Kante wächst, die 16 ist die beste einzelne Stufe.",
}
