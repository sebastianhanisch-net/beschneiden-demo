"""Jeder Zweig der Verdikte mit Werten von Hand; die Elo-Rechnung an einfachen Fällen."""

import pytest

import bsn_evaluation as E


def test_ohne_schalter():
    art, text = E.verdikt("a", 0, "a", 0, 10, 10, 5, 0)
    assert art == "info" and "Kein Schalter" in text


def test_matt_nur_ohne_schalter_und_nur_mit():
    art, text = E.verdikt("Th4–h2", 29997, "Dc8–h8", 2112, 1000, 300, 4, 4)
    assert art == "warning" and "schon das Matt (Th4–h2)" in text and "Dc8–h8 (+21,1)" in text
    art, text = E.verdikt("Dc8–h8", 2112, "Th4–h2", 29997, 1000, 300, 4, 4)
    assert art == "info" and "schon das Matt (Th4–h2)" in text


def test_anderer_zug_mit_anderem_wert():
    art, text = E.verdikt("Df3×e4", -19, "Df3–f4", -101, 5683, 3973, 5, 4)
    assert art == "warning" and "Df3×e4 (-0,2)" in text and "Df3–f4 (-1,0)" in text and "tiefere Suche" in text


def test_anderer_zug_mit_aehnlichem_wert():
    art, text = E.verdikt("a", 100, "b", 120, 500, 300, 4, 1)
    assert art == "info" and "ähnlich" in text


def test_gleicher_zug_mit_und_ohne_ersparnis():
    art, text = E.verdikt("a", 0, "a", 0, 3000, 1000, 5, 4)
    assert art == "success" and "3,0-mal weniger Knoten" in text and "1.000 statt 3.000" in text
    art, text = E.verdikt("a", 0, "a", 0, 1000, 1200, 3, 1)
    assert art == "info" and "nichts" in text


def _anzahl(gerechnet=0, zu_wenig=0, zu_spaet=0, nach=0):
    return {"gerechnet": gerechnet, "bringt_nicht_genug": zu_wenig, "spaeter_zug": zu_spaet, "nach_schnitt": nach}


@pytest.mark.parametrize("abbruch", ["weit_ueber_schranke", "null_zug", "tabelle"])
def test_verdikt_knoten_abbruch(abbruch):
    art, text = E.verdikt_knoten(abbruch, _anzahl(), 46, False, 3)
    assert art == "info" and E.ABBRUCH_TEXT[abbruch] in text and "46" in text


def test_verdikt_knoten_faelle():
    assert "im Schach" in E.verdikt_knoten("", _anzahl(3), 3, True, 3)[1]
    art, text = E.verdikt_knoten("", _anzahl(15, 0, 31), 46, False, 3)
    assert art == "success" and "31 der 46 Züge werden ungesehen weggelassen, weil sie zu spät" in text and "15 Züge gerechnet" in text
    assert "weil sie die Schranke voraussichtlich nicht erreichen" in E.verdikt_knoten("", _anzahl(5, 41), 46, False, 3)[1]
    art, text = E.verdikt_knoten("", _anzahl(1, 2, 3), 6, False, 3)
    assert "5 der 6" in text and "2, weil" in text and "3, weil" in text and "1 Zug gerechnet" in text
    assert "wird ungesehen weggelassen" in E.verdikt_knoten("", _anzahl(1, 1), 2, False, 1)[1]
    art, text = E.verdikt_knoten("", _anzahl(1, nach=23), 24, False, 0)
    assert art == "info" and "Ohne Schalter" in text and "23 nach einem Schnitt" in text
    assert "kein Zug weggelassen" in E.verdikt_knoten("", _anzahl(1, nach=23), 24, False, 2)[1]


