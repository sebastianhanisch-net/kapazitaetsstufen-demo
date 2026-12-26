"""Texte und Tabellen der App (Einleitungen, Kästen, Grenzen, mathematische Formulierung). Zahlen stammen aus der Rechnung oder aus den eingefrorenen Messzeilen."""

import pandas as pd

import kst_constants as C
import kst_evaluation as E
import kst_kennzahlen as KZ
import kst_module as MOD

EINLEITUNG = """\
Kapazität im Netz gibt es hier nur in **Modulen** der Größen 1, 4 und 16, und größere Module sind je Einheit billiger: ein Modul der Größe $s$ auf einer Strecke der Länge $\\ell$ kostet $\\ell\\, s^{\\gamma}$.
Die Demo zeigt an erfundenen Netzen mit zehn Orten: für Strecken mit Last ab 4 gibt es **keine Rabattschwelle im Exponenten $\\gamma$, die Schwelle liegt in der Last je Kante**. Ab der Last 4 (unter $\\gamma = \\ln 3 / \\ln 4 \\approx 0{,}7925$ schon ab 3) steht in der billigsten Mischung ein Modul ab 4, auch wenn der Rabatt fast verschwindet; die Ersparnis ist dann klein.
Mit wachsendem Rabatt (bis $\\gamma = 0{,}6$) weicht der Entwurf des Optimums stärker von den kürzesten Wegen ab; ein Teil des Unterschieds entsteht schon ohne Rabatt, weil gleich lange Wege verschieden gewählt werden können. Das gilt für dieses Modell (ungerichtetes Netz, teilbarer Fluss, ganzzahliger Bedarf, keine Fixkosten je Strecke); der Rabatt ist eine Modellannahme, kein Marktpreis."""

FALLE_EINLEITUNG = """\
Eine naheliegende Vorstellung lautet: *ab einem bestimmten Rabatt lohnt sich das Bündeln.* Die Kurve zeigt die mittlere Ersparnis der Stufen gegen den Rabatt $1-\\gamma$ (30 eingefrorene Instanzen je Muster, Zufalls-Seeds ab 700001);
Ihre Instanz steht als Punkt dabei. Die Kurve setzt bei $\\gamma = 1$ bei null an und steigt ohne Sprung. Wo ein Modul ab 4 erscheint, entscheidet die Last je Kante."""

ENTWURF_EINLEITUNG = """\
Zwei Entwürfe für dieselbe Instanz: das **Optimum** mit den Stufen (bewiesen, ein MILP) und die **Kürzeste-Wege-Heuristik**: jede Ware nimmt ihren kürzesten Weg, jede Kante bekommt die billigste Mischung für ihre Last.
Der Vergleich zeigt, was der Rabatt an der Wegwahl ändert. Er gilt für diese Heuristik, nicht für die ganze Klasse der Heuristiken."""

ENTWURF_MITTEL_CAPTION = ("Mittel über 30 eingefrorene Instanzen je Zeile (Zufalls-Seeds ab 700001, Bedarf 1 bis 8, 8 Waren). Kanten: im Mittel je Instanz installierte Kanten; "
                          "gemeinsam: Anteil der Kanten, die beide Entwürfe verwenden (Summe der Schnittmengen ÷ Summe der Vereinigungen); Last-Verhältnis: längengewichtete Gesamtlast des Optimums ÷ der kürzesten Wege. "
                          "Aufschlag = Kosten der Heuristik ÷ Kosten des Optimums − 1; geholt = Anteil der Ersparnis des Optimums, den die Heuristik holt.")

STUFEN_EINLEITUNG = """\
Welche Stufen soll man anbieten? Die Antwort hängt vom Rabatt und vom Bedarf ab. Teil a zeigt, wie oft jede einzelne Stufe (nur 1, nur 4, nur 16) der billigste Entwurf ist,
Teil b vergleicht Stufenmengen, Teil c rechnet eine eigene Menge für Ihre Instanz."""

