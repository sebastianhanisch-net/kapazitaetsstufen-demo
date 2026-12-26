# Kapazitätsstufen im Netz – Mengenrabatt und Wegwahl – Streamlit-Demo

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Das Repo gehört zu `github.com/sebastianhanisch-net/kapazitaetsstufen-demo`, die App läuft unter [sebastianhanisch-kapazitaetsstufen-demo.streamlit.app](https://sebastianhanisch-kapazitaetsstufen-demo.streamlit.app/).
Die Demo ist das erste Stück der Linie „Netzentwurf“. Sie entwirft Kapazität in einem erfundenen Netz mit zehn Orten: Kapazität gibt es nur in **Modulen** der Größen 1, 4 und 16, und ein Modul der Größe $s$ auf einer Strecke der Länge $\ell$ kostet $\ell\,s^{\gamma}$ (Mengenrabatt, wenn $\gamma < 1$).
Verglichen werden das bewiesene Optimum (MILP mit HiGHS; ein zweites Programm mit einem Fluss je Ware prüft, ob die Kapazitäten alle Waren befördern, und rechnet die Modulkosten neu), die Kürzeste-Wege-Heuristik und der Entwurf mit lauter Einheitsmodulen.

## Warum dieses Problem

Netze werden in Kapazitätsstufen ausgebaut, und große Stufen sind je Einheit billiger. Eine mögliche Faustregel daraus lautet „ab einem bestimmten Rabatt lohnt sich das Bündeln“. Die Kernfrage der Demo: **gibt es diese Schwelle, und wie verändert der Rabatt die Wahl der Strecken?**

Die Antwort in diesem Modell: Für Strecken mit Last ab 4 gibt es keine Rabattschwelle im Exponenten $\gamma$, die Schwelle liegt in der Last je Kante. Ab der Last 4 (unter $\gamma = \ln 3 / \ln 4 \approx 0{,}7925$ schon ab 3) steht in der billigsten Mischung ein Modul ab 4, auch wenn der Rabatt fast verschwindet; die Ersparnis ist dann klein. Nur bei Last 3 hängt es vom Exponenten ab, ob überhaupt ein Modul ab 4 in der billigsten Mischung steht; bei Last 1 und 2 steht für $0{,}5 \le \gamma < 1$ keines. Welche Module stehen, wechselt bei weiteren Lasten mit dem Exponenten (bei Last 9 etwa steht für $4^{\gamma} < 1 + \sqrt 2$ ein 16er, darüber ein Einheitsmodul und zwei 4er).
Mit wachsendem Rabatt (bis γ = 0,6) weicht der Entwurf des Optimums stärker von dem der Kürzeste-Wege-Heuristik ab (Muster *gleich*: gemeinsame Kanten 91 % bei $\gamma = 1$, wo gleich lange Wege den Unterschied machen, 55 % bei $\gamma = 0{,}6$); die Wege werden dabei im Mittel nur um 1 % (γ = 0,9) bis 8 % (γ = 0,6) länger (längengewichtete Last, Muster *gleich*). Beides gilt für dieses Modell (ungerichtetes Netz, teilbarer Fluss, ganzzahliger Bedarf, keine Fixkosten je Strecke); der Rabatt ist eine Modellannahme, kein Marktpreis.

## Befunde und Korrekturen gegenüber dem Plan

Die Messreihen der Demo wurden im Bau mit anderem Code neu gerechnet (nicht aus den Vormessungen übernommen). Abweichungen vom freigegebenen Plan:

* **Kantenmenge „nur 1“:** Als Vergleichsentwurf dient der deterministische Kürzeste-Wege-Entwurf (Gleichstand: weniger Kanten, dann kleinerer Vorgänger), nicht der MILP-Entwurf der Vormessung. Beispiel Zufalls-Seed 700001, Muster *gleich*, γ = 0,6: gemeinsame Kanten 4 von 7 statt 5 von 6 in der Vormessung (andere Wahl bei gleich langen Wegen). Die Mittel der gemeinsamen Kanten bei γ = 0,6 liegen bei 51 % (*senken*), 55 % (*gleich*) und 60 % (*dominant*); die Plan-Erwartung war 52 bis 64 %, *senken* liegt knapp darunter.
* **Zeitgrenze:** 10 Sekunden je MILP statt 20 (Vorgabe: höchstens 10 Sekunden je Klick). Die Hauptansicht rechnet ein MILP je Eingabe; der Knopf in Experiment 4c rechnet bis zu drei MILPs, also bis zu 30 Sekunden. Wird sie ohne Beweis erreicht, zeigt die App die beste gefundene Lösung als obere Schranke.
* **Voreinstellung „Großer Bedarf“:** Die Kategorie „spart“ traf in nur 78 von 100 Zufalls-Seeds zu (22 mal lag die Ersparnis ab 40 %). Die Voreinstellung behauptet deshalb beide Kategorien („spart“ und „spart stark“); ihre Aussage „die 16 ist die beste einzelne Stufe“ ist am Zufalls-Seed der Voreinstellung geprüft.
* **Entwurf mit festgelegter Struktur:** Statt eines Zusatzterms im Ziel (die Lücke des Lösers von 1e-6 würde ihn überdecken) wird die Struktur nach dem Lösen festgelegt: Fluss mit kleinster Gesamtlänge bei den vom Löser gewählten Kapazitäten, dann die billigste Mischung je Last mit Gleichstandsregel. Die Kosten bleiben die des MILP und sind eindeutig; bei gleich teuren Optima hängt die Kantenwahl vom Löser ab, die Kantenzahlen und Anteile gemeinsamer Kanten sind daher nur für diesen Löser und diese Version reproduzierbar.
* **Nicht übernommen:** Flusskosten je Einheit (Reihe F der Planung) und Netze mit mehr als zehn Orten (nicht nachgemessen).

## Modell

Netz mit $n = 10$ Orten auf einem ganzzahligen Gitter 0 bis 99; Strecken sind die drei nächsten Nachbarn jedes Ortes plus ein Minimalgerüst, die Länge ist der gerundete Abstand. Waren haben ganzzahligen Bedarf, einen Ursprung und ein Ziel; der Fluss darf sich teilen.
Kapazität einer Strecke = Summe der Größen der gebauten Module, gemeinsam für beide Richtungen. Es gibt drei Muster: *gleich* (zufällige Paare), *dominant* (eine Ware mit der Summe der übrigen), *senken* (ein Ursprung, jede Ware zu einem anderen Ziel).

* Ziel: $\min \sum_e \sum_s \ell_e\, s^{\gamma}\, y_{e,s}$ mit ganzzahligen $y_{e,s}$, Flusserhaltung je Ware und Kapazitätsbedingung je Strecke (alle Gleichungen im 📐-Expander der App).
* Entwurf mit lauter Einheitsmodulen: $C_1 = \sum_k d_k\,\delta(o_k, t_k)$ (kürzeste Wege), eine Formel.
* LP-Schranke $C_{\mathrm{LP}} = 16^{\gamma-1}\,C_1$ und Obergrenze der Ersparnis $1 - 16^{\gamma-1}$: eine Formel, jede Einheit kostet mindestens $16^{\gamma-1}$ je Längeneinheit.
* Schwelle in der Last: erstmals ein Modul ab 4 steht in der billigsten Mischung bei der Last $\lfloor 4^{\gamma}\rfloor + 1$ (für $\gamma < 1$; bei $\gamma = 1$ nie, weil dort ein 4er so viel kostet wie vier Einheiten und die Gleichstandsregel die Einheiten nimmt). Ab dieser Last steht für jedes $\gamma < 1$ ein Modul ab 4 darin, bei größerer Last aber nicht immer ein 4er (bei Last 16 etwa ein 16er).
* Rechenregeln der Kennzahlen (Linie „Netzentwurf“): Ersparnis = 1 − Neu ÷ Alt, Aufschlag = Alt ÷ Neu − 1, Zähleinheit Instanzen.

Handbeispiel (von Hand nachrechenbar, `tests/test_modell.py`, Daten in `tests/conftest.py`): sechs Orte 0 bis 5 mit den Strecken (0,3) Länge 2, (1,3) Länge 2, (2,3) Länge 2, (3,4) Länge 3, (4,5) Länge 2 und (0,5) Länge 6; drei Waren mit Bedarf 3, 4 und 5 von den Orten 0, 1 und 2 zum selben Ziel 5. Bei γ = 0,5 kostet das Optimum 34 (Kapazitäten 4, 4, 5, 16, 16, 0), nur Einheitsmodule 81, nur Module der Größe 4: 46, nur 16: 44, die Kürzeste-Wege-Heuristik 42, die LP-Schranke 20,25.
Die Kosten bei γ = 1, 0,999, 0,9, 0,8, 0,6 und 0,5 sind 81, 80,9224, 73,644, 64,6287, 42,1745 und 34.

## Methodik

* **Optimum:** `scipy.optimize.milp` (HiGHS), `mip_rel_gap = 0`, ein Faden (die Umgebungsvariable `OMP_NUM_THREADS` wird auf 1 gesetzt, wenn sie nicht schon gesetzt ist), ein fester Fluss je Ursprung. Nur ein Ergebnis mit Status „optimal“ heißt bewiesen (bis auf die Toleranzen von HiGHS); sonst zeigt die App „beste gefundene Lösung (obere Schranke)“.
* **Unabhängiger Prüfer:** ein Programm mit einem Fluss je Ware prüft, ob die Kapazitäten der Lösung alle Waren befördern, und rechnet die Modulkosten neu; weicht das vom Löserwert um mehr als 1e-6 relativ ab oder ist die Lösung unzulässig, zeigt die App nichts. Die Optimalität prüft er nicht, sie beruht auf dem Beweis des Lösers.
* **Billigste Mischung je Last:** Überdeckungsrechnung (dynamische Programmierung); bei gleichen Kosten die kleinere Kapazität, dann weniger Module größerer Stufen.
* **Kürzeste-Wege-Heuristik:** jede Ware auf ihrem kürzesten Weg, je Kante die billigste Mischung für die Last. Aussagen über sie gelten für diese Heuristik, nicht für die Klasse der Heuristiken.
* **Eingefrorene Reihen:** 30 Instanzen je Zelle (Zufalls-Seeds ab 700001 für die Reihen A und B, ab 720001 für C und K, ab 730001 für D), alle Optima bewiesen und vom Prüfer bestätigt (Zeitgrenze 60 Sekunden je MILP beim Erzeugen der Reihen, in der App 10 Sekunden); `tools/kst_make_tables.py` rechnet sie neu und prüft sie (`--check`, `--check --cheap` in der Test-Suite).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stehen in `tests/test_claims.py` und werden dort aus `data/kst_eingefroren.json` neu berechnet. Muster *gleich*, 8 Waren, Bedarf 1 bis 8, je 30 Instanzen, falls nichts anderes steht.

| Frage | Befund |
|---|---|
| Was sparen die Stufen (1, 4, 16)? | Mittlere Ersparnis gegenüber nur Einheitsmodulen: 0,14 % bei γ = 0,999, 27,0 % bei γ = 0,8, 52,0 % bei γ = 0,6, 61,5 % bei γ = 0,5; bei γ = 1 exakt 0. |
| Wie viel ist möglich? | Obergrenze $1 - 16^{\gamma-1}$: 67,0 % bei γ = 0,6; gemessen 52,0 % sind 78 % davon (bei γ = 0,8: 42,6 % Obergrenze, 64 % erreicht). |
| Gibt es eine Rabattschwelle im γ? | Für Strecken mit Last ab 4 nein. Bei γ = 0,999 steht in allen 30 Instanzen (je Muster) bei Bedarf 1 bis 8 ein Modul ab 4 im Optimum, die Ersparnis ist dort aber klein (0,14 % im Muster *gleich*). Bei Bedarf 1 je Ware sind es 12 von 30, bei Bedarf 1 bis 2 sind es 27 von 30, bei Bedarf 1 bis 4 sind es 30 von 30 (andere Zufalls-Seeds als bei Bedarf 1 bis 8, die Zählungen sind nicht gepaart). Es kommt auf die Last je Kante an; ob überhaupt ein Modul ab 4 darin steht, hängt nur bei Last 3 vom γ ab (Grenze γ = 0,7925); welche Module stehen, wechselt bei weiteren Lasten im γ. |
| Wie wächst die Ersparnis mit dem Rabatt? | Ungefähr linear in $1-\gamma$, zu kleinem γ hin flacher: Ersparnis ÷ (1 − γ) liegt bei 1,37 (γ = 0,999), 1,35 (γ = 0,8), 1,30 (γ = 0,6) und 1,23 (γ = 0,5); bei *dominant* fällt der Quotient von 1,88 (γ = 0,999) auf 1,33 (γ = 0,5). Die Vorhersage aus den Lasten der kürzesten Wege liegt darunter (1,32 bei γ = 0,999); das Optimum spart etwas mehr. |
| Verschiebt sich die Wegwahl? | Ja: gemeinsame Kanten von Optimum und kürzesten Wegen 91 % bei γ = 1 (gleich lange Wege), 67 % bei γ = 0,8 und 55 % bei γ = 0,6 (Muster *gleich*). Kantenzahl bei γ = 0,6: 8,3 im Optimum gegen 9,3 auf kürzesten Wegen; bei *senken* dagegen 9,2 gegen 8,3 (mehr Kanten). Bei Bedarf 1 bis 32 (γ = 0,8): 10,5 gegen 9,1 Kanten. |
| Wie gut ist die Kürzeste-Wege-Heuristik? | Aufschlag über dem Optimum bei γ = 0,6: 17,5 % (*gleich*), 12,2 % (*dominant*), 10,2 % (*senken*); bei γ = 0,9: 1,8 %, 1,1 % und 1,7 %. Sie holt im Mittel je Zelle 83 bis 95 % der Ersparnis des Optimums (γ von 0,5 bis 0,9; in einzelnen Instanzen bis herab zu 53 %). |
| Welche Einzelstufe ist die beste? | Bei Bedarf 1 bis 8: die 4 in 24 von 30 Instanzen bei γ = 0,9 und in 25 von 30 bei γ = 0,8, die 16 in 25 von 30 bei γ = 0,6 und in 28 von 30 bei γ = 0,5. Bei γ = 0,8 und Bedarf 1 bis 2 ist es die 1 (25 von 30), bei Bedarf 1 bis 32 die 16 in allen 30 Instanzen (30 von 30). |
| Was bringen mehr Stufen? | γ = 0,8, Bedarf 1 bis 8: Ersparnis 20,3 % mit (1, 4), 19,1 % mit (1, 16), 26,7 % mit (1, 4, 16) und 30,5 % mit (1, 2, 4, 8, 16). Die Stufe 64 wird bei Bedarf 1 bis 8 (γ = 0,8) in keiner der 30 Instanzen gewählt (größte Last 40, Schwelle für ein Modul 64 ist Last 49). Bei einem dominanten Strom mit Bedarf bis 16 steht die 64 in 8 von 8 Instanzen im Optimum. |
| Halten die Voreinstellungen, was sie sagen? | Geprüft an den Zufalls-Seeds 1 bis 100 (eingefroren), Treffer von 100: Netz mit Rabatt 100, Starker Rabatt 98, Schwacher Rabatt 96, Ein dominanter Strom 99, Eine Quelle viele Senken 100, Kein Rabatt 100, Wenig Verkehr 100, Kleiner Bedarf 99, Großer Bedarf 100 (Aussage „spart oder spart stark“; nur „spart“ trifft in 78 zu). Aufschlag der Heuristik ab 2 % bei „Starker Rabatt“: 94 von 100; unter 2 % bei „Schwacher Rabatt“: 100 von 100. |

## Ehrliche Grenzen

* Erfundene Netze mit **zehn Orten**; Netze mit mehr Orten sind nicht gemessen, die Rechenzeit dort nicht bekannt. Die Zeit in der Streamlit-Cloud ist nicht gemessen.
* Der Rabatt $s^{\gamma}$ ist eine Modellformel. Echte Preislisten haben Staffeln, Mindestmengen und Fixkosten je Strecke; mit Fixkosten gäbe es vermutlich zusätzlich eine Schwelle, die dieses Modell nicht hat.
* Die Befunde gelten für diese Erzeuger, Muster und Bedarfsmaßstäbe, nicht für jedes Netz. Eine Aussage „Stufe 16 ist die beste“ gilt nur für die genannten Zellen.
* Die Heuristik ist die Kürzeste-Wege-Heuristik; was für sie gilt, gilt nicht für andere Verfahren. Die Demo macht keine Güteaussage über Näherungsverfahren.
* Eine Voreinstellung zeigt ihre Kategorie in mindestens 90 von 100 Zufalls-Seeds, nicht in jedem.
* Die Kantenzahl im Optimum liegt im Mittel erst bei starkem Rabatt (γ ≤ 0,6, Muster *gleich* und *dominant*) unter der auf kürzesten Wegen; bei *senken*, bei mäßigem Rabatt (γ = 0,9 und 0,8) und bei großem Bedarf sind es im Mittel mehr oder gleich viele Kanten.
* **Literatur zu Näherungsverfahren.** Alle drei Angaben stammen aus I. Gholami, M. Hajiaghayi, *Nonuniform Buy-at-Bulk Network Design: Tight Approximation and LP Integrality Gap* ([arXiv 2611.06894](https://arxiv.org/abs/2611.06894), Vorabfassung), Abschnitt 1; die dort zitierten Originalarbeiten sind nicht selbst gelesen. *Uniform* heißt: die Tarife der Strecken unterscheiden sich nur um einen Faktor. Für uniformes Buy-at-Bulk mit nur einem gemeinsamen Ziel sind Näherungsverfahren mit konstantem Faktor bekannt (Guha, Meyerson, Munagala 2009). Für viele Paare von Start und Ziel und allgemeine konkave Streckenkosten gibt es nach Andrews (2004), sofern NP nicht in $\mathrm{ZPTIME}(n^{\mathrm{polylog}\,n})$ liegt, für kein $\varepsilon > 0$ eine polynomielle Näherung mit Faktor $O(\log^{1/4-\varepsilon} n)$ (uniform) oder $O(\log^{1/2-\varepsilon} n)$ (nicht uniform). Für ihr eigenes Modell (Module in drei festen Größen, zehn Orte) leitet die Demo daraus nichts ab.
* Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wird automatisiert (Tests, Orakel, Nachrechnung der Zahlen der Befunde-Tabelle und des Handbeispiels) und in Stichproben.

## Verifikation

- **Kern:** Überdeckungsrechnung gegen vollständige Aufzählung (fünf Stufenmengen, zehn Exponenten); Handbeispiel von Hand und gegen die Aufzählung aller Kapazitätsvektoren; Eine-Kante-Fälle gegen Aufzählung der Modulzahlen; LP-Schranke gleich Formel; Prüfer gegen die Schnittbedingung auf Zufallsvektoren.
- **Orakel:** `tests/test_oracle_kapazitaetsstufen.py`: das MILP gegen die Aufzählung auf Zufallsnetzen, gegen CP-SAT (OR-Tools, nur wenn installiert), dazu Eigenschaften (Stufen höchstens so teuer wie jede Einzelstufe, Ersparnis höchstens die Obergrenze, Heuristik mindestens das Optimum, Kosten fallen mit sinkendem γ).
- **Gegenproben „keine Rabattschwelle“:** Last 3 bei γ = 0,9 ohne Modul 4, bei γ = 0,6 mit; Bedarf 1 je Ware bei γ = 0,999; bei γ = 1 kein Modul über 1.
- **Eingefrorene Reihen:** jede Zeile bewiesen und vom Prüfer bestätigt, Eigenschaften je Zeile, Stichprobe neu gerechnet, schneller Abgleich mit dem Erzeuger (`kst_make_tables.py --check --cheap`).
- **Zahlen:** `tests/test_claims.py` rechnet jede Zahl der Befunde-Tabelle und des Handbeispiels aus den Daten neu und sucht sie im Text.
- **Voreinstellungen, Verdikte, Randfälle:** jede Kategorie der Verdikte mit einer Testeingabe (auch „nicht bewiesen“ per Ersatzergebnis, nie mit der Wanduhr), Randfälle (zwei Orte, Bedarf 0, Baum, γ = 1, Stufenmenge (1), Gleichstand).
- **Oberfläche:** AppTest-Rauchtest, Eckfall-Matrix (γ mal Muster, Waren und Bedarf an den Grenzen), Verdikt jeder Voreinstellung, Layout und Footer.

Die Testzahl und die Laufzeit stehen im Abschnitt „Tests“.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Hauptansicht und vier Experimente |
| `kst_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Voreinstellungen |
| `kst_rng.py` | Zufallsgenerator SplitMix64 (Kopie der Vorlage, Kopier-Test) |
| `kst_instanzen.py` | Erzeuger der Netze und Waren |
| `kst_module.py` | Preis eines Moduls, billigste Mischung je Last, Schwellen |
| `kst_modell.py` | MILP, Entwurf mit festgelegter Struktur |
| `kst_wege.py` | Kürzeste Wege, Entwurf mit Einheitsmodulen, Kürzeste-Wege-Heuristik |
| `kst_pruefer.py` | Unabhängiger Prüfer (Fluss je Ware) |
| `kst_kennzahlen.py` | Ersparnis, Aufschlag, Obergrenze, Kantenmengen, Lasten |
| `kst_messung.py` | Messzeilen der eingefrorenen Reihen |
| `kst_evaluation.py` | Einstellungen, Analyse einer Instanz, Auswertung der Reihen, Verdikte |
| `kst_texte.py` | Texte, Tabellen und mathematische Formulierung der App |
| `kst_layout.py` | Fester Kopf (Stylesheet) |
| `kst_presets.py` | Permalink, Voreinstellungen (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `kst_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | Lädt nach einem Update der Cloud die Hilfsmodule neu |
| `data/kst_eingefroren.json` | Eingefrorene Messzeilen (Reihen A, B, C, D, K, Z, V) |
| `tools/kst_make_tables.py` | Erzeugt und prüft die eingefrorene Datei |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Kern, Orakel, Zahlen der Befunde und des Handbeispiels, Reihen, Voreinstellungen, Verdikte, Randfälle, Oberfläche, Layout, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* Fixkosten je Strecke, Flusskosten, gerichtete Netze, mehrere Modulfamilien und Netze mit mehr als zehn Orten (nicht gemessen).
* Näherungsverfahren und Gütegarantien: die Demo zeigt Optimum und eine Heuristik, keine Güteaussage.
* PDF-Export und Download von Ergebnissen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Suite hat 203 Tests (Laufzeit: etwa 2 Minuten).

Gebaut mit Streamlit, Plotly, NumPy, SciPy (HiGHS) und pandas.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