def test_verdikt_abtausch_faelle():
    assert "keinen Schlagzug" in E.verdikt_abtausch([], True, False)[1]
    art, text = E.verdikt_abtausch([0, -180], True, False)
    assert art == "success" and "1 von 2 Schlagzügen verliert" in text
    assert "2 von 3 Schlagzügen verlieren" in E.verdikt_abtausch([0, -1, -2], True, False)[1]
    assert "Schalter „Abtauschwert“ ist aus" in E.verdikt_abtausch([-180], False, False)[1]
    assert "Im Schach" in E.verdikt_abtausch([-180], True, True)[1]
    assert "nichts wegzulassen" in E.verdikt_abtausch([0], True, False)[1]


def _kosten_zeile():
    def v(name, knoten, gleich):
        return {"name": name, "knoten": knoten, "gleich": gleich}
    return {"tiefe": 5, "stellungen": 12, "varianten": [v("ohne Beschneiden", 1000, 12), v("alle drei Regeln", 500, 9),
                                                        v("Abtauschwert", 400, 11), v("späte stille Züge auslassen", 700, 8)]}


def test_kosten_verdikt():
    art, text = E.verdikt_kosten([_kosten_zeile()], 5)
    assert art == "info" and "2,00-mal weniger Knoten" in text and "in 9 Stellungen" in text and "2,50-mal" in text and "in 4 Stellungen" in text


def test_regel_zusammen_zaehlt_gleich_schlechter_und_besser():
    ohne = {"name": "ohne Beschneiden", "tiefe": 5, "knoten": [10, 10, 10], "zug": ["a", "b", "c"], "diff": [0, 0, 0]}
    drei = {"name": "alle drei Regeln", "tiefe": 5, "knoten": [5, 5, 5], "zug": ["a", "x", "y"], "diff": [0, 60, -55]}
    z = E.regel_zusammen([ohne, drei])
    assert (z[1]["gleich"], z[1]["schlechter"], z[1]["besser"], z[1]["knoten"], z[1]["stellungen"]) == (1, 1, 1, 15, 3)
    art, text = E.verdikt_regeln(z)
    assert art == "info" and "in 1 Stellungen denselben Zug" in text and "kommt in 1 Stellungen vor" in text


def test_anteil_komma_bauern():
    assert E.anteil(7, 1000) == "0,7 %" and E.anteil(0, 0) == "–"
    assert E.komma(2.235, 1) == "2,2"
    assert E.bauern(0) == "0,0" and E.bauern(-180) == "-1,8" and E.bauern(50) == "+0,5"


def test_bilanz_zaehlt_partien():
    b = E.bilanz(["22", "11", "00", "21"])
    assert (b["partien"], b["siege"], b["remis"], b["niederlagen"]) == (8, 3, 3, 2)
    assert b["von"] < b["elo"] < b["bis"]
    assert E.bilanz(["20", "02", "11"])["elo"] == pytest.approx(0)


def test_verdikt_partien_und_fussnote():
    gut = {"elo": 50.0, "von": 20.0, "bis": 80.0}
    unklar = {"elo": 5.0, "von": -20.0, "bis": 30.0}
    schlecht = {"elo": -40.0, "von": -70.0, "bis": -10.0}
    assert E.verdikt_partien([])[0] == "info"
    art, text = E.verdikt_partien([("Beschneiden", gut)])
    assert art == "success" and "besser mit: Beschneiden" in text
    art, text = E.verdikt_partien([("Beschneiden", gut), ("Abtauschwert", unklar)])
    assert art == "info" and "offen (Bereich enthält null): Abtauschwert" in text
    art, text = E.verdikt_partien([("Beschneiden", gut), ("späte Züge", schlecht)])
    assert art == "warning" and "**schwächer** mit: späte Züge" in text
    assert E.belegt({"von": -30.0, "bis": -5.0}) == "schlechter"
    knoten = [{"tiefe": 5, "stellungen": 12, "ohne": 100, "mit": 123, "gleich": 11}]
    assert "kein nachweisbarer Nutzen" in E.fussnote_schach(unklar, knoten) and "23 % mehr Knoten" in E.fussnote_schach(unklar, knoten)
    assert "nachweisbarer Vorsprung" in E.fussnote_schach(gut, knoten)
