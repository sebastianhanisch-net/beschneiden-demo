"""Suche mit und ohne Beschneiden über den Rechenkern `schachkern` (Rust), dazu die Zugtabelle eines inneren Knotens und der Abtauschwert."""

from __future__ import annotations

import schachkern

import bsn_constants as C
from schach_brett import lies_fen

STATUS_TEXT = {
    "gerechnet": "gerechnet",
    "bringt_nicht_genug": "weg: zu wenig",
    "spaeter_zug": "weg: zu spät",
    "nach_schnitt": "nicht nötig",
}


def einstellung_text(woerter: str) -> str:
    """Einstellungen des Kerns: die Engine bis zum Stück davor, dazu die genannten Wörter."""
    return f"{C.BASIS},{woerter}" if woerter else C.BASIS


def einstellung(rfp: bool = False, fut: bool = False, lmp: bool = False, see: bool = False) -> str:
    an = {"rfp": rfp, "fut": fut, "lmp": lmp, "see": see}
    return einstellung_text(",".join(w for w in C.SCHALTER if an[w]))


def stand(stellung: str, zuege: tuple = ()) -> dict:
    d = schachkern.stand(C.STELLUNGEN[stellung][1], list(zuege))
    d["gespielt"] = list(zuege)
    return d


def suche(fen: str, modus: str, tiefe: int, knoten: int = 0, zuege: tuple = ()) -> dict:
    """`zuege`: seit `fen` gespielte Züge. Die Suche sieht damit, welche Stellungen schon da waren (Wiederholung zählt als Remis)."""
    return schachkern.suche(fen, modus, tiefe, knoten, list(zuege))


# ---------- Blick in eine Stellung ----------


def bewertung(fen: str) -> int:
    """Augenschein-Bewertung ohne Suche, aus Sicht der Seite am Zug (Hundertstelbauern)."""
    return schachkern.bewerte(fen, "eval=full")


def schranke(statisch: int, abstand: float) -> int:
    """Die Schranke: Bewertung jetzt plus Abstand in Bauern."""
    return statisch + round(abstand * 100)


def knoten_protokoll(fen: str, modus: str, resttiefe: int, abstand: float) -> dict:
    """Die Stellung als innerer Knoten: Was passiert mit jedem Zug, wenn die Seite am Zug schon `schranke` sicher hat? Gefragt wird nur,
    ob ein Zug mehr bringt (Fenster der Breite 1)."""
    statisch = bewertung(fen)
    alpha = schranke(statisch, abstand)
    d = schachkern.protokoll(fen, modus, resttiefe, 1, alpha, alpha + 1)
    d["alpha"] = alpha
    d["bewertung"] = statisch
    d["schach"] = schachkern.stand(fen)["schach"]
    return d


def zugzeilen(prot: dict) -> list[dict]:
    """Je Zug in der Prüfreihenfolge: Nummer, Zug, still oder nicht, Schicksal, Wert der Rechnung (nur bei gerechneten Zügen), Knoten."""
    zeilen = []
    for nr, z in enumerate(prot["zeilen"], start=1):
        zeilen.append({
            "nr": nr, "zug": z["zug"], "still": z["ruhig"], "status": z["status"],
            "wert": z["versuche"][-1][3] if z["versuche"] else None, "knoten": z["knoten"],
        })
    return zeilen


def zaehle(zeilen: list[dict]) -> dict:
    return {s: sum(z["status"] == s for z in zeilen) for s in STATUS_TEXT}


# ---------- Abtauschwert ----------


def schlagzuege(fen: str) -> list[str]:
    """Alle erlaubten Schlagzüge (UCI), en passant eingeschlossen."""
    figuren = lies_fen(fen)
    out = []
    for zug in schachkern.stand(fen)["legal"]:
        von, nach = zug[:2], zug[2:4]
        if nach in figuren or (figuren[von].lower() == "p" and von[0] != nach[0]):
            out.append(zug)
    return out


def abtausch(fen: str, zug: str) -> dict:
    """Abtauschwert aus Sicht der Seite am Zug und die Schlagfolge des Kerns: (Feld, Figur, Bilanz aus Sicht des jeweils Schlagenden)."""
    wert, folge = schachkern.abtausch(fen, zug)
    return {"zug": zug, "wert": wert, "folge": folge}


def abtausch_tabelle(fen: str) -> list[dict]:
    return [abtausch(fen, z) for z in schlagzuege(fen)]


def in_ruhesuche_weg(wert: int, im_schach: bool) -> bool:
    """Die Ruhesuche lässt (mit dem Schalter „Abtauschwert“) verlierende Schlagzüge aus, außer im Schach."""
    return wert < 0 and not im_schach


def stand_nach(fen: str, zug: str) -> dict:
    """Die Stellung nach einem Zug (für die Frage, ob er Schach gibt)."""
    return schachkern.stand(fen, [zug])
