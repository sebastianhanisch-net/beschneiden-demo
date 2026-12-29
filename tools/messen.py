"""Rechnet die Messreihen der Demo vorab und schreibt sie nach messung/.

    python tools/messen.py            # alles (die Partien dauern lange)
    python tools/messen.py schnell    # ohne Partien

Höchstens 4 Threads (THREADS).

1. kosten.json: Knoten bis zu fester Tiefe über zwölf feste Stellungen, je Variante (ohne, jede Regel einzeln, alle drei, Abtauschwert,
   zusammen), dazu wie oft jede Regel gegriffen hat.
2. regeln.json: dieselben Varianten bei Tiefe 5 an 200 Eröffnungsstellungen: Knoten, gewählter Zug und um wie viel der Zug schlechter oder
   besser bewertet ist als der Zug ohne Beschneiden.
3. partien.json: Partien zwischen zwei Einstellungen bei fester Knotenzahl je Zug, 200 Eröffnungen mit getauschten Farben;
   gespeichert wird je Eröffnung das Ergebnis beider Partien in halben Punkten der ersten Einstellung.
4. abtausch.json: der Abtauschwert des Kerns gegen das vollständige Aufzählen aller Schlagfolgen auf dem Feld (tools/abtausch_voll.py),
   für jeden Schlagzug der 212 Stellungen und von 1.000 Zufallsstellungen (SplitMix64).
5. schach.json: Knoten mit und ohne Schachverlängerung (Fußnote).
6. andere.json: zum Vergleich, wie oft sich der gewählte Zug ändert, wenn eine andere Technik fehlt (Tabelle, Sortierung, Null-Zug, Kürzung).
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))     # schach_ref für den Vergleich mit Fesselungen

import schachkern  # noqa: E402

import bsn_algorithm as A  # noqa: E402
import bsn_constants as C  # noqa: E402

ERGEBNIS = ROOT / "messung"
THREADS = int(os.environ.get("BSN_THREADS", "4"))


def zugfolgen() -> list[list[str]]:
    zeilen = (ERGEBNIS / "eroeffnungen_200.txt").read_text(encoding="utf-8").split("\n")
    return [z.split() for z in zeilen if z]


def stellungen() -> list[str]:
    """Die 200 Stellungen nach je sechs Eröffnungszügen."""
    return [schachkern.stand(C.START, z)["fen"] for z in zugfolgen()]


def _je(fens, funktion):
    with ThreadPoolExecutor(THREADS) as pool:
        return list(pool.map(funktion, fens))


def _median(werte: list[float]) -> float:
    s = sorted(werte)
    n = len(s)
    return (s[(n - 1) // 2] + s[n // 2]) / 2


# ---------- 1. Kosten bis zu fester Tiefe ----------


def kosten_zeile(t: int) -> dict:
    ergebnisse = {name: _je(C.ZWOELF, lambda f, w=woerter: A.suche(f, A.einstellung_text(w), t)) for name, woerter in C.VARIANTEN}
    ohne = ergebnisse[C.VARIANTEN[0][0]]
    varianten = []
    for name, _ in C.VARIANTEN:
        e = ergebnisse[name]
        varianten.append({
            "name": name,
            "knoten": sum(x["knoten"] for x in e),
            "faktor_median": round(_median([o["knoten"] / x["knoten"] for o, x in zip(ohne, e)]), 4),
            "gleich": sum(o["zug"] == x["zug"] for o, x in zip(ohne, e)),
            "rfp": sum(x["statistik"]["rfp"] for x in e),
            "fut": sum(x["statistik"]["fut"] for x in e),
            "lmp": sum(x["statistik"]["lmp"] for x in e),
            "see_weg": sum(x["statistik"]["see_weg"] for x in e),
        })
    return {"tiefe": t, "stellungen": len(C.ZWOELF), "varianten": varianten}


def kosten(tiefen=C.KOSTEN_TIEFEN) -> list[dict]:
    out = []
    for t in tiefen:
        out.append(kosten_zeile(t))
        print("kosten", t, [(v["name"], v["knoten"], v["gleich"]) for v in out[-1]["varianten"]], flush=True)
    return out


# ---------- 2. Regeln an 200 Stellungen ----------


def wert_nach(fen: str, zug: str, tiefe: int) -> int:
    """Wert des Zugs aus Sicht des Ziehenden: die Folgestellung ohne Beschneiden mit einer Tiefe weniger gesucht, Vorzeichen gedreht."""
    d = schachkern.stand(fen, [zug])
    if d["ende"]:
        return 30000 if d["ende"] == "matt" else 0
    return -A.suche(d["fen"], C.BASIS, tiefe - 1)["wert"]


def regel_daten(fens: list[str], varianten=C.VARIANTEN, tiefe: int = C.REGEL_TIEFE) -> list[dict]:
    """Je Variante und Stellung: angesehene Knoten, gewählter Zug und `diff`: wie viel schlechter der Zug bewertet ist als der Zug ohne
    Beschneiden (beide mit `wert_nach` ohne Beschneiden bewertet, 0 bei gleichem Zug, negativ: besser). Die erste Variante ist die Basis."""
    ergebnisse = {name: _je(fens, lambda f, w=woerter: A.suche(f, A.einstellung_text(w), tiefe)) for name, woerter in varianten}
    ohne = ergebnisse[varianten[0][0]]

    @lru_cache(maxsize=None)
    def wert(fen, zug):
        return wert_nach(fen, zug, tiefe)

    def diff(x):
        fen, a, b = x
        return 0 if a == b else wert(fen, a) - wert(fen, b)

    out = []
    for name, _ in varianten:
        e = ergebnisse[name]
        out.append({
            "name": name, "tiefe": tiefe, "knoten": [x["knoten"] for x in e], "zug": [x["zug"] for x in e],
            "diff": _je([(f, o["zug"], x["zug"]) for f, o, x in zip(fens, ohne, e)], diff),
        })
        print("regeln", name, sum(out[-1]["knoten"]), sum(d != 0 for d in out[-1]["diff"]), flush=True)
    return out


def regeln() -> list[dict]:
    return regel_daten(stellungen())


# ---------- 2b. Zum Vergleich: andere Techniken ----------

ANDERE = (("Transpositionstabelle", "tt"), ("Zugsortierung", "order"), ("Null-Zug", "nmp"), ("späte Züge kürzen", "lmr"))


def andere_daten(fens: list[str], tiefe: int = C.REGEL_TIEFE) -> list[dict]:
    """In wie vielen Stellungen wählt die Engine denselben Zug, wenn eine andere Technik fehlt (gegen die Engine mit allen, ohne Beschneiden)?"""
    basis = _je(fens, lambda f: A.suche(f, C.BASIS, tiefe)["zug"])
    out = []
    for name, wort in ANDERE:
        woerter = ",".join(w for w in C.BASIS.split(",") if w != wort)
        zuege = _je(fens, lambda f, w=woerter: A.suche(f, w, tiefe)["zug"])
        out.append({"ohne": name, "tiefe": tiefe, "stellungen": len(fens), "gleich": sum(a == b for a, b in zip(basis, zuege))})
    return out


# ---------- Fußnote: Schachverlängerung ----------


def schach_zeile(t: int) -> dict:
    ohne = _je(C.ZWOELF, lambda f: A.suche(f, C.BASIS, t))
    mit = _je(C.ZWOELF, lambda f: A.suche(f, A.einstellung_text("chk"), t))
    return {"tiefe": t, "stellungen": len(C.ZWOELF), "ohne": sum(x["knoten"] for x in ohne), "mit": sum(x["knoten"] for x in mit),
            "gleich": sum(o["zug"] == m["zug"] for o, m in zip(ohne, mit))}


def schachverlaengerung(tiefen=(5, 6)) -> list[dict]:
    return [schach_zeile(t) for t in tiefen]


# ---------- 3. Partien ----------


def partien(duell: dict, eroeffnungen: list[list[str]], threads: int = THREADS) -> list[str]:
    paare = schachkern.duell(duell["a"], duell["b"], eroeffnungen, duell["knoten"], threads)
    return [f"{x}{y}" for x, y in paare]


# ---------- 4. Abtauschwert gegen vollständiges Aufzählen ----------


def abtausch_vergleich(fens: list[str]) -> dict:
    """Für jeden Schlagzug jeder Stellung: Abtauschwert des Kerns und vollständiges Aufzählen (alle Reihenfolgen der Schläger)."""
    from tools import abtausch_voll as V

    zahl, weg_kern, weg_voll, abweichungen = 0, 0, 0, []
    mit_fessel, zu_unrecht_weg, zu_unrecht_da = [], 0, 0
    for fen in fens:
        for zug in A.schlagzuege(fen):
            kern = schachkern.abtausch(fen, zug)[0]
            voll = V.abtausch(fen, zug)
            erlaubt = V.abtausch_erlaubt(fen, zug)
            zahl += 1
            weg_kern += kern < 0
            weg_voll += voll < 0
            if kern != voll:
                abweichungen.append([fen, zug, kern, voll])
            if kern != erlaubt:
                mit_fessel.append([fen, zug, kern, erlaubt])
            zu_unrecht_weg += kern < 0 <= erlaubt
            zu_unrecht_da += erlaubt < 0 <= kern
    return {"stellungen": len(fens), "schlagzuege": zahl, "weg_kern": weg_kern, "weg_voll": weg_voll, "abweichungen": abweichungen,
            "erlaubt_anders": len(mit_fessel), "erlaubt_abweichungen": mit_fessel, "weg_obwohl_gut": zu_unrecht_weg, "da_obwohl_schlecht": zu_unrecht_da}


def splitmix64(x: int) -> tuple[int, int]:
    """Zufallsquelle: (neuer Zustand, Zahl) wie im Rechenkern."""
    x = (x + 0x9E3779B97F4A7C15) % 2**64
    z = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) % 2**64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) % 2**64
    return x, z ^ (z >> 31)


def zufallsstellungen(anzahl: int, seed: int = 1) -> list[str]:
    """Stellungen nach 10 bis 50 zufälligen erlaubten Halbzügen ab der Startstellung (SplitMix64, `seed`): viele Figuren stehen
    ungedeckt oder mehrfach angegriffen, gut für den Abtauschwert."""
    zustand, out = seed, []
    while len(out) < anzahl:
        zustand, z = splitmix64(zustand)
        halbzuege = 10 + z % 41
        fen = C.START
        for _ in range(halbzuege):
            legal = schachkern.stand(fen)["legal"]
            if not legal or schachkern.stand(fen)["ende"]:
                break
            zustand, z = splitmix64(zustand)
            fen = schachkern.stand(fen, [sorted(legal)[z % len(legal)]])["fen"]
        else:
            if not schachkern.stand(fen)["ende"]:
                out.append(fen)
    return out


ZUFALL_ANZAHL = 1000


def abtausch() -> dict:
    return {
        "eroeffnung": abtausch_vergleich(stellungen() + list(C.ZWOELF)),
        "zufall": abtausch_vergleich(zufallsstellungen(ZUFALL_ANZAHL)),
    }


def schreibe(name: str, daten) -> None:
    (ERGEBNIS / name).write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")).replace("},{", "},\n{") + "\n",
                                 encoding="utf-8", newline="\n")
    print(name, "geschrieben", flush=True)


if __name__ == "__main__":
    nur = [a for a in sys.argv[1:] if a != "schnell"]
    if not nur or "kosten" in nur:
        schreibe("kosten.json", kosten())
    if not nur or "andere" in nur:
        schreibe("andere.json", andere_daten(stellungen()))
    if not nur or "schach" in nur:
        schreibe("schach.json", schachverlaengerung())
    if not nur or "abtausch" in nur:
        schreibe("abtausch.json", abtausch())
    if not nur or "regeln" in nur:
        schreibe("regeln.json", regeln())
    if "schnell" not in sys.argv and (not nur or "partien" in nur):
        datei = ERGEBNIS / "partien.json"       # fertige Vergleiche bleiben, der Lauf ist fortsetzbar (Datei löschen: alles neu)
        ergebnisse = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else []
        fertig = [{k: d[k] for k in ("name", "a", "b", "knoten")} for d in ergebnisse]
        for duell in C.DUELLE:
            if duell in fertig:
                continue
            ergebnisse.append({**duell, "paare": partien(duell, zugfolgen())})
            schreibe("partien.json", ergebnisse)
            print(duell["name"], duell["knoten"], flush=True)
