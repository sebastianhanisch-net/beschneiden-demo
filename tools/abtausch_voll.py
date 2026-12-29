"""Zweiter Rechenweg für den Abtauschwert: alle Schlagfolgen auf dem Zielfeld vollständig aufzählen (eigenes Python).

Der Rechenkern schlägt immer mit der billigsten Figur, die gerade auf das Feld zielt. Hier darf jede Seite jede ihrer Figuren nehmen
oder aufhören, und es wird jede Reihenfolge durchprobiert. Fesselungen beachten beide Rechenwege nicht. Die Könige schlagen nur, wenn das
Feld danach von keiner gegnerischen Figur mehr angegriffen ist.

Daneben `abtausch_erlaubt`: dieselbe Aufzählung, aber nur mit erlaubten Schlagzügen (gefesselte Figuren und Schach beachtet; Regeln aus
tests/schach_ref.py). Damit lässt sich messen, wie oft das Weglassen der Fesselungen den Wert ändert."""

from __future__ import annotations

WERT = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}


def _brett(fen: str) -> tuple[dict, bool]:
    teile = fen.split()
    brett = {}
    for i, reihe in enumerate(teile[0].split("/")):
        x = 0
        for z in reihe:
            if z.isdigit():
                x += int(z)
            else:
                brett[(x, 7 - i)] = z
                x += 1
    return brett, teile[1] == "w"


def _frei(brett: dict, von, nach) -> bool:
    dx = (nach[0] > von[0]) - (nach[0] < von[0])
    dy = (nach[1] > von[1]) - (nach[1] < von[1])
    x, y = von[0] + dx, von[1] + dy
    while (x, y) != nach:
        if (x, y) in brett:
            return False
        x, y = x + dx, y + dy
    return True


def angreifer(brett: dict, ziel, weiss: bool) -> list:
    """Alle Felder mit Figuren der Farbe `weiss`, die jetzt auf `ziel` zielen (auch hinter bereits gezogenen Figuren her)."""
    out = []
    for feld, figur in brett.items():
        if figur.isupper() != weiss or feld == ziel:
            continue
        art = figur.lower()
        dx, dy = ziel[0] - feld[0], ziel[1] - feld[1]
        if art == "p":
            trifft = dy == (1 if weiss else -1) and abs(dx) == 1
        elif art == "n":
            trifft = sorted((abs(dx), abs(dy))) == [1, 2]
        elif art == "k":
            trifft = max(abs(dx), abs(dy)) == 1
        else:
            gerade, schraeg = dx == 0 or dy == 0, abs(dx) == abs(dy)
            trifft = ((art in "rq" and gerade) or (art in "bq" and schraeg)) and _frei(brett, feld, ziel)
        if trifft:
            out.append(feld)
    return out


def _weiter(brett: dict, ziel, weiss: bool) -> int:
    """Bestes Ergebnis für die Seite `weiss` im Rest des Abtauschs auf `ziel`: aufhören (0) oder mit irgendeiner Figur schlagen."""
    beste = 0
    for feld in angreifer(brett, ziel, weiss):
        figur = brett[feld]
        neu = dict(brett)
        del neu[feld]
        if figur.lower() == "k" and angreifer(neu, ziel, not weiss):
            continue
        beute = WERT[neu[ziel].lower()]
        neu[ziel] = figur
        beste = max(beste, beute - _weiter(neu, ziel, not weiss))
    return beste


def abtausch(fen: str, zug: str) -> int:
    """Wert des Schlagzugs `zug` (UCI) aus Sicht der ziehenden Seite, mit allen Schlagfolgen auf dem Zielfeld."""
    brett, weiss = _brett(fen)
    von = ("abcdefgh".index(zug[0]), int(zug[1]) - 1)
    nach = ("abcdefgh".index(zug[2]), int(zug[3]) - 1)
    figur = brett.pop(von)
    if nach in brett:
        beute = WERT[brett[nach].lower()]
    else:
        brett.pop((nach[0], von[1]))         # en passant
        beute = WERT["p"]
    brett[nach] = figur                       # eine Umwandlung bleibt unbeachtet: der Bauer zählt als Bauer (wie im Rechenkern)
    return beute - _weiter(brett, nach, not weiss)


def _erlaubt_weiter(R, st, ziel) -> int:
    beste = 0
    for zug, _ in R.legale(st):
        von, nach, _, art = zug
        if nach != ziel or art == "ep":
            continue
        beute = R.WERT[st.brett[ziel].lower()]
        neu = R.ziehe(st, (von, nach, "", ""))          # ohne Umwandlung: der Bauer zählt als Bauer
        beste = max(beste, beute - _erlaubt_weiter(R, neu, ziel))
    return beste


def abtausch_erlaubt(fen: str, zug: str) -> int:
    """Wie `abtausch`, aber jede Seite darf nur erlaubte Schlagzüge machen."""
    import schach_ref as R

    st = R.Stellung.aus_fen(fen)
    von, nach = R.feld_von(zug[:2]), R.feld_von(zug[2:4])
    art = "ep" if nach not in st.brett else ""
    beute = WERT["p"] if art == "ep" else WERT[st.brett[nach].lower()]
    return beute - _erlaubt_weiter(R, R.ziehe(st, (von, nach, "", art)), nach)