GRENZEN = """\
**Annahmen des Modells.** Ungerichtetes Netz mit zehn Orten auf einem ganzzahligen Gitter (Strecke = die nächsten drei Nachbarn plus ein Minimalgerüst, Länge = gerundeter Abstand), erfundene Orte ohne Bezug zu einem echten Netz. Der Bedarf jeder Ware ist ganzzahlig; der Fluss darf sich auf mehrere Wege teilen (Waren sind teilbar). Ein Modul der Größe $s$ kostet $\\ell\\, s^{\\gamma}$; es gibt keine Fixkosten je Strecke. Kapazität steht je Strecke für beide Richtungen zusammen (die Summe beider Richtungen darf die Kapazität nicht übersteigen).

**Was die Zahlen bedeuten.** Die Mittel der Experimente 2 bis 4 stammen aus eingefrorenen Reihen mit je 30 Instanzen (Zufalls-Seeds ab 700001, 720001 und 730001); sie gelten für diese Erzeuger, Muster und Bedarfsmaßstäbe und sind keine Aussage über jedes Netz. Die Aussagen der Voreinstellungen sind an den Zufalls-Seeds 1 bis 100 geprüft.

**Rechenzeit und Beweis.** Je Eingabe läuft in der Hauptansicht ein MILP (HiGHS) mit einer Zeitgrenze von zehn Sekunden; der Knopf in Experiment 4c rechnet bis zu drei MILPs mit je zehn Sekunden. Wird das Optimum in dieser Zeit nicht bewiesen, zeigt die App die beste gefundene Lösung als obere Schranke und sagt es. Bei jeder angezeigten Lösung prüft ein zweites, unabhängiges Verfahren (Fluss je Ware als Programm), ob die Kapazitäten alle Waren befördern, und rechnet die Modulkosten neu; weicht der Wert ab oder ist die Lösung unzulässig, zeigt die App das Ergebnis nicht. Die Optimalität prüft es nicht.

**Gleichstand.** Bei $\\gamma = 0{,}5$ und $\\gamma = 1$ gibt es gleich teure Mischungen; die Demo wählt dann die kleinere Kapazität, dann weniger große Module. Gleiche Kosten heißen nicht gleiche Struktur.

**Bekannte Grenzen.** Netze mit mehr als zehn Orten sind nicht gemessen. Die Heuristik ist eine Kürzeste-Wege-Heuristik; was für sie gilt, gilt nicht für andere Verfahren. Die Zeit in der Streamlit-Cloud ist nicht gemessen. Preise folgen einer Modellformel, echte Preislisten haben Staffeln, Mindestmengen und Fixkosten. Die Demo zeigt ein Optimum und eine Heuristik, keine Gütegarantie; was zu Näherungsverfahren in der Literatur steht, ist im README mit der gelesenen Quelle genannt."""


def obergrenze_kasten(a) -> str:
    g = a.settings.gamma
    if g >= 1.0:
        return "**Obergrenze der Ersparnis:** bei $\\gamma = 1$ ist $1 - 16^{\\gamma-1} = 0$, kein Entwurf spart etwas; die LP-Schranke ist gleich $C(\\text{nur }1)$."
    teil = (f"{E.prozent(a.ersparnis / a.obergrenze, 0)} % davon" if a.obergrenze > 0 and a.entwurf is not None else "–")
    return (f"**Obergrenze der Ersparnis:** kein Entwurf mit den Stufen (1, 4, 16) spart bei γ = {E.gamma_text(g)} mehr als $1 - 16^{{\\gamma-1}}$ = {E.prozent(a.obergrenze)} % "
            f"(jede Einheit kostet mindestens $16^{{\\gamma-1}}$ je Längeneinheit). Gerechnet: {E.prozent(a.ersparnis)} % = {teil}. "
            f"LP-Schranke (stetige Modulzahlen, Formel $16^{{\\gamma-1}}\\cdot C(\\text{{nur }}1)$): {E.zahl(a.lp)}; die Kosten des Optimums liegen bei {E.zahl(a.c_opt)}.")


def falle_caption() -> str:
    return ("Jeder Punkt: Mittel über 30 Instanzen des Musters (Bedarf 1 bis 8, 8 Waren); die Streifen zeigen den Standardfehler des Mittels. Gestrichelte Linie: die Obergrenze $1 - 16^{\\gamma-1}$ (Rand der möglichen Ersparnis). "
            "Ihre Instanz (Punkt) liegt nicht auf der Kurve, weil sie eine einzelne Instanz ist.")


def entwurf_tabelle(a) -> pd.DataFrame:
    """Kennzahlen der beiden Entwürfe dieser Instanz (Zeilen: Kennzahl, Spalten: Optimum, Kürzeste Wege)."""
    inst = a.inst
    e = a.entwurf
    sp = a.y_sp
    schnitt, verein = KZ.kantenmenge(e.y, sp)
    kap_sp = [sum(z * s for z, s in zip(row, C.STUFEN)) for row in sp]
    return pd.DataFrame({
        "Kennzahl": ["Kosten", "Installierte Kanten", "Gemeinsame Kanten", "Größtes Modul", "Längengewichtete Last", "Last gegenüber den kürzesten Wegen", "Kapazität ÷ Last"],
        "Optimum mit Stufen": [E.zahl(a.c_opt), str(a.n_inst), f"{schnitt} von {verein}", str(KZ.groesstes_modul(e.y, C.STUFEN)), E.zahl(KZ.gewichtete_last(inst, e.last)),
                               E.zahl(KZ.last_verhaeltnis(inst, e.last, a.last_sp), 3), E.zahl(KZ.kapazitaet_je_last(inst, e.kap, e.last), 3)],
        "Kürzeste Wege + Stufen": [E.zahl(a.c_sp), str(a.n_inst_sp), f"{schnitt} von {verein}", str(KZ.groesstes_modul(sp, C.STUFEN)), E.zahl(KZ.gewichtete_last(inst, a.last_sp)),
                                   "1,000", E.zahl(KZ.gewichtete_kapazitaet(inst, kap_sp) / KZ.gewichtete_last(inst, a.last_sp), 3) if KZ.gewichtete_last(inst, a.last_sp) > 0 else "–"],
    })


