"""Messzeilen: je Instanz und Rabattexponent eine Zeile mit allen Größen, aus denen Tabellen, Kurven und Aussagen der Demo berechnet werden.

`tools/kst_make_tables.py` rechnet diese Zeilen mit dem Löser und friert sie in `data/kst_eingefroren.json` ein; die App und `tests/test_claims.py` rechnen daraus nur noch
Mittelwerte und Zählungen (kein Löser). Jede Zeile nennt `ok`: alle Lösungen bewiesen optimal (`status == "optimal"`) und vom unabhängigen Prüfer mit demselben Wert bestätigt.

Zähleinheit überall: Instanzen (k von 30 beziehungsweise von 100)."""

import kst_constants as C
import kst_kennzahlen as KZ
import kst_modell as MO
import kst_pruefer as PR
import kst_wege as W

ABWEICHUNG = 1e-6   # größte erlaubte relative Abweichung zwischen Löserwert und Prüferwert


def _loesen(inst, gamma, stufen, zeitgrenze):
    """Löst, baut den Entwurf und lässt den Prüfer den Wert neu rechnen. Rückgabe (Lösung, Entwurf, bestätigt?)."""
    lo = MO.loese(inst, gamma, stufen, zeitgrenze)
    if lo.status != "optimal":
        return lo, None, False
    ent = MO.entwurf(inst, lo)
    pr = PR.pruefe_entwurf(inst, ent.y, gamma, stufen)
    ok = pr is not None and abs(pr - lo.wert) <= ABWEICHUNG * max(1.0, lo.wert)
    return lo, ent, ok


def zeile_voll(inst, gamma: float, zeitgrenze: float = 60.0) -> dict:
    """Stufen (1, 4, 16), nur 4, nur 16, dazu die Formeln (nur 1, LP) und die Kürzeste-Wege-Heuristik."""
    stufen = C.STUFEN
    c1 = W.kosten_nur1(inst)
    c_sp, y_sp, last_sp = W.sp_heuristik(inst, gamma, stufen)
    lo, ent, ok = _loesen(inst, gamma, stufen, zeitgrenze)
    lo4, _, ok4 = _loesen(inst, gamma, (4,), zeitgrenze)
    lo16, _, ok16 = _loesen(inst, gamma, (16,), zeitgrenze)
    z = {"muster": inst.muster, "seed": inst.seed, "gamma": gamma, "dmax": max(w[2] for w in inst.waren), "bedarf": sum(w[2] for w in inst.waren),
         "c1": float(c1), "c_sp": c_sp, "c_opt": lo.wert, "c4": lo4.wert, "c16": lo16.wert, "ok": bool(ok and ok4 and ok16),
         "max_last_sp": max(last_sp), "zeit": round(lo.zeit, 3)}
    if ent is not None:
        sch, ver = KZ.kantenmenge(ent.y, y_sp)
        z.update(n_inst=len(KZ.installierte_kanten(ent.y)), n_inst_1=len(KZ.installierte_kanten(y_sp)), schnitt=sch, vereinigung=ver,
                 max_modul=KZ.groesstes_modul(ent.y, stufen), last_ratio=KZ.last_verhaeltnis(inst, ent.last, last_sp),
                 kap_last=KZ.kapazitaet_je_last(inst, ent.kap, ent.last))
    return z


def zeile_kurz(inst, gamma: float, stufen: tuple = C.STUFEN, zeitgrenze: float = 60.0) -> dict:
    """Nur das Optimum für `stufen` (ein MILP), dazu C(nur 1) und die Heuristik."""
    c1 = W.kosten_nur1(inst)
    c_sp, y_sp, last_sp = W.sp_heuristik(inst, gamma, stufen)
    lo, ent, ok = _loesen(inst, gamma, stufen, zeitgrenze)
    z = {"muster": inst.muster, "seed": inst.seed, "gamma": gamma, "stufen": list(stufen), "dmax": max(w[2] for w in inst.waren),
         "bedarf": sum(w[2] for w in inst.waren), "c1": float(c1), "c_sp": c_sp, "c_opt": lo.wert, "ok": bool(ok), "max_last_sp": max(last_sp), "zeit": round(lo.zeit, 3)}
    if ent is not None:
        z.update(max_modul=KZ.groesstes_modul(ent.y, stufen), n_inst=len(KZ.installierte_kanten(ent.y)),
                 max_last=max(ent.last), n_modul=[sum(row[si] for row in ent.y) for si in range(len(stufen))])
    return z


def mittel(werte) -> float:
    werte = list(werte)
    return sum(werte) / len(werte)


def mittel_se(werte) -> tuple:
    """(Mittel, Standardfehler des Mittels) mit Stichprobenvarianz (n − 1)."""
    werte = list(werte)
    n = len(werte)
    m = sum(werte) / n
    if n < 2:
        return m, float("nan")
    var = sum((x - m) ** 2 for x in werte) / (n - 1)
    return m, (var / n) ** 0.5
