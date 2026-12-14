"""Kopier-Test für kst_rng.py (SplitMix64): die Datei ist eine Kopie von tools/templates/rng_splitmix64_exact.py aus dem Website-Repo; die CI sieht nur diesen Ordner,
deshalb prüfen eingefrorene Werte, dass die Folgen auf jeder Plattform dieselben sind (Zufalls-Seed 0: die veröffentlichten Referenzwerte von SplitMix64)."""

from kst_rng import SplitMix64


def test_referenzfolge_seed_0():
    """Die ersten drei Ausgaben von SplitMix64 mit Zufalls-Seed 0 (Referenzwerte aus der Veröffentlichung des Verfahrens)."""
    r = SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_eingefrorene_folge_seed_700001():
    r = SplitMix64(700001)
    assert [r.below(100) for _ in range(6)] == [53, 62, 41, 81, 1, 60]   # die ersten Koordinaten von Instanz „gleich“, Seed 700001 (tests/test_instanzen.py)


def test_random_liegt_in_0_bis_1_und_below_im_bereich():
    r = SplitMix64(5)
    for _ in range(200):
        assert 0.0 <= r.random() < 1.0
        assert 0 <= r.below(7) < 7


def test_shuffle_ist_eine_permutation_und_gleich_je_seed():
    a, b = list(range(10)), list(range(10))
    SplitMix64(9).shuffle(a)
    SplitMix64(9).shuffle(b)
    assert a == b and sorted(a) == list(range(10)) and a != list(range(10))
