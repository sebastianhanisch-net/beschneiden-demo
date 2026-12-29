"""Der PDF-Bericht entsteht mit der Zugtabelle eines echten Protokolls, und jeder Eintrag passt in seine Zelle."""

from fpdf import FPDF

import bsn_algorithm as A
import bsn_constants as C
import bsn_evaluation as E
from schach_brett import notation
from schach_pdf import bericht, klartext


def test_bericht_mit_zugtabelle():
    fen = C.STELLUNGEN["mittelspiel"][1]
    prot = A.knoten_protokoll(fen, A.einstellung(True, True, True, True), 2, 0.5)
    reihen = A.zugzeilen(prot)
    tabelle = [[str(z["nr"]), notation(fen, z["zug"]), "still, Schach" if z["still"] else "Schlag/Umw.", A.STATUS_TEXT[z["status"]],
                "–" if z["wert"] is None else E.schranke_text(z["wert"], prot["alpha"], prot["alpha"] + 1), str(z["knoten"])] for z in reihen]
    daten = bericht("Beschneiden", fen, ["Zeile mit Umlaut: Züge – weggelassen"], ["Nr.", "Zug", "Art", "Ergebnis", "Wert", "Knoten"], tabelle)
    assert daten.startswith(b"%PDF") and len(daten) > 2000
    pdf = FPDF()
    pdf.set_font("Helvetica", "", 9)
    breite = 186 / 6
    for reihe in tabelle:
        for eintrag in reihe:
            assert pdf.get_string_width(klartext(eintrag)) < breite, eintrag          # passt in die Zelle
    for eintrag in (*A.STATUS_TEXT.values(), "still, Schach", "wird in 12 matt", "≥ Matt in 12"):
        assert pdf.get_string_width(klartext(eintrag)) < breite, eintrag
