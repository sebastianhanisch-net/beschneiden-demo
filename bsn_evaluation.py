"""Kennzahlen und Verdikte (reine Funktionen) sowie das Lesen der vorab gerechneten Messreihen."""

from __future__ import annotations

import json
import math
from pathlib import Path

from schach_wert import ist_matt, wert_text, zahl

MESSUNG = Path(__file__).resolve().parent / "messung"


def lade(name: str):
    return json.loads((MESSUNG / name).read_text(encoding="utf-8"))


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def anteil(teil: int, ganz: int, stellen: int = 1) -> str:
    """"0,7 %" (Anteil mit Nachkommastellen)."""
    return f"{komma(100 * teil / ganz, stellen)} %" if ganz else "–"


def bauern(wert: int) -> str:
    """Hundertstelbauern als Bauern mit Vorzeichen: "+0,5", "0,0"."""
    return "0,0" if wert == 0 else f"{wert / 100:+.1f}".replace(".", ",")


def schranke_text(wert: int, alpha: int, beta: int) -> str:
    """Der Wert einer Rechnung im Knoten ist nur eine Schranke: höchstens alpha oder mindestens beta, dazwischen genau."""
    if ist_matt(wert):
        return wert_text(wert)
    if wert <= alpha:
        return f"≤ {wert_text(wert)}"
    if wert >= beta:
        return f"≥ {wert_text(wert)}"
    return wert_text(wert)


# ---------- Verdikt zur Stellung ----------


def verdikt(zug_ohne: str, wert_ohne: int, zug_mit: str, wert_mit: int, knoten_ohne: int, knoten_mit: int, tiefe: int, schalter: int,
            schwelle: int = 50) -> tuple[str, str]:
    """(Art, Text) zur Kernfrage „Ging hier etwas verloren?“. `zug_ohne`/`zug_mit`: Schreibweise des besten Zugs; die Werte sind das, was die
    jeweilige Suche dafür erwartet; `knoten_*`: angesehene Stellungen bei derselben Tiefe; `schalter`: Zahl der eingeschalteten Schalter."""
    if not schalter:
        return "info", "Kein Schalter ist an: beide Suchen sind dieselbe. Schalten Sie in der Seitenleiste eine Regel ein."
    matt_ohne = ist_matt(wert_ohne) and wert_ohne > 0
    matt_mit = ist_matt(wert_mit) and wert_mit > 0
    if matt_ohne and not matt_mit:
        return "warning", (f"Bei Tiefe {tiefe} sieht die Suche ohne die Schalter schon das Matt ({zug_ohne}), die mit Schaltern nicht: Sie spielt "
                           f"{zug_mit} ({wert_text(wert_mit)}). Durch das Weglassen reicht diese Tiefe dafür noch nicht.")
    if matt_mit and not matt_ohne:
        return "info", (f"Hier sieht die Suche mit den Schaltern bei Tiefe {tiefe} schon das Matt ({zug_mit}), die ohne noch nicht. Das Weglassen "
                        "verändert auch die Reihenfolge und die Tabelle der Suche; es kann früher oder später finden.")
    if zug_ohne != zug_mit and abs(wert_ohne - wert_mit) >= schwelle:
        return "warning", (f"Mit den Schaltern wählt die Suche bei Tiefe {tiefe} einen anderen Zug: ohne sie {zug_ohne} ({wert_text(wert_ohne)}), "
                           f"mit {zug_mit} ({wert_text(wert_mit)}). Welcher wirklich besser ist, zeigt erst eine tiefere Suche.")
    if zug_ohne != zug_mit:
        return "info", (f"Verschiedene Züge bei Tiefe {tiefe} ({zug_ohne} und {zug_mit}), aber ähnlich bewertet "
                        f"({wert_text(wert_ohne)} und {wert_text(wert_mit)}).")
    if knoten_mit < knoten_ohne:
        return "success", (f"Gleicher Zug ({zug_mit}) bei Tiefe {tiefe} mit {komma(knoten_ohne / knoten_mit)}-mal weniger Knoten: "
                           f"{zahl(knoten_mit)} statt {zahl(knoten_ohne)}.")
    return "info", (f"Gleicher Zug ({zug_mit}); hier sparen die Schalter bei Tiefe {tiefe} nichts ({zahl(knoten_mit)} statt "
                    f"{zahl(knoten_ohne)} Knoten).")


# ---------- Verdikt zum Blick in eine Stellung ----------

