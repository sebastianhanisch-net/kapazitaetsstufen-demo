"""Kürzeste Wege und die Kürzeste-Wege-Heuristik.

Jede Ware läuft ungeteilt auf ihrem kürzesten Weg nach Länge (Gleichstand: weniger Kanten, dann kleinerer Vorgänger); danach bekommt jede Kante die billigste
Modulmischung für ihre Last. Der Entwurf ist zulässig, die Heuristik also eine obere Schranke des Optimums. Sie kennt den Rabatt nicht: die Wege hängen nicht von γ ab.
Ohne Rabatt (nur Modulgröße 1) kostet dieser Entwurf genau Σ Bedarf · kürzester Abstand = C(nur 1)."""

import heapq

import kst_module as MOD


def kuerzester_weg(inst, o: int, t: int) -> list:
    """Kantenindizes des kürzesten Weges von o nach t (Länge, dann Zahl der Kanten, dann kleinerer Vorgänger)."""
    adj = [[] for _ in range(inst.n)]
    for e, (i, j) in enumerate(inst.kanten):
        adj[i].append((j, e))
        adj[j].append((i, e))
    dist = {o: (0, 0, -1)}
    vorg = {}
    pq = [(0, 0, -1, o)]
    fertig = set()
    while pq:
        dd, hh, pv, v = heapq.heappop(pq)
        if v in fertig:
            continue
        fertig.add(v)
        if v == t:
            break
        for w, e in adj[v]:
            nd = (dd + inst.laenge[e], hh + 1, v)
            if w not in dist or nd < dist[w]:
                dist[w] = nd
                vorg[w] = (v, e)
                heapq.heappush(pq, (nd[0], nd[1], v, w))
    weg = []
    v = t
    while v != o:
        u, e = vorg[v]
        weg.append(e)
        v = u
    return weg[::-1]


def kuerzeste_wege(inst) -> list:
    """Je Ware der kürzeste Weg als Liste von Kantenindizes."""
    return [kuerzester_weg(inst, o, t) for (o, t, _) in inst.waren]


def lasten_kuerzeste_wege(inst) -> list:
    """Last je Kante, wenn jede Ware ungeteilt ihren kürzesten Weg nimmt."""
    last = [0] * len(inst.kanten)
    for (_, _, d), weg in zip(inst.waren, kuerzeste_wege(inst)):
        for e in weg:
            last[e] += d
    return last


def kosten_nur1(inst) -> int:
    """C(nur 1) = Σ Bedarf · kürzester Abstand (eine ganze Zahl): der Entwurf ohne Rabatt, mit lauter Einheitsmodulen."""
    last = lasten_kuerzeste_wege(inst)
    return sum(inst.laenge[e] * last[e] for e in range(len(last)))


def entwurf_aus_lasten(inst, last: list, gamma: float, stufen: tuple):
    """Zu gegebenen Lasten je Kante die billigste Modulmischung je Kante. Rückgabe (Kosten, y), y[e] = Modulzahlen je Stufe."""
    m = MOD.deckung(gamma, stufen, max(last + [0]))
    y = tuple(m[l].zahl for l in last)
    kosten = sum(inst.laenge[e] * m[last[e]].kosten for e in range(len(last)))
    return kosten, y


def sp_heuristik(inst, gamma: float, stufen: tuple):
    """Kürzeste-Wege-Heuristik. Rückgabe (Kosten, y, Last je Kante)."""
    last = lasten_kuerzeste_wege(inst)
    kosten, y = entwurf_aus_lasten(inst, last, gamma, stufen)
    return kosten, y, last