def entwurf_mittel_tabelle() -> pd.DataFrame:
    """Reihe A: je Muster und γ die Mittel über 30 Instanzen."""
    zeilen = []
    for m in C.MUSTER:
        for g in C.GAMMA_TABELLE:
            z = E.zelle_a(m, g)
            zeilen.append({
                "Muster": m, "γ": E.gamma_text(g), "Ersparnis Optimum": E.prozent(z["ersparnis"]) + " %", "Obergrenze": E.prozent(z["obergrenze"]) + " %",
                "Kanten Optimum": E.zahl(z["n_inst"]), "Kanten kürzeste Wege": E.zahl(z["n_inst_1"]), "gemeinsame Kanten": E.prozent(z["anteil_schnitt"], 0) + " %",
                "Last-Verhältnis": E.zahl(z["last_ratio"], 3), "Aufschlag Heuristik": E.prozent(z["aufschlag"]) + " %", "geholt": E.prozent(z["geholt"], 0) + " %",
                "Heuristik optimal": f"{z['heuristik_optimal']} von {z['n']}",
            })
    return pd.DataFrame(zeilen)


def eigene_tabelle(a, stufen, e, e4, e16) -> pd.DataFrame:
    """Eine Zeile je Stufenmenge für diese Instanz (nur 1, nur 4, nur 16, eigene Menge, (1,4,16))."""
    zeilen = []
    def zeile(name, stufenmenge, tripel):
        lo, ent, pr = tripel
        if ent is None:
            zeilen.append({"Stufen": name, "Kosten": "–", "Ersparnis gegen nur 1": "–", "Kanten": "–", "Größtes Modul": "–", "Status": lo.status})
            return
        zeilen.append({"Stufen": name, "Kosten": E.zahl(ent.kosten), "Ersparnis gegen nur 1": E.prozent(KZ.ersparnis(ent.kosten, a.c1)) + " %",
                       "Kanten": str(len(KZ.installierte_kanten(ent.y))), "Größtes Modul": str(KZ.groesstes_modul(ent.y, stufenmenge)),
                       "Status": "optimal" if lo.status == "optimal" else "obere Schranke (Zeitgrenze)"})
    zeilen.append({"Stufen": "nur 1", "Kosten": E.zahl(a.c1), "Ersparnis gegen nur 1": "0,0 %", "Kanten": str(a.n_inst_sp), "Größtes Modul": "1", "Status": "Formel"})
    zeile("nur 4", (4,), e4)
    zeile("nur 16", (16,), e16)
    zeile("Ihre Menge " + "(" + ", ".join(str(s) for s in stufen) + ")", stufen, e)
    zeilen.append({"Stufen": "(1, 4, 16), Hauptansicht", "Kosten": E.zahl(a.c_opt), "Ersparnis gegen nur 1": E.prozent(a.ersparnis) + " %", "Kanten": str(a.n_inst),
                   "Größtes Modul": str(KZ.groesstes_modul(a.entwurf.y, C.STUFEN)), "Status": "optimal" if a.bewiesen else "obere Schranke (Zeitgrenze)"})
    return pd.DataFrame(zeilen)


SYMBOLE = pd.DataFrame({
    "Symbol": ["$\\delta(o_k, t_k)$", "$s_{\\max}$", "$\\lambda$", "$C_{\\mathrm{LP}}$"],
    "Bedeutung": ["Länge des kürzesten Wegs von $o_k$ nach $t_k$", "größte Stufe, hier 16", "Last einer Strecke (Summe der Flüsse beider Richtungen)",
                  "Kosten mit stetigen Modulzahlen (untere Schranke der Kosten)"],
})


