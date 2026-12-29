"""Orakel: unabhängige Rechnungen gegen den Rechenkern.

1. Die drei Regeln, in Python neu geschrieben (stille Züge, Schach und Schachgebot aus `schach_ref.py`), gegen das Protokoll eines inneren
   Knotens: welcher Zug gerechnet, welcher weggelassen und welche Stellung ganz abgehakt wird.
2. Abgeschaltet: dieselbe Knotenzahl wie die Engine des Stücks davor (späte Züge).
3. Abtauschwert: gegen das vollständige Aufzählen aller Schlagfolgen auf dem Feld (tools/abtausch_voll.py) und von Hand.
4. Erzwungene Matts: ein eigener Mattlöser bestätigt, was die Suche mit und ohne Schalter findet.
"""

import itertools

import pytest
import schachkern

import bsn_algorithm as A
import bsn_constants as C
import schach_ref as R
from tools import abtausch_voll as V
from tools import messen

STELLEN = list(C.ZWOELF) + [C.STELLUNGEN[k][1] for k in ("tausch", "eroeffnung", "verfehlt")]
FENSTER = (-3.0, -1.5, 0.0, 0.5, 1.0, 2.0, 3.0, 6.0)
MATE_BOUND = 29000


def _merkmale(fen):
    """Je erlaubtem Zug (UCI): (still, gibt Schach) aus der Python-Referenz, dazu ob die Seite am Zug im Schach steht."""
    st = R.Stellung.aus_fen(fen)
    out = {}
    for zug, neu in R.legale(st):
        von, nach, umw, art = zug
        still = nach not in st.brett and art != "ep" and not umw
        out[R.uci(zug)] = (still, R.im_schach(neu))
    return out, R.im_schach(st)


def _erwartet(prot, merkmale, im_schach, resttiefe, rfp, fut, lmp):
    """Die Regeln, unabhängig geschrieben: (Abbruch, {Zug: Status}) aus Bewertung, Schranke und den Werten der gerechneten Züge."""
    statisch, alpha = prot["bewertung"], prot["alpha"]
    beta = alpha + 1
    if rfp and not im_schach and resttiefe <= 3 and statisch - 120 * resttiefe >= beta:
        return "weit_ueber_schranke", {}
    status = {}
    stille, nummer, beste, geschnitten = 0, 0, -32000, False
    for zeile in prot["zeilen"]:
        zug = zeile["zug"]
        still, schach_zug = merkmale[zug]
        if geschnitten:
            status[zug] = "nach_schnitt"
            continue
        nummer += 1
        stille += still
        darf_weg = not im_schach and still and not schach_zug and nummer > 1 and beste > -MATE_BOUND
        if darf_weg and fut and resttiefe <= 2 and statisch + 100 + 150 * (resttiefe - 1) <= alpha:
            status[zug] = "bringt_nicht_genug"
        elif darf_weg and lmp and resttiefe <= 3 and stille > 3 + 2 * resttiefe * resttiefe:
            status[zug] = "spaeter_zug"
        else:
            status[zug] = "gerechnet"
            wert = zeile["versuche"][-1][3]
            beste = max(beste, wert)
            geschnitten = wert >= beta
    return "", status


def _pruefen(fen, resttiefe, abstand, rfp, fut, lmp):
    prot = A.knoten_protokoll(fen, A.einstellung(rfp, fut, lmp), resttiefe, abstand)
    merkmale, im_schach = _merkmale(fen)
    assert prot["schach"] == im_schach
    if prot["statisch"] is not None:
        assert prot["statisch"] == prot["bewertung"] == schachkern.bewerte(fen, "eval=full")
    abbruch = prot["abbruch"]
    if abbruch in ("null_zug", "tabelle"):
        assert not (rfp and not im_schach and resttiefe <= 3 and prot["bewertung"] - 120 * resttiefe >= prot["alpha"] + 1)
        return "abbruch"
    erwartet_abbruch, status = _erwartet(prot, merkmale, im_schach, resttiefe, rfp, fut, lmp)
    assert abbruch == erwartet_abbruch, (fen, resttiefe, abstand)
    if abbruch:
        assert prot["zeilen"] == [] and prot["wert"] == prot["bewertung"]
        return "abbruch"
    assert sorted(z["zug"] for z in prot["zeilen"]) == sorted(merkmale)          # genau die erlaubten Züge, jeder einmal
    for z in prot["zeilen"]:
        assert z["ruhig"] == merkmale[z["zug"]][0], (fen, z["zug"])
        assert z["status"] == status[z["zug"]], (fen, resttiefe, abstand, z["zug"], z["status"], status[z["zug"]])
    return "".join(sorted({z["status"][0] for z in prot["zeilen"]}))


