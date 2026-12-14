"""Plotly-Abbildungen (alle Achsen gesperrt: `fixedrange`, damit Touch-Scrollen nicht am Diagramm hängen bleibt)."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import kst_constants as C
import kst_instanzen as I
import kst_module as MOD

KARTENHOEHE = 430


def _rollen(inst) -> dict:
    """Rolle je Ort: 'u' Ursprung, 'z' Ziel, 'b' beides, 'n' keines."""
    u = {o for o, _, _ in inst.waren}
    z = {t for _, t, _ in inst.waren}
    return {v: ("b" if v in u and v in z else "u" if v in u else "z" if v in z else "n") for v in range(inst.n)}


ROLLEN_TEXT = {"u": "Ursprung", "z": "Ziel", "b": "Ursprung und Ziel", "n": "nur Durchgang"}
ROLLEN_FARBE = {"u": "#c4571a", "z": "#4c78a8", "b": "#8a5fa8", "n": "#9aa0a6"}


def _netz_spuren(inst, y, stufen, last=None):
    """Spuren und Beschriftungen einer Netzkarte: Linienbreite nach Kapazität, Text der Module an installierten Kanten."""
    spuren, texte = [], []
    kap = [sum(z * s for z, s in zip(row, stufen)) for row in y]
    for e, (i, j) in enumerate(inst.kanten):
        (x0, y0), (x1, y1) = inst.punkte[i], inst.punkte[j]
        inst_e = kap[e] > 0
        breite = 1.0 + 7.0 * (kap[e] / max(stufen)) ** 0.6 if inst_e else 1.0
        text = f"Kante {I.ortsname(i)}–{I.ortsname(j)}, Länge {inst.laenge[e]}"
        if inst_e:
            text += f"<br>Module: {MOD.mischung_text(tuple(y[e]), stufen)}, Kapazität {kap[e]}"
            if last is not None:
                text += f", Last {last[e]:.1f}".replace(".", ",")
        else:
            text += "<br>ohne Module"
        spuren.append(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(width=breite, color=C.COLOR_GROSS if inst_e else "rgba(150,150,150,0.45)", dash="solid" if inst_e else "dot")))
        spuren.append(go.Scatter(x=[(x0 + x1) / 2], y=[(y0 + y1) / 2], mode="markers", hovertext=[text], hoverinfo="text", showlegend=False,
                                 marker=dict(size=14, color="rgba(0,0,0,0)")))
        if inst_e:
            texte.append(dict(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=MOD.mischung_text(tuple(y[e]), stufen)))
    rollen = _rollen(inst)
    for r, name in ROLLEN_TEXT.items():
        vs = [v for v in range(inst.n) if rollen[v] == r]
        if not vs:
            continue
        spuren.append(go.Scatter(x=[inst.punkte[v][0] for v in vs], y=[inst.punkte[v][1] for v in vs], mode="markers+text", text=[I.ortsname(v) for v in vs],
                                 textfont=dict(color="white", size=12), name=name, hovertext=[f"Ort {I.ortsname(v)}: {name}" for v in vs], hoverinfo="text",
                                 marker=dict(size=24, color=ROLLEN_FARBE[r], line=dict(width=1, color="white"))))
    return spuren, texte


def _achsen(fig, **pos):
    fig.update_xaxes(visible=False, fixedrange=True, range=[-8, 108], **pos)
    fig.update_yaxes(visible=False, fixedrange=True, **pos)


def build_netz(inst, y, stufen, last=None, titel=""):
    """Eine Netzkarte; die Breite der Kante wächst mit ihrer Kapazität, der Text an der Kante nennt die Module."""
    spuren, texte = _netz_spuren(inst, y, stufen, last)
    fig = go.Figure(spuren)
    fig.add_trace(go.Scatter(x=[-6, 106], y=[-6, 106], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    for t in texte:
        fig.add_annotation(x=t["x"], y=t["y"], text=t["text"], showarrow=False, bgcolor="rgba(255,255,255,0.88)", font=dict(size=10, color="#222"))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1)
    fig.update_layout(title=titel, height=KARTENHOEHE, margin=dict(l=5, r=5, t=40 if titel else 10, b=5), legend=dict(orientation="h", y=-0.02))
    return fig


def build_vergleich_netze(inst, y_a, y_b, stufen, last_a, last_b, titel_a, titel_b):
    """Zwei Netzkarten nebeneinander (Optimum und Kürzeste-Wege-Heuristik)."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=(titel_a, titel_b), horizontal_spacing=0.03)
    for col, (y, last) in enumerate(((y_a, last_a), (y_b, last_b)), start=1):
        spuren, texte = _netz_spuren(inst, y, stufen, last)
        for k, s in enumerate(spuren):
            s.update(showlegend=(col == 1 and s.name is not None))
            fig.add_trace(s, row=1, col=col)
        fig.add_trace(go.Scatter(x=[-6, 106], y=[-6, 106], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False), row=1, col=col)
        for t in texte:
            fig.add_annotation(x=t["x"], y=t["y"], text=t["text"], showarrow=False, bgcolor="rgba(255,255,255,0.88)", font=dict(size=9, color="#222"), row=1, col=col)
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    fig.update_yaxes(scaleanchor="x", scaleratio=1, row=1, col=1)
    fig.update_yaxes(scaleanchor="x2", scaleratio=1, row=1, col=2)
    fig.update_layout(height=KARTENHOEHE, margin=dict(l=5, r=5, t=40, b=5), legend=dict(orientation="h", y=-0.02))
    return fig


