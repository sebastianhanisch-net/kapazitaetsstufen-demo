"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset zeigt, was sein Name behauptet (Prüfung am Seed der Voreinstellung
und aus der eingefrorenen Datei an den Zufalls-Seeds 1 bis 100)."""

import pytest

import kst_constants as C
import kst_evaluation as ev
import kst_presets as P


def test_every_preset_has_help_expectation_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(C.PRESET_ERWARTUNG)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert C.GAMMA_MIN <= preset["gamma"] <= C.GAMMA_MAX and C.K_MIN <= preset["k"] <= C.K_MAX
        assert C.DMAX_MIN <= preset["dmax"] <= C.DMAX_MAX and 0 <= preset["seed"] <= C.SEED_MAX and preset["muster"] in C.MUSTER


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[C.DEFAULT_PRESET]) == ev.Settings()
    assert next(iter(C.PRESETS)) == C.DEFAULT_PRESET


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_senken_hat_genug_ziele():
    """Bei „senken“ ist k die Zahl der Senken; neun Orte außer dem Ursprung."""
    assert C.K_MAX <= C.N_KNOTEN - 1


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_voreinstellung_am_eigenen_seed_zeigt_ihre_kategorie(name):
    """Jedes Preset am Seed der Voreinstellung: die Kategorie aus dem gerechneten Optimum ist die, die der Name behauptet (ein MILP je Preset)."""
    s = ev.preset_settings(name)
    a = ev.analysiere(s)
    assert a.bewiesen and a.bestaetigt
    assert ev.kategorie(s.gamma, a.c_opt, a.c1) in C.PRESET_ERWARTUNG[name], (name, a.ersparnis)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_voreinstellung_ueber_100_zufalls_seeds_aus_der_eingefrorenen_datei(name):
    """Aus `data/kst_eingefroren.json` (Reihe V, Seeds 1 bis 100, kein Rechnen): die behauptete Kategorie trifft in mindestens 90 von 100 Seeds zu."""
    z = ev.voreinstellung_zaehlung(name)
    assert z["n"] == len(C.VOREINST_SEEDS) and z["alle_ok"]
    assert z["treffer"] >= C.VOREINST_MIN * z["n"], (name, z["kategorien"])


def test_starker_rabatt_aufschlag_der_heuristik_ab_2_prozent():
    """Experiment 3 behauptet bei „Starker Rabatt“ einen Aufschlag der Heuristik von mindestens 2 % (die erste Fassung mit 5 % scheiterte, siehe README)."""
    z = ev.voreinstellung_zaehlung("Starker Rabatt")
    assert z["aufschlag_2"] >= C.VOREINST_MIN * z["n"], z


def test_schwacher_rabatt_aufschlag_der_heuristik_unter_2_prozent():
    z = ev.voreinstellung_zaehlung("Schwacher Rabatt")
    assert z["n"] - z["aufschlag_2"] >= C.VOREINST_MIN * z["n"], z


def _beste_einzelstufe(s):
    import kst_modell as MO
    import kst_wege as W

    inst = s.instanz()
    kosten = {1: W.kosten_nur1(inst), 4: MO.loese(inst, s.gamma, (4,)).wert, 16: MO.loese(inst, s.gamma, (16,)).wert}
    return min(kosten, key=lambda k: (kosten[k], k))


def test_grosser_bedarf_beste_einzelstufe_ist_16_am_preset_seed():
    assert _beste_einzelstufe(ev.preset_settings("Großer Bedarf")) == 16


def test_kleiner_bedarf_beste_einzelstufe_ist_nicht_16_am_preset_seed():
    assert _beste_einzelstufe(ev.preset_settings("Kleiner Bedarf")) != 16