@pytest.mark.parametrize("resttiefe", [1, 2, 3])
def test_alle_drei_regeln_stimmen_mit_dem_protokoll(resttiefe):
    gesehen = set()
    for fen, abstand in itertools.product(STELLEN, FENSTER):
        gesehen.add(_pruefen(fen, resttiefe, abstand, True, True, True))
    # alle Fälle kamen vor: ganze Stellung abgehakt, zu wenig (b), zu spät (s), nach einem Schnitt nicht nötig (n)
    assert "abbruch" in gesehen and all(any(buchstabe in g for g in gesehen) for buchstabe in "bsn")


@pytest.mark.parametrize("rfp, fut, lmp", [(True, False, False), (False, True, False), (False, False, True), (False, False, False)])
def test_jede_regel_allein_und_gar_keine(rfp, fut, lmp):
    for fen, resttiefe, abstand in itertools.product(STELLEN[::2], (1, 2, 3), (-3.0, 0.5, 3.0)):
        _pruefen(fen, resttiefe, abstand, rfp, fut, lmp)


def test_bei_resttiefe_4_greift_keine_regel_mehr():
    for fen in STELLEN[:6]:
        for abstand in (-6.0, 0.5, 6.0):
            prot = A.knoten_protokoll(fen, A.einstellung(True, True, True), 4, abstand)
            assert prot["abbruch"] != "weit_ueber_schranke"
            assert not any(z["status"] in ("bringt_nicht_genug", "spaeter_zug") for z in prot["zeilen"])


# ---------- Abgeschaltet: die Engine des Stücks davor ----------

# Knoten über die zwölf Stellungen in der Engine des Stücks davor (spaete-zuege-demo, messung/kosten.json, Spalte „mit“)
KNOTEN_STUECK_DAVOR = {3: 25405, 4: 58047, 5: 192381}


@pytest.mark.parametrize("tiefe", sorted(KNOTEN_STUECK_DAVOR))
def test_alle_schalter_aus_ergibt_die_knoten_des_stuecks_davor(tiefe):
    ergebnisse = [schachkern.suche(f, A.einstellung(), tiefe) for f in C.ZWOELF]
    assert sum(e["knoten"] for e in ergebnisse) == KNOTEN_STUECK_DAVOR[tiefe]
    assert all(sum(e["statistik"][k] for k in ("rfp", "fut", "lmp", "see_weg")) == 0 for e in ergebnisse)


def test_das_wort_prune_ist_die_drei_schalter_zusammen():
    for fen in STELLEN[:8]:
        a = schachkern.suche(fen, A.einstellung(True, True, True), 4)
        b = schachkern.suche(fen, A.einstellung_text("prune"), 4)
        assert (a["knoten"], a["zug"], a["wert"]) == (b["knoten"], b["zug"], b["wert"])


# ---------- Abtauschwert ----------


def test_von_hand_zwei_angreifer_je_seite():
    """Auf d5 steht ein schwarzer Springer, angegriffen von Sc3 und Td1, gedeckt von e6 und Td8.
    Sc3xd5: +3,2 (Springer), e6xd5 -3,2, Td1xd5 +1, Td8xd5 -5: Weiß hört nach e6xd5 auf, Ergebnis 0.
    Td1xd5: +3,2, e6xd5 -5, Sc3xd5 +1: Weiß hört nach e6xd5 auf, Ergebnis 3,2 - 5 = -1,8."""
    fen = C.STELLUNGEN["tausch"][1]
    springer, turm = A.abtausch(fen, "c3d5"), A.abtausch(fen, "d1d5")
    assert (springer["wert"], turm["wert"]) == (0, -180)
    assert [(f, feld, b) for feld, f, b in springer["folge"]] == [("N", "c3", 320), ("p", "e6", 0), ("R", "d1", 100), ("r", "d8", 400)]
    assert [(f, feld, b) for feld, f, b in turm["folge"]] == [("R", "d1", 320), ("p", "e6", 180), ("N", "c3", -80), ("r", "d8", 400)]
    assert V.abtausch(fen, "c3d5") == 0 and V.abtausch(fen, "d1d5") == -180
    assert V.abtausch_erlaubt(fen, "c3d5") == 0 and V.abtausch_erlaubt(fen, "d1d5") == -180