def build_kosten(c1, c_sp, c_opt, c_opt_text="Optimum mit Stufen"):
    """Drei Balken: nur Einheitsmodule, Kürzeste-Wege-Heuristik mit Stufen, Optimum mit Stufen."""
    namen = ["nur Stufe 1 (Formel)", "Kürzeste Wege mit Stufen", c_opt_text]
    werte = [c1, c_sp, c_opt]
    fig = go.Figure(go.Bar(x=werte, y=namen, orientation="h", marker_color=[C.COLOR_NUR1, C.COLOR_SP, C.COLOR_OPT],
                           text=[f"{w:.1f}".replace(".", ",") for w in werte], textposition="auto", hoverinfo="skip"))
    fig.update_xaxes(title="Gesamtkosten", fixedrange=True, rangemode="tozero")
    fig.update_yaxes(autorange="reversed", fixedrange=True)
    fig.update_layout(height=190, margin=dict(l=5, r=5, t=10, b=40), showlegend=False)
    return fig


def build_ersparnis_kurve(kurven: dict, stufen_max: int = 16, eigener=None):
    """Ersparnis (1 − Stufen ÷ nur 1) gegen den Rabatt 1 − γ; je Muster eine Linie aus den eingefrorenen Messzeilen (Mittel mit Standardfehler),
    gestrichelt die Obergrenze 1 − s_max^(γ−1). Links alle Exponenten, rechts der Ausschnitt nahe 1. `eigener` = (γ, Ersparnis) der eigenen Instanz."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Rabatt 1 − γ von 0 bis 0,5", "Ausschnitt: Rabatt bis 0,05"), horizontal_spacing=0.1)
    for col, xmax in ((1, 0.52), (2, 0.052)):
        gx = [i / 1000 for i in range(0, int(xmax * 1000) + 1, 4)]
        fig.add_trace(go.Scatter(x=gx, y=[100 * (1 - stufen_max ** (-x)) for x in gx], mode="lines", name="Obergrenze 1 − 16^(γ−1)", line=dict(dash="dash", color="#888"),
                                 showlegend=(col == 1), hoverinfo="skip"), row=1, col=col)
        for muster, zellen in kurven.items():
            zs = [z for z in zellen if 1 - z["gamma"] <= xmax]
            fig.add_trace(go.Scatter(x=[1 - z["gamma"] for z in zs], y=[100 * z["ersparnis"] for z in zs], mode="lines+markers", name=f"Muster {muster}",
                                     error_y=dict(type="data", array=[100 * z["ersparnis_se"] for z in zs], visible=True), line=dict(color=C.MUSTER_FARBE[muster]),
                                     showlegend=(col == 1), hovertemplate="Rabatt %{x:.3f}: Ersparnis %{y:.2f} %<extra>" + muster + "</extra>"), row=1, col=col)
        if eigener is not None and 1 - eigener[0] <= xmax:
            fig.add_trace(go.Scatter(x=[1 - eigener[0]], y=[100 * eigener[1]], mode="markers", name="Ihre Instanz", marker=dict(size=12, symbol="diamond", color="black"),
                                     showlegend=(col == 1), hovertemplate="Ihre Instanz: Rabatt %{x:.3f}, Ersparnis %{y:.2f} %<extra></extra>"), row=1, col=col)
    fig.update_xaxes(title_text="Rabatt 1 − γ", fixedrange=True)
    fig.update_yaxes(title_text="Ersparnis in %", fixedrange=True, rangemode="tozero")
    fig.update_layout(height=380, margin=dict(l=5, r=5, t=40, b=5), legend=dict(orientation="h", y=-0.28))
    return fig


def build_klein(zellen: list):
    """In k von n Instanzen steht bei γ = 0,999 ein Modul >= 4 im Optimum, je Bedarfsmaßstab (Bedarf 1 bis dmax)."""
    fig = go.Figure(go.Bar(x=[f"1 bis {z['dmax']}" for z in zellen], y=[z["k_gross"] for z in zellen], marker_color=C.COLOR_OPT, text=[f"{z['k_gross']} von {z['n']}" for z in zellen],
                           textposition="outside", hoverinfo="skip"))
    fig.update_xaxes(title="Bedarf je Ware", fixedrange=True)
    fig.update_yaxes(title="Instanzen mit Modul ≥ 4", fixedrange=True, range=[0, max(z["n"] for z in zellen) * 1.15])
    fig.update_layout(height=300, margin=dict(l=5, r=5, t=10, b=5), showlegend=False)
    return fig


def build_vergleich_zellen(zellen: list, beschriftung: list):
    """Gruppierte Balken je Zelle (Muster, γ): Ersparnis des Optimums und der Kürzeste-Wege-Heuristik in % von C(nur 1)."""
    opt = [100 * z["ersparnis"] for z in zellen]
    sp = [100 * z["ersparnis_sp"] for z in zellen]
    fig = go.Figure([go.Bar(name="Optimum", x=beschriftung, y=opt, marker_color=C.COLOR_OPT, hoverinfo="skip"),
                     go.Bar(name="Kürzeste Wege (im Mittel)", x=beschriftung, y=sp, marker_color=C.COLOR_SP, hoverinfo="skip")])
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(title="Ersparnis in %", fixedrange=True)
    fig.update_layout(barmode="group", height=320, margin=dict(l=5, r=5, t=10, b=5), legend=dict(orientation="h", y=-0.25))
    return fig


def build_einzelstufe(zellen: list, beschriftung: list, titel_x: str):
    """Je Zelle gestapelt: in k von n Instanzen ist Stufe 1, 4 oder 16 die billigste Einzelstufe."""
    fig = go.Figure([go.Bar(name=f"nur Stufe {s}", x=beschriftung, y=[z["einzel"][s] for z in zellen], marker_color=C.STUFEN_FARBE[s],
                            text=[z["einzel"][s] or "" for z in zellen], textposition="inside", hoverinfo="skip") for s in (1, 4, 16)])
    fig.update_xaxes(title=titel_x, fixedrange=True)
    fig.update_yaxes(title="Instanzen", fixedrange=True)
    fig.update_layout(barmode="stack", height=300, margin=dict(l=5, r=5, t=10, b=5), legend=dict(orientation="h", y=-0.3))
    return fig


def build_stufenmengen(zellen: list, eigene=None):
    """Ersparnis je Stufenmenge (Mittel der eingefrorenen Instanzen, γ = 0,8, Muster gleich), optional mit der eigenen Menge (Ersparnis dieser Instanz)."""
    namen = [", ".join(str(s) for s in z["stufen"]) for z in zellen]
    fig = go.Figure(go.Bar(x=namen, y=[100 * z["ersparnis"] for z in zellen], marker_color=C.COLOR_OPT, error_y=dict(type="data", array=[100 * z["ersparnis_se"] for z in zellen]),
                           text=[f"{100 * z['ersparnis']:.1f}".replace(".", ",") for z in zellen], textposition="outside", hoverinfo="skip"))
    fig.update_xaxes(title="Stufenmenge", fixedrange=True)
    fig.update_yaxes(title="Ersparnis in %", fixedrange=True, rangemode="tozero")
    fig.update_layout(height=320, margin=dict(l=5, r=5, t=10, b=5), showlegend=False)
    return fig


def stufen_text(stufen) -> str:
    return "(" + ", ".join(str(s) for s in stufen) + ")"


def ersparnis_text(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


