"""Anbindung an den Rechenkern, die festen Stellungen und die Tabellen der App."""

import pytest

import bsn_algorithm as A
import bsn_constants as C
import bsn_evaluation as E


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_ist_spielbar_und_die_varianten_sind_erlaubt(stellung):
    assert A.stand(stellung)["ende"] is None
    for modus in (A.einstellung(), A.einstellung(True, True, True, True)):
        zuege = ()
        for zug in A.suche(C.STELLUNGEN[stellung][1], modus, 3)["variante"]:
            assert zug in A.stand(stellung, zuege)["legal"]
            zuege += (zug,)


def test_einstellungswoerter():
    assert A.einstellung() == C.BASIS
    assert A.einstellung(rfp=True, see=True) == C.BASIS + ",rfp,see"
    assert A.einstellung(True, True, True, True) == C.BASIS + ",rfp,fut,lmp,see"


def test_schranke_und_bewertung():
    fen = C.STELLUNGEN["mittelspiel"][1]
    assert A.schranke(10, 0.5) == 60 and A.schranke(10, -3.0) == -290
    prot = A.knoten_protokoll(fen, A.einstellung(True, True, True), 2, 0.5)
    assert prot["alpha"] == prot["bewertung"] + 50


def test_zugzeilen_nummern_und_zaehlung():
    fen = C.STELLUNGEN["mittelspiel"][1]
    reihen = A.zugzeilen(A.knoten_protokoll(fen, A.einstellung(True, True, True), 2, 0.5))
    assert [z["nr"] for z in reihen] == list(range(1, len(reihen) + 1))
    anzahl = A.zaehle(reihen)
    assert sum(anzahl.values()) == len(reihen)
    assert all((z["wert"] is None) == (z["status"] != "gerechnet") for z in reihen)


def test_schlagzuege_und_abtauschtabelle():
    fen = C.STELLUNGEN["tausch"][1]
    assert sorted(A.schlagzuege(fen)) == ["c3d5", "d1d5"]
    assert {t["zug"]: t["wert"] for t in A.abtausch_tabelle(fen)} == {"c3d5": 0, "d1d5": -180}
    assert A.schlagzuege(C.START) == []
    assert A.schlagzuege("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2") == ["e5d6"]      # en passant
    assert A.in_ruhesuche_weg(-1, False) and not A.in_ruhesuche_weg(-1, True) and not A.in_ruhesuche_weg(0, False)


def test_schranke_text():
    assert E.schranke_text(10, 50, 51) == "≤ +0,1"
    assert E.schranke_text(80, 50, 51) == "≥ +0,8"
    assert E.schranke_text(29997, 50, 51) == "Matt in 2"