ABBRUCH_TEXT = {
    "weit_ueber_schranke": "Die Bewertung liegt schon so weit über der Schranke, dass die Suche keinen einzigen Zug rechnet.",
    "null_zug": "Schon der Null-Zug (einmal aussetzen) kommt über die Schranke: die Suche rechnet keinen Zug.",
    "tabelle": "Die Tabelle kennt die Antwort aus einer früheren Rechnung: die Suche rechnet keinen Zug.",
}


def verdikt_knoten(abbruch: str, anzahl: dict, legal: int, im_schach: bool, schalter: int) -> tuple[str, str]:
    """`anzahl`: je Status die Zahl der Züge (siehe bsn_algorithm.zaehle); `legal`: erlaubte Züge der Stellung."""
    if abbruch:
        return "info", ABBRUCH_TEXT[abbruch] + f" Erlaubt wären {legal} Züge."
    if im_schach:
        return "info", "Die Seite am Zug steht im Schach: dann wird nach keiner der drei Regeln etwas weggelassen."
    zu_wenig, zu_spaet = anzahl["bringt_nicht_genug"], anzahl["spaeter_zug"]
    gerechnet = anzahl["gerechnet"]
    rest = f"{gerechnet} {'Zug' if gerechnet == 1 else 'Züge'} gerechnet"
    if anzahl["nach_schnitt"]:
        rest += f", {anzahl['nach_schnitt']} nach einem Schnitt nicht mehr nötig"
    weg = zu_wenig + zu_spaet
    if weg:
        if zu_wenig and zu_spaet:
            grund = (f"{zu_wenig}, weil sie die Schranke voraussichtlich nicht erreichen, und {zu_spaet}, weil sie zu spät an der Reihe sind")
            satz = f"{weg} der {legal} Züge werden ungesehen weggelassen: {grund}."
        else:
            grund = "sie die Schranke voraussichtlich nicht erreichen" if zu_wenig else "sie zu spät an der Reihe sind"
            satz = f"{weg} der {legal} Züge {'wird' if weg == 1 else 'werden'} ungesehen weggelassen, weil {grund}."
        return "success", f"{satz} {rest}."
    if not schalter:
        return "info", f"Ohne Schalter wird nichts weggelassen: {rest}."
    return "info", f"Mit diesen Einstellungen wird kein Zug weggelassen: {rest}."


# ---------- Verdikt zum Abtausch ----------


def verdikt_abtausch(werte: list[int], see_an: bool, im_schach: bool) -> tuple[str, str]:
    """`werte`: Abtauschwert je Schlagzug der Stellung."""
    if not werte:
        return "info", "In dieser Stellung gibt es keinen Schlagzug."
    verlust = sum(w < 0 for w in werte)
    text = f"{verlust} von {len(werte)} Schlagzügen {'verliert' if verlust == 1 else 'verlieren'} nach der Abtauschrechnung Material."
    if im_schach:
        return "info", text + " Im Schach lässt die Ruhesuche trotzdem keinen Zug aus."
    if not verlust:
        return "info", text + " Es gibt nichts wegzulassen."
    if see_an:
        return "success", text + " Die Ruhesuche rechnet sie nicht mit."
    return "info", text + " Der Schalter „Abtauschwert“ ist aus: die Ruhesuche rechnet sie trotzdem mit."


# ---------- Messreihen ----------


def kosten_variante(zeile: dict, name: str) -> dict:
    return next(v for v in zeile["varianten"] if v["name"] == name)


def verdikt_kosten(zeilen: list[dict], tiefe: int) -> tuple[str, str]:
    """`zeilen`: kosten.json; nimmt die Zeile der Tiefe `tiefe`."""
    z = next(x for x in zeilen if x["tiefe"] == tiefe)
    ohne = kosten_variante(z, "ohne Beschneiden")["knoten"]
    drei = kosten_variante(z, "alle drei Regeln")
    see = kosten_variante(z, "Abtauschwert")
    lmp = kosten_variante(z, "späte stille Züge auslassen")
    return "info", (f"Bei Tiefe {tiefe} über {z['stellungen']} Stellungen: die drei Regeln zusammen brauchen {komma(ohne / drei['knoten'], 2)}-mal "
                    f"weniger Knoten und wählen in {drei['gleich']} Stellungen denselben Zug; der Abtauschwert braucht "
                    f"{komma(ohne / see['knoten'], 2)}-mal weniger und wählt in {see['gleich']} denselben. Die Regel für späte stille Züge allein "
                    f"ändert den Zug in {z['stellungen'] - lmp['gleich']} Stellungen.")


