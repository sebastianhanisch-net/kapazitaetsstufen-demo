"""Oberfläche in Eckfällen (AppTest): Matrix aus γ und Muster, Waren und Bedarf an den Grenzen, das Verdikt jeder Voreinstellung, die eigene Stufenmenge.
Der allgemeine Smoke-Test (jeder Knopf, jeder Regler an seinen Grenzen) steht in `tests/test_app.py` (Vorlage des Portfolios)."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import kst_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _alle_texte(at) -> str:
    teile = [m.value for m in at.markdown] + [s.value for s in at.success] + [i.value for i in at.info] + [w.value for w in at.warning] + [e.value for e in at.error]
    return "\n".join(teile)


def test_standard_ohne_fehlermeldung_und_mit_titel():
    at = _fresh_app()
    assert not at.error, [e.value for e in at.error]
    assert at.title[0].value.startswith("🧱")


@pytest.mark.parametrize("gamma", [C.GAMMA_MIN, 0.6, 0.99, 1.0])
@pytest.mark.parametrize("muster", C.MUSTER)
def test_eckfaelle_gamma_mal_muster(gamma, muster):
    at = _fresh_app()
    at.sidebar.slider(key="gamma_slider").set_value(gamma)
    at.sidebar.selectbox(key="muster_wahl").set_value(muster)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("k, dmax", [(2, 1), (2, 32), (8, 1), (8, 32)])
def test_eckfaelle_waren_und_bedarf(k, dmax):
    at = _fresh_app()
    at.sidebar.slider(key="k_slider").set_value(k)
    at.sidebar.slider(key="dmax_slider").set_value(dmax)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_jedes_preset_zeigt_das_verdikt_seiner_kategorie():
    """Je Voreinstellung: die Kernfrage der Hauptansicht zeigt das Verdikt, das der Name behauptet."""
    erwartet = {"kein Rabatt": ("Exponent γ = 1",), "ungenutzt": ("Stufen ungenutzt",), "wenig": ("Wenig Ersparnis",), "spart": ("Die Stufen sparen",), "spart stark": ("Die Stufen sparen",)}
    for name in C.PRESETS:
        at = _fresh_app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert not at.exception, (name, [str(e) for e in at.exception])
        text = _alle_texte(at)
        assert any(t in text for k in C.PRESET_ERWARTUNG[name] for t in erwartet[k]), (name, C.PRESET_ERWARTUNG[name])


def test_eigene_stufenmenge_rechnet_und_zeigt_eine_tabelle():
    at = _fresh_app()
    at.multiselect(key="eigene_stufen").set_value([2, 8]).run()
    at.button(key="eigene_start").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Ihre Menge (1, 2, 8)" in " ".join(map(str, df.value["Stufen"])) for df in at.dataframe if "Stufen" in df.value.columns)


def test_vier_experimente_und_aufklappbereiche_stehen_in_der_app():
    at = _fresh_app()
    text = "\n".join(m.value for m in at.markdown) + "\n".join(h.value for h in at.subheader)
    for stichwort in ("Die Falle", "Kürzeste-Wege-Heuristik", "Welche Stufen"):
        assert stichwort in text
    labels = [e.label for e in at.expander]
    assert any("In einfachen Worten" in x for x in labels) and any("Annahmen, Grenzen" in x for x in labels) and labels[-1].startswith("📐")
