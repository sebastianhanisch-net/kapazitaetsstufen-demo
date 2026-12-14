"""Kapazitätsstufen im Netz – Mengenrabatt und Wegwahl - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundenes Netz, Kapazität in Modulen der Größen 1, 4 und 16 mit Mengenrabatt (Modulpreis Länge · s^γ): Was sparen die Stufen, und was ändert der Rabatt am Entwurf?
Je Eingabe läuft in der Hauptansicht ein MILP (HiGHS), der Knopf in Experiment 4c rechnet bis zu drei; „nur Stufe 1“, Heuristik, LP-Schranke und Obergrenze sind Formeln; die Reihen über viele Instanzen sind eingefroren.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import kst_constants as C
import kst_evaluation as E
import kst_modell as MO
import kst_pruefer as PR
import kst_texte as T
import kst_visualization as V
from kst_layout import dunkles_design, kopf_css
from kst_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Kapazitätsstufen im Netz – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return E.analysiere(settings)


@st.cache_data(show_spinner=False)
def _stufen_loesung(settings, stufen):
    """Ein MILP für eine beliebige Stufenmenge dieser Instanz; Rückgabe (Lösung, Entwurf oder None, Prüferwert oder None)."""
    inst = settings.instanz()
    lo = MO.loese(inst, settings.gamma, stufen)
    ent = MO.entwurf(inst, lo) if lo.status in ("optimal", "zeitgrenze") else None
    pr = PR.pruefe_entwurf(inst, ent.y, settings.gamma, stufen) if ent is not None else None
    return lo, ent, pr


@st.cache_data(show_spinner=False)
def _tabellen():
    return E.tabellen()


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in kst_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧱 Kapazitätsstufen im Netz – Mengenrabatt und Wegwahl")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/mengenrabatt-buendeln-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Kapazität gibt es in drei Stufen, klein, mittel und groß, und je Einheit ist die große Stufe billiger, so wie ein großes Fahrzeug je Platz weniger kostet als viele kleine. Die Demo wählt in einem erfundenen Netz mit zehn Orten die billigste Kombination und vergleicht sie mit einer einfachen Regel: jede Ware auf ihrem kürzesten Weg.

Auf Strecken mit mindestens vier Einheiten Last steht in diesem Modell eine größere Stufe schon bei fast verschwindendem Rabatt in der billigsten Mischung, die Ersparnis ist dann klein; eine Rabattschwelle gibt es dort nicht. Entscheidend ist die Last auf der einzelnen Strecke. Mit wachsendem Rabatt weicht das beste Netz stärker von den kürzesten Wegen ab (gemessen bis zu einem Exponenten von 0,6).

Alle Netze sind erfunden, der Rabatt ist eine Modellformel und kein Marktpreis, und feste Kosten je Strecke kennt das Modell nicht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/mengenrabatt-buendeln-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Preise und Waren**")
    gamma = st.slider("Rabattexponent γ", *bounds("gamma_slider"), step=C.GAMMA_STEP, key="gamma_slider",
                      help="Ein Modul der Größe s kostet Länge · s^γ. Bei γ = 1 gibt es keinen Rabatt; je kleiner γ, desto billiger sind große Module je Einheit. γ ist ein Modell, kein Marktpreis. "
                           "Bei γ = 0,5 kosten zwei Einheitsmodule so viel wie ein 4er und zwei 4er so viel wie ein 16er: dort wählt die Demo bei Gleichstand die kleinere Kapazität.")
    muster = st.selectbox("Muster der Waren", C.MUSTER, key="muster_wahl", format_func=lambda m: C.MUSTER_TEXT[m],
                          help="gleich: zufällige Paare von Orten. dominant: Zahl der Waren minus eins solche Waren (bei 8 Waren sieben) und eine mit der Hälfte des Gesamtbedarfs. senken: ein Ursprung, jede Ware geht zu einem anderen Ziel.")
    k = st.slider("Zahl der Waren", *bounds("k_slider"), key="k_slider", help="Bei „senken“ ist das die Zahl der Senken (höchstens 8 von 9 möglichen).")
    dmax = st.slider("Bedarf je Ware: 1 bis …", *bounds("dmax_slider"), key="dmax_slider",
                     help="Der Bedarf jeder Ware ist eine zufällige ganze Zahl von 1 bis zu diesem Wert. Bei „dominant“ kommt eine Ware mit der Summe der übrigen hinzu.")
    st.markdown("**Instanz**")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)

sync_query_params({"gamma_slider": gamma, "muster_wahl": muster, "k_slider": int(k), "dmax_slider": int(dmax), "seed_input": int(seed)})

settings = E.Settings(round(float(gamma), 3), str(muster), int(k), int(dmax), int(seed))
with st.spinner(f"Löse das Modell (höchstens {C.ZEITGRENZE:.0f} s) …"):
    a = _analyse(settings)
tab = _tabellen()

# --- Experiment 1: Netz und Stufen ---------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: das Netz mit Stufen")
if a.entwurf is None:
    st.error(E.verdict_ersparnis(a)[1])
    st.stop()
if not a.bestaetigt:
    st.error("Der unabhängige Prüfer bestätigt den Wert des Lösers nicht (Fluss je Ware): das Ergebnis wird nicht angezeigt.")
    st.stop()
if not a.bewiesen:
    st.warning(E.verdict_ersparnis(a)[1])

m1, m2, m3, m4 = st.columns(4)
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
m1.metric("Kosten mit Stufen" + ("" if a.bewiesen else " (obere Schranke)"), E.zahl(a.c_opt), delta=E.zahl(a.c_opt - a.c1) + " gegen nur Stufe 1", delta_color="inverse")
m2.metric("Kosten nur Stufe 1", E.zahl(a.c1), delta="Referenz (Formel)", delta_color="off")
m3.metric("Ersparnis", E.prozent(a.ersparnis) + " %", delta="= 1 − Stufen ÷ nur 1", delta_color="off")
m4.metric("Kürzeste Wege + Stufen", E.zahl(a.c_sp), delta=E.zahl(a.c_sp - a.c_opt) + " gegen das Optimum", delta_color="inverse")
st.plotly_chart(V.build_netz(a.inst, a.entwurf.y, C.STUFEN, a.entwurf.last, "Entwurf mit Stufen (Breite = Kapazität, Text = Module)"), width="stretch", key="netz_opt")
st.caption("Orte A bis J sind erfunden; Orange: Ursprung einer Ware, Blau: Ziel, Violett: beides, Grau: nur Durchgang. Grau gepunktet: Strecken ohne Module. "
           "Fahren Sie mit der Maus über eine Strecke für Länge, Module und Last.")
st.plotly_chart(V.build_kosten(a.c1, a.c_sp, a.c_opt, "Optimum mit Stufen" if a.bewiesen else "beste gefundene Lösung"), width="stretch", key="kosten_balken")
st.info(T.obergrenze_kasten(a))

st.markdown("## ❓ Kernfrage: Was sparen Stufen in diesem Netz?")
kind, text = E.verdict_ersparnis(a)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 2: die Falle ---------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Die Falle: „Ab einem Rabatt lohnt Bündeln“")
st.markdown(T.FALLE_EINLEITUNG)
kurven = {m: E.kurve(m) for m in C.MUSTER}
st.plotly_chart(V.build_ersparnis_kurve(kurven, eigener=(settings.gamma, a.ersparnis) if a.bewiesen else None), width="stretch", key="falle_kurve")
st.caption(T.falle_caption())
z999 = E.zelle_kurz(E.waehle(tab["B"], muster=settings.muster, gamma=C.GAMMA_SCHEIN))
klein = [E.zelle_k(d) for d in C.DMAX_KLEIN]
st.markdown("**Wie viele Instanzen haben schon bei γ = 0,999 ein Modul ab 4?** Es hängt an der Last je Kante, nicht am Rabatt:")
st.plotly_chart(V.build_klein(klein), width="stretch", key="falle_klein")
kind, text = E.verdict_schwelle(a, klein, z999)
getattr(st, kind)(text)
kind, text = E.verdict_steigung(settings.muster, z999)
getattr(st, kind)(text)

# --- Experiment 3: Optimum gegen Kürzeste-Wege-Heuristik -------------------------------------------------------------------------------------------

st.subheader("🔬 Was ändert der Rabatt am Entwurf? Das Optimum gegen die Kürzeste-Wege-Heuristik")
st.markdown(T.ENTWURF_EINLEITUNG)
st.plotly_chart(V.build_vergleich_netze(a.inst, a.entwurf.y, a.y_sp, C.STUFEN, a.entwurf.last, a.last_sp,
                                        "Optimum mit Stufen", "Kürzeste Wege + Stufen"), width="stretch", key="entwurf_netze")
st.dataframe(T.entwurf_tabelle(a), hide_index=True, width="stretch")
zella = E.zelle_a(settings.muster, settings.gamma) if settings.gamma in C.GAMMA_TABELLE else None
kind, text = E.verdict_kanten(a)
getattr(st, kind)(text)
kind, text = E.verdict_heuristik(a, zella)
getattr(st, kind)(text)
with st.expander("Die Mittel über 30 eingefrorene Instanzen je Muster und Exponent"):
    st.dataframe(T.entwurf_mittel_tabelle(), hide_index=True, width="stretch")
    st.caption(T.ENTWURF_MITTEL_CAPTION)

# --- Experiment 4: Welche Stufen anbieten? -------------------------------------------------------------------------------------------------------

st.subheader("🔬 Welche Stufen soll man anbieten?")
st.markdown(T.STUFEN_EINLEITUNG)
st.markdown("**a) Die beste einzelne Stufe wechselt mit γ und mit dem Bedarf** (je 30 eingefrorene Instanzen, Muster gleich)")
cols = st.columns(2)
zg = [E.zelle_a("gleich", g) for g in C.GAMMA_TABELLE]
zc = [E.zelle_c(d) for d in C.DMAX_RASTER]
with cols[0]:
    st.plotly_chart(V.build_einzelstufe(zg, [f"γ = {E.gamma_text(g)}" for g in C.GAMMA_TABELLE], "Rabattexponent (Bedarf 1 bis 8)"), width="stretch", key="einzel_gamma")
with cols[1]:
    st.plotly_chart(V.build_einzelstufe(zc, [f"1 bis {d}" for d in C.DMAX_RASTER], "Bedarf je Ware (γ = 0,8)"), width="stretch", key="einzel_dmax")
kind, text = E.verdict_einzelstufe(zg, zc)
getattr(st, kind)(text)
st.markdown("**b) Stufenmengen** (30 eingefrorene Instanzen, Muster gleich, γ = 0,8, Bedarf 1 bis 8)")
zd = [E.zelle_d(s) for s in C.STUFENMENGEN]
st.plotly_chart(V.build_stufenmengen(zd), width="stretch", key="stufenmengen")
kind, text = E.verdict_stufenmengen(zd, E.fuenf_gegen_drei())
getattr(st, kind)(text)
kind, text = E.verdict_64(zd)
getattr(st, kind)(text)

st.markdown("**c) Ihre eigene Stufenmenge für diese Instanz** (höchstens fünf Stufen; die Stufe 1 gehört immer dazu)")
eigene = st.multiselect("Weitere Stufen", [s for s in C.STUFEN_WAHL if s > 1], default=[4, 16], key="eigene_stufen", max_selections=C.MAX_STUFEN - 1)
stufen_eigen = (1,) + tuple(sorted(eigene))
if st.button(f"Stufen {V.stufen_text(stufen_eigen)} und die Einzelstufen 4 und 16 für diese Instanz rechnen", key="eigene_start"):
    st.session_state["eigene_fertig"] = (settings, stufen_eigen)
if st.session_state.get("eigene_fertig") == (settings, stufen_eigen):
    with st.spinner(f"Löse bis zu drei Modelle (je höchstens {C.ZEITGRENZE:.0f} s) …"):
        lo_e, ent_e, pr_e = _stufen_loesung(settings, stufen_eigen)
        lo_4, ent_4, pr_4 = _stufen_loesung(settings, (4,))
        lo_16, ent_16, pr_16 = _stufen_loesung(settings, (16,))
    tab_e = T.eigene_tabelle(a, stufen_eigen, (lo_e, ent_e, pr_e), (lo_4, ent_4, pr_4), (lo_16, ent_16, pr_16))
    st.dataframe(tab_e, hide_index=True, width="stretch")
    kind, text = E.verdict_eigene(a, stufen_eigen, (lo_e, ent_e, pr_e), (lo_4, ent_4, pr_4), (lo_16, ent_16, pr_16))
    getattr(st, kind)(text)
    if ent_e is not None:
        st.plotly_chart(V.build_netz(a.inst, ent_e.y, stufen_eigen, ent_e.last, f"Entwurf mit den Stufen {V.stufen_text(stufen_eigen)}"), width="stretch", key="netz_eigen")

st.markdown("---")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.GRENZEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/mengenrabatt-buendeln-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Das Modell wählt, wie viele Module jeder Größe auf jeder Strecke stehen, und leitet jede Ware über Strecken von ihrem Ursprung zu ihrem Ziel. Die Kosten wachsen mit der Länge und mit $s^{\gamma}$ je Modul; bei $\gamma < 1$ ist ein großes Modul je Einheit billiger.

| Symbol | Bedeutung |
|---|---|
| $V$ | Orte (zehn) |
| $E$ | Strecken (ungerichtet) |
| $\ell_e$ | Länge der Strecke $e$ |
| $S$ | Stufen der Modulgrößen, z. B. $\{1, 4, 16\}$ |
| $\gamma$ | Rabattexponent, $0{,}5 \le \gamma \le 1$ |
| $y_{e,s}$ | Zahl der Module der Größe $s$ auf Strecke $e$ (ganzzahlig) |
| $K$ | Waren |
| $d_k,\ o_k,\ t_k$ | Bedarf, Ursprung und Ziel der Ware $k$ |
| $f_{k,e}^{\pm}$ | Fluss der Ware $k$ auf $e$ in beide Richtungen |
| $c_e$ | Kapazität der Strecke $e$ |
| $C_1$ | Kosten mit lauter Einheitsmodulen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/mengenrabatt-buendeln-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    T.mathe_expander(st)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