def regel_zusammen(zeilen: list[dict], schwelle: int = 50) -> list[dict]:
    """Aus den Werten je Stellung: Knoten zusammen, Stellungen mit gleichem Zug wie ohne Beschneiden, mit schlechter und besser bewertetem Zug.
    Die erste Zeile ist die Basis."""
    ohne = zeilen[0]
    return [{
        "name": z["name"], "tiefe": z["tiefe"], "stellungen": len(z["zug"]), "knoten": sum(z["knoten"]),
        "gleich": sum(a == b for a, b in zip(ohne["zug"], z["zug"])),
        "schlechter": sum(d >= schwelle for d in z["diff"]),
        "besser": sum(-d >= schwelle for d in z["diff"]),
    } for z in zeilen]


def verdikt_regeln(zeilen: list[dict]) -> tuple[str, str]:
    """`zeilen`: Ergebnis von `regel_zusammen`."""
    je = {z["name"]: z for z in zeilen}
    drei = je["alle drei Regeln"]
    return "info", (f"Bei Tiefe {drei['tiefe']} und {drei['stellungen']} Eröffnungsstellungen wählen die drei Regeln zusammen in "
                    f"{drei['gleich']} Stellungen denselben Zug wie ohne sie. Ein mindestens einen halben Bauern schlechter bewerteter Zug "
                    f"kommt in {drei['schlechter']} Stellungen vor, ein so viel besser bewerteter in {drei['besser']}.")


def fussnote_schach(b: dict, knoten: list[dict]) -> str:
    """Fußnote zur Schachverlängerung: Partien (bilanz) und Knoten (schach.json)."""
    urteil = {"offen": "kein nachweisbarer Nutzen", "besser": "ein nachweisbarer Vorsprung", "schlechter": "schwächer"}[belegt(b)]
    mehr = " und ".join(f"{komma(100 * (z['mit'] / z['ohne'] - 1), 0)} %" for z in knoten)
    tiefen = " und ".join(str(z["tiefe"]) for z in knoten)
    return ("Fußnote **Schachverlängerung** (steht die Seite am Zug im Schach, wird die Stellung einen Halbzug tiefer gerechnet): in der vollen "
            f"Engine {b['elo']:+.0f} Elo ({b['von']:+.0f} bis {b['bis']:+.0f}), {urteil}; bei Tiefe {tiefen} braucht sie {mehr} mehr Knoten "
            f"({knoten[0]['stellungen']} Stellungen). Stockfish führt sie seit Version 16.1 nicht mehr.")


def bilanz(paare: list[str]) -> dict:
    """Siege, Remis, Niederlagen und Elo-Unterschied aus Sicht der ersten Einstellung. Jedes Paar sind zwei Partien derselben Eröffnung mit
    getauschten Farben, je in halben Punkten; der Fehlerbereich (95 %) rechnet mit dem Mittel je Paar."""
    ergebnisse = [(int(p[0]), int(p[1])) for p in paare]
    alle = [x for p in ergebnisse for x in p]
    mittel = [(a + b) / 4 for a, b in ergebnisse]
    n = len(mittel)
    m = sum(mittel) / n
    se = math.sqrt(sum((x - m) ** 2 for x in mittel) / (n - 1) / n)

    def elo(s: float) -> float:
        return -400 * math.log10(1 / min(0.999, max(0.001, s)) - 1)

    return {
        "partien": len(alle), "siege": alle.count(2), "remis": alle.count(1), "niederlagen": alle.count(0),
        "elo": elo(m), "von": elo(m - 1.96 * se), "bis": elo(m + 1.96 * se),
    }


def belegt(b: dict) -> str:
    """Was der 95-%-Bereich hergibt."""
    if b["von"] > 0:
        return "besser"
    if b["bis"] < 0:
        return "schlechter"
    return "offen"


def verdikt_partien(duelle: list[tuple[str, dict]]) -> tuple[str, str]:
    """`duelle`: (Name, bilanz) je Vergleich, aus Sicht der Seite mit der Technik."""
    if not duelle:
        return "info", "Keine Partien gespeichert."
    gruppen = {k: [n for n, b in duelle if belegt(b) == k] for k in ("besser", "schlechter", "offen")}
    teile = []
    if gruppen["besser"]:
        teile.append("nachweisbar besser mit: " + ", ".join(gruppen["besser"]))
    if gruppen["schlechter"]:
        teile.append("nachweisbar **schwächer** mit: " + ", ".join(gruppen["schlechter"]))
    if gruppen["offen"]:
        teile.append("offen (Bereich enthält null): " + ", ".join(gruppen["offen"]))
    text = (f"Von {len(duelle)} Vergleichen (95-%-Bereich je Vergleich, ohne Korrektur für die Zahl der Vergleiche): "
            + "; ".join(teile) + ".")
    if gruppen["schlechter"]:
        return "warning", text
    return ("success" if not gruppen["offen"] else "info"), text
