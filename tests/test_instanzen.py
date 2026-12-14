"""Erzeuger der Netze: eingefrorene Instanz, Eigenschaften über viele Zufalls-Seeds, ungültige Eingaben."""

import pytest

import kst_constants as C
import kst_instanzen as I
import kst_wege as W


def test_eingefrorene_instanz_gleich_seed_700001():
    inst = I.erzeuge_instanz("gleich", 700001)
    assert inst.punkte[:3] == ((53, 62), (41, 81), (1, 60))
    assert inst.waren == ((1, 8, 7), (7, 0, 5), (3, 7, 3), (9, 3, 3), (9, 7, 1), (0, 2, 6), (3, 9, 4), (7, 2, 6))
    assert len(inst.kanten) == 21 and inst.kanten[:5] == ((0, 1), (0, 3), (0, 5), (0, 6), (0, 7))
    assert I.gesamtbedarf(inst) == 35 and W.kosten_nur1(inst) == 1316


def test_gleiche_eingaben_gleiches_netz_andere_seeds_anderes():
    assert I.erzeuge_instanz("senken", 12) == I.erzeuge_instanz("senken", 12)
    assert I.erzeuge_instanz("senken", 12) != I.erzeuge_instanz("senken", 13)


def _zusammenhaengend(inst):
    seen, todo = {0}, [0]
    while todo:
        v = todo.pop()
        for i, j in inst.kanten:
            for a, b in ((i, j), (j, i)):
                if a == v and b not in seen:
                    seen.add(b)
                    todo.append(b)
    return len(seen) == inst.n


@pytest.mark.parametrize("muster", C.MUSTER)
def test_eigenschaften_ueber_40_seeds(muster):
    for seed in range(1, 41):
        inst = I.erzeuge_instanz(muster, seed, dmax=6, k=5)
        assert _zusammenhaengend(inst), (muster, seed)
        assert list(inst.kanten) == sorted(set(inst.kanten)) and all(i < j for i, j in inst.kanten)
        assert all(isinstance(x, int) and x >= 1 for x in inst.laenge) and len(inst.laenge) == len(inst.kanten)
        assert len(set(inst.punkte)) == inst.n and all(0 <= x < C.GITTER and 0 <= y < C.GITTER for x, y in inst.punkte)
        assert all(o != t and 0 <= o < inst.n and 0 <= t < inst.n for o, t, _ in inst.waren)
        assert len(inst.waren) == 5
        if muster == "dominant":
            assert all(1 <= d <= 6 for _, _, d in inst.waren[:-1]) and inst.waren[-1][2] == sum(d for _, _, d in inst.waren[:-1])
            assert 2 * inst.waren[-1][2] == I.gesamtbedarf(inst)
        else:
            assert all(1 <= d <= 6 for _, _, d in inst.waren)
        if muster == "senken":
            assert len({o for o, _, _ in inst.waren}) == 1 and len({t for _, t, _ in inst.waren}) == 5


def test_netz_hat_mindestens_die_kanten_eines_gerueste():
    for seed in range(1, 20):
        inst = I.erzeuge_instanz("gleich", seed)
        assert len(inst.kanten) >= inst.n - 1


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        I.erzeuge_instanz("unbekannt", 1)
    with pytest.raises(ValueError):
        I.erzeuge_instanz("senken", 1, k=10)       # nur 9 mögliche Senken
    with pytest.raises(ValueError):
        I.erzeuge_instanz("dominant", 1, k=1)      # dominant braucht mindestens eine weitere Ware
    with pytest.raises(ValueError):
        I.erzeuge_instanz("gleich", 1, dmax=0)


def test_ortsnamen():
    assert [I.ortsname(i) for i in (0, 1, 9)] == ["A", "B", "J"]