def mathe_expander(st) -> None:
    """Inhalt des Expanders „📐 Mathematische Formulierung“: Lesehilfe, Symboltabelle, je Display-Gleichung ein Block."""
    st.markdown("**Weitere Symbole** (die übrigen stehen in der Lesehilfe oben). Lesen Sie die Gleichungen von oben nach unten: Ziel, Nebenbedingungen, dann die Kennzahlen.")
    st.dataframe(SYMBOLE, hide_index=True, width="stretch")
    st.markdown("**Ziel:** die Gesamtkosten aller Module")
    st.markdown("$$\\min \\sum_{e \\in E} \\sum_{s \\in S} \\ell_e\\, s^{\\gamma}\\, y_{e,s}$$")
    st.markdown("**Flusserhaltung** je Ware $k$ und Ort $v$ (der Ursprung $o_k$ gibt $d_k$ ab, das Ziel $t_k$ nimmt $d_k$ auf; $f_{k,e}^{\\pm}$ ist der Fluss der Ware $k$ auf $e$ in die beiden Richtungen). "
                "Zu lesen ist die Gleichung je Ort $v$: $f_{k,e}^{+}$ ist der Fluss, der auf $e$ aus $v$ herausgeht, $f_{k,e}^{-}$ der, der hineingeht, die Summe also der Nettoabfluss aus $v$. "
                "Hat die Strecke eine feste Richtung, kehren sich die Vorzeichen am anderen Endort um; so rechnet der Code.")
    st.markdown("$$\\sum_{e \\ni v} \\bigl(f_{k,e}^{+} - f_{k,e}^{-}\\bigr) = d_k\\,[v = o_k] - d_k\\,[v = t_k]$$")
    st.markdown("**Kapazität:** die Summe aller Flüsse beider Richtungen passt in die Module der Strecke")
    st.markdown("$$\\sum_{k} \\bigl(f_{k,e}^{+} + f_{k,e}^{-}\\bigr) \\le c_e = \\sum_{s \\in S} s\\, y_{e,s}$$")
    st.markdown("**Ganzzahligkeit:** $y_{e,s} \\in \\mathbb{Z}_{\\ge 0}$, die Flüsse sind nichtnegativ und teilbar.")
    st.markdown("**Kosten nur mit Einheitsmodulen** (Formel: jede Ware auf dem kürzesten Weg $\\delta(o_k, t_k)$):")
    st.markdown("$$C_1 = \\sum_{k} d_k\\, \\delta(o_k, t_k)$$")
    st.markdown("**LP-Schranke und Obergrenze der Ersparnis** (stetige Modulzahlen: jede Einheit kostet mindestens $s_{\\max}^{\\gamma-1}$ je Längeneinheit):")
    st.markdown("$$C_{\\mathrm{LP}} = s_{\\max}^{\\gamma-1}\\, C_1$$")
    st.markdown("$$\\text{Ersparnis} = 1 - \\frac{C_{\\text{Stufen}}}{C_1} \\;\\le\\; 1 - s_{\\max}^{\\gamma-1}$$")
    st.markdown("**Aufschlag der Heuristik** (Linie-Regel: Alt ÷ Neu − 1, Nenner ist das Optimum):")
    st.markdown("$$\\text{Aufschlag} = \\frac{C_{\\text{Heuristik}}}{C_{\\text{Optimum}}} - 1$$")
    st.markdown("**Schwelle in der Last** (für $\\gamma < 1$): auf einer Strecke mit Last $\\lambda$ steht erstmals ein Modul ab 4 in der billigsten Mischung, sobald ein 4er billiger ist als $\\lambda$ Einheitsmodule, also ab")
    st.markdown("$$\\lambda > 4^{\\gamma} \\quad\\Rightarrow\\quad \\lambda_{\\min} = \\lfloor 4^{\\gamma} \\rfloor + 1$$")
    st.markdown("Ab dieser Last steht für jedes $\\gamma < 1$ ein Modul ab 4 in der Mischung, bei größerer Last nicht immer ein 4er (bei Last 16 zum Beispiel meist ein 16er). Bei $\\gamma = 1$ kostet ein 4er so viel wie vier Einheiten, und die Gleichstandsregel nimmt die Einheiten.")
    st.markdown("Die billigste Mischung je Last bestimmt eine Überdeckungsrechnung (dynamische Programmierung) über die Stufen; bei Gleichstand gilt die kleinere Kapazität, dann weniger große Module.")
    st.markdown(f"Werte: $\\lambda_{{\\min}} = {MOD.schwelle_gross(0.9)}$ für $\\gamma = 0{{,}}9$ und ${MOD.schwelle_gross(0.6)}$ für $\\gamma = 0{{,}}6$; die Grenze zwischen 3 und 4 liegt bei $\\gamma = \\ln 3 / \\ln 4 \\approx 0{{,}}7925$.")