def test_abtausch_gegen_vollstaendiges_aufzaehlen_auf_neuen_zufallsstellungen():
    """Eigene Zufallsstellungen (anderer Zufalls-Seed als die Messung): Kern und vollständiges Aufzählen stimmen überein."""
    zahl = 0
    for fen in messen.zufallsstellungen(120, seed=2026):
        for zug in A.schlagzuege(fen):
            assert schachkern.abtausch(fen, zug)[0] == V.abtausch(fen, zug), (fen, zug)
            zahl += 1
    assert zahl > 300


def test_billigste_figur_zuerst_ist_nicht_immer_die_beste_wahl():
    """Die Dame auf d3 hält den Läufer g5 als Riegel stehen: Schlägt sie zuerst (statt des billigeren Läufers), kann Weiß nicht zurückschlagen."""
    fen = "1nb1kNnr/1R2p3/7B/1prp1pb1/8/1P1q2P1/2PpPP1P/2QK1B1R w k - 4 1"
    assert schachkern.abtausch(fen, "c1d2")[0] == -470
    assert V.abtausch(fen, "c1d2") == -800 == V.abtausch_erlaubt(fen, "c1d2")


# ---------- Mattlöser ----------


def _folgen(st):
    for zug in R.pseudo(st):
        neu = R.ziehe(st, zug)
        if not R.im_schach(neu, st.weiss):
            yield zug, neu


def _erzwingt(st, n):
    """`st`: die verteidigende Seite ist am Zug. Gibt es in höchstens `n` Zügen des Angreifers (den eben gemachten mitgezählt) matt?"""
    schach = R.im_schach(st)
    if n == 1:
        return schach and next(_folgen(st), None) is None
    antworten = list(_folgen(st))
    if not antworten:
        return schach
    return all(any(_erzwingt(neu2, n - 1) for _, neu2 in sorted(_folgen(neu), key=lambda p: not R.im_schach(p[1]))) for _, neu in antworten)


def mattzuege(fen, n):
    return [R.uci(z) for z, neu in _folgen(R.Stellung.aus_fen(fen)) if _erzwingt(neu, n)]


# Stellungen mit Matt in 2 durch einen stillen Zug (aus dem Stück davor)
MATTS = [
    "2Q5/5Np1/5n2/8/3P1N1R/4P3/8/1k1K4 w - - 1 1",
    "8/5N2/3P1Q2/8/5N1R/4P3/k7/3K4 w - - 1 1",
    "8/2PN4/6Q1/4P3/2B3PP/5R2/8/k5K1 w - - 3 1",
    "8/3N4/6Q1/2P1P3/2B4P/k7/6P1/5RK1 w - - 1 1",
    "R7/3P4/8/4QN2/7P/2P2B2/5PP1/2k1K2R w K - 1 1",
]


@pytest.mark.parametrize("fen", MATTS)
def test_wird_ein_matt_gemeldet_dann_gibt_es_eins(fen):
    """Meldet die Suche mit allen Schaltern ein Matt in 2, ist ihr Zug unter den Lösungen des eigenen Mattlösers."""
    loesungen = mattzuege(fen, 2)
    assert loesungen and mattzuege(fen, 1) == []
    for tiefe in range(3, 7):
        e = A.suche(fen, A.einstellung(True, True, True, True), tiefe)
        if e["wert"] >= MATE_BOUND:
            assert e["wert"] == R.MATT - 3 and e["zug"] in loesungen, (tiefe, e["zug"])
    assert A.suche(fen, A.einstellung(True, True, True, True), 6)["wert"] == R.MATT - 3


def test_weit_ueber_der_schranke_verschiebt_hier_ein_matt_um_eine_tiefe():
    fen = MATTS[1]
    ohne = [A.suche(fen, A.einstellung(), t)["wert"] >= MATE_BOUND for t in (3, 4, 5, 6)]
    mit = [A.suche(fen, A.einstellung(rfp=True), t)["wert"] >= MATE_BOUND for t in (3, 4, 5, 6)]
    assert ohne == [False, False, True, True] and mit == [False, False, False, True]
