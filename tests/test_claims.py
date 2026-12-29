"""Jede Zahl aus README, App-Texten und Preset-Hilfen wird hier geprüft.

Schnelle Teile werden neu gerechnet (Knoten bis Tiefe 7, Schachverlängerung, ein Teil der 200 Stellungen, der Abtauschvergleich, ein Teil der
Partien); die teuren Reihen stehen als Dateien in messung/ und werden gegen die README gehalten."""

from pathlib import Path

import pytest
import schachkern

import bsn_algorithm as A
import bsn_constants as C
import bsn_evaluation as E
from schach_wert import zahl
from tools import abtausch_voll as V
from tools import messen

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APPTEXT = (ROOT / "app.py").read_text(encoding="utf-8")
KURZ = {v: k for k, v in (("ohne", "ohne Beschneiden"), ("weit", "weit genug über der Schranke"), ("nicht", "Zug bringt nicht genug"),
                          ("spaet", "späte stille Züge auslassen"), ("drei", "alle drei Regeln"), ("tausch", "Abtauschwert"),
                          ("alles", "alle drei und Abtauschwert"))}


def _variante(zeile, kurz):
    return next(v for v in zeile["varianten"] if KURZ[v["name"]] == kurz)


# ---------- Knoten bis zu fester Tiefe ----------


@pytest.fixture(scope="module")
def kosten():
    return E.lade("kosten.json")


def test_kosten_werden_neu_gerechnet(kosten):
    assert [z["tiefe"] for z in kosten] == list(C.KOSTEN_TIEFEN)
    assert messen.kosten() == kosten


def test_kosten_stehen_in_der_readme(kosten):
    for z in kosten:
        zeile = f"| {z['tiefe']} | " + " | ".join(zahl(_variante(z, k)["knoten"]) for k in ("ohne", "weit", "nicht", "spaet", "drei", "tausch", "alles")) + " |"
        assert zeile in README, zeile
    fuenf = next(z for z in kosten if z["tiefe"] == 5)
    ohne = _variante(fuenf, "ohne")["knoten"]
    for k in ("weit", "nicht", "spaet", "drei", "tausch", "alles"):
        v = _variante(fuenf, k)
        zeile = f"| {v['name']} | {E.komma(ohne / v['knoten'], 2)} | {E.komma(v['faktor_median'], 2)} | {v['gleich']} von 12 |"
        assert zeile in README, zeile
    assert [_variante(fuenf, k)["gleich"] for k in ("weit", "nicht", "spaet", "drei", "tausch", "alles")] == [12, 12, 8, 9, 12, 8]


def test_die_app_saetze_zu_den_kosten(kosten):
    art, text = E.verdikt_kosten(kosten, C.REGEL_TIEFE)
    assert "2,24-mal" in text and "in 9 Stellungen" in text and "2,49-mal" in text and "in 12 denselben" in text and "in 4 Stellungen" in text


# ---------- 200 Stellungen ----------


def test_regeln_stehen_in_der_readme():
    gespeichert = E.lade("regeln.json")
    assert [z["name"] for z in gespeichert] == [n for n, _ in C.VARIANTEN]
    zeilen = E.regel_zusammen(gespeichert, C.SCHWELLE)
    ohne = zeilen[0]["knoten"]
    for z in zeilen:
        assert z["stellungen"] == 200 and z["tiefe"] == 5
        zeile = f"| {z['name']} | {E.anteil(z['knoten'], ohne)} | {z['gleich']} | {z['schlechter']} | {z['besser']} |"
        assert zeile in README, zeile
    je = {z["name"]: z for z in zeilen}
    assert (je["alle drei Regeln"]["gleich"], je["späte stille Züge auslassen"]["gleich"], je["Zug bringt nicht genug"]["gleich"],
            je["Abtauschwert"]["gleich"]) == (101, 102, 200, 188)


def test_ein_teil_der_regeln_wird_neu_gerechnet():
    gespeichert = E.lade("regeln.json")
    neu = messen.regel_daten(messen.stellungen()[:30])
    for i, zeile in enumerate(neu):
        for feld in ("knoten", "zug", "diff"):
            assert zeile[feld] == gespeichert[i][feld][:30], (zeile["name"], feld)


def test_vergleich_mit_anderen_techniken():
    gespeichert = E.lade("andere.json")
    assert messen.andere_daten(messen.stellungen()) == gespeichert
    je = {z["ohne"]: z["gleich"] for z in gespeichert}
    assert [je[n] for n, _ in messen.ANDERE] == [163, 144, 198, 135]
    for name, n in je.items():
        assert f"| ohne {name} | {n} |" in README
    drei = next(z for z in E.regel_zusammen(E.lade("regeln.json")) if z["name"] == "alle drei Regeln")
    assert drei["gleich"] < min(je.values())                       # „öfter den Zug als jede dieser Techniken“


# ---------- Fußnote Schachverlängerung ----------


def test_schachverlaengerung():
    gespeichert = E.lade("schach.json")
    assert messen.schachverlaengerung() == gespeichert
    for z in gespeichert:
        assert z["mit"] > z["ohne"]
        zeile = f"| {z['tiefe']} | {zahl(z['ohne'])} | {zahl(z['mit'])} | {z['gleich']} von 12 |"
        assert zeile in README, zeile


# ---------- Partien ----------


def _partien():
    return E.lade("partien.json")


def test_partien_passen_zu_den_einstellungen_und_zur_readme():
    duelle = _partien()
    assert [{k: d[k] for k in ("name", "a", "b", "knoten")} for d in duelle] == list(C.DUELLE)
    for d in duelle:
        assert len(d["paare"]) == 200
        b = E.bilanz(d["paare"])
        engine, technik = d["name"].split(": ")
        zeile = (f"| {'volle' if engine == 'Volle Engine' else 'kleine'} | {technik} | {b['siege']} / {b['remis']} / {b['niederlagen']} | "
                 f"{b['elo']:+.0f} ({b['von']:+.0f} bis {b['bis']:+.0f}) |")
        assert zeile in README, zeile


def test_urteile_der_partien_wie_im_text():
    urteil = {d["name"]: E.belegt(E.bilanz(d["paare"])) for d in _partien()}
    assert urteil["Volle Engine: Beschneiden"] == "besser"
    assert urteil["Volle Engine: weit genug über der Schranke"] == "besser"
    assert urteil["Volle Engine: Zug bringt nicht genug"] == "besser"
    assert urteil["Volle Engine: späte stille Züge"] == "schlechter"
    assert urteil["Volle Engine: Abtauschwert"] == "besser"
    assert urteil["Volle Engine: Schachverlängerung"] == "offen"


@pytest.mark.parametrize("nummer", range(len(C.DUELLE)))
def test_ein_teil_der_partien_liefert_beim_neuen_spielen_dasselbe(nummer):
    d = _partien()[nummer]
    assert messen.partien(d, messen.zugfolgen()[:2], 4) == d["paare"][:2]


# ---------- Abtauschwert ----------


@pytest.fixture(scope="module")
def tausch():
    return E.lade("abtausch.json")


@pytest.mark.parametrize("teil, stellungen", [("eroeffnung", 212), ("zufall", 1000)])
def test_abtausch_gegen_aufzaehlen_wird_neu_gerechnet(tausch, teil, stellungen):
    fens = messen.stellungen() + list(C.ZWOELF) if teil == "eroeffnung" else messen.zufallsstellungen(messen.ZUFALL_ANZAHL)
    assert len(fens) == stellungen == tausch[teil]["stellungen"]
    zahl_, weg, abweichungen = 0, 0, []
    for fen in fens:
        for zug in A.schlagzuege(fen):
            kern, voll = schachkern.abtausch(fen, zug)[0], V.abtausch(fen, zug)
            zahl_ += 1
            weg += kern < 0
            if kern != voll:
                abweichungen.append([fen, zug, kern, voll])
    assert (zahl_, weg, abweichungen) == (tausch[teil]["schlagzuege"], tausch[teil]["weg_kern"], tausch[teil]["abweichungen"])


def test_abweichungen_mit_fesselungen(tausch):
    z = tausch["zufall"]
    assert z["erlaubt_anders"] == len(z["erlaubt_abweichungen"])
    weg_obwohl_gut = 0
    for fen, zug, kern, erlaubt in z["erlaubt_abweichungen"]:
        assert schachkern.abtausch(fen, zug)[0] == kern and V.abtausch_erlaubt(fen, zug) == erlaubt != kern
        weg_obwohl_gut += kern < 0 <= erlaubt
    assert weg_obwohl_gut == z["weg_obwohl_gut"] and z["da_obwohl_schlecht"] == 0
    fen_ohne_unterschied = [(f, zug) for f in messen.stellungen()[:40] for zug in A.schlagzuege(f)]
    assert all(V.abtausch_erlaubt(f, zug) == schachkern.abtausch(f, zug)[0] for f, zug in fen_ohne_unterschied)


def test_abtauschzahlen_in_readme(tausch):
    z = tausch["zufall"]
    assert (z["schlagzuege"], z["erlaubt_anders"], z["weg_obwohl_gut"], len(z["abweichungen"])) == (4113, 14, 1, 1)
    e = tausch["eroeffnung"]
    assert (e["schlagzuege"], e["weg_kern"], e["abweichungen"], e["erlaubt_anders"]) == (140, 92, [], 0)
    for text in ("4.113 Schlagzügen", "in 4.112 Fällen", "14 Fällen", "140 Schlagzüge", "92 davon"):
        assert text in README, text


def test_die_tabelle_von_hand_in_der_readme():
    fen = C.STELLUNGEN["tausch"][1]
    for zug, name, wert in (("c3d5", "Sc3×d5", 0), ("d1d5", "Td1×d5", -180)):
        t = A.abtausch(fen, zug)
        assert t["wert"] == wert
        zeile = f"| {name} | " + " | ".join(E.bauern(b) for _, _, b in t["folge"]) + f" | {E.bauern(wert)} |"
        assert zeile in README, zeile


# ---------- Presets und App-Texte ----------


def _ergebnisse(preset):
    p = C.PRESETS[preset]
    fen = C.STELLUNGEN[p["stellung"]][1]
    return (A.suche(fen, A.einstellung(), p["tiefe"]), A.suche(fen, A.einstellung(p["rfp"], p["fut"], p["lmp"], p["see"]), p["tiefe"]))


def _knoten(preset):
    p = C.PRESETS[preset]
    fen = C.STELLUNGEN[p["stellung"]][1]
    prot = A.knoten_protokoll(fen, A.einstellung(p["rfp"], p["fut"], p["lmp"], p["see"]), p["knoten_tiefe"], p["schranke"])
    return prot, A.zaehle(A.zugzeilen(prot))


def test_die_preset_hilfen_stimmen():
    prot, anzahl = _knoten("Späte stille Züge (Voreinstellung)")
    assert len(prot["zeilen"]) == 46 and anzahl["spaeter_zug"] == 31
    assert "31 der 46" in C.PRESET_HELP["Späte stille Züge (Voreinstellung)"]
    prot, anzahl = _knoten("Zug bringt nicht genug")
    assert anzahl["bringt_nicht_genug"] == 41 and "41" in C.PRESET_HELP["Zug bringt nicht genug"]
    prot, anzahl = _knoten("Weit über der Schranke")
    assert prot["abbruch"] == "weit_ueber_schranke" and prot["bewertung"] - prot["alpha"] == 300
    abtausch = {t["zug"]: t["wert"] for t in A.abtausch_tabelle(C.STELLUNGEN["tausch"][1])}
    assert abtausch == {"c3d5": 0, "d1d5": -180}


def test_das_preset_verfehlt():
    ohne, mit = _ergebnisse("Beschneiden verfehlt den Zug")
    assert (ohne["zug"], ohne["wert"], mit["zug"], mit["wert"]) == ("f3e4", -19, "f3f4", -101)
    fen = C.STELLUNGEN["verfehlt"][1]
    werte = {z: w for z, w, _, _ in schachkern.wurzelzuege(fen, A.einstellung(), 6)}
    assert max(werte, key=werte.get) == "f3e4" and werte["f3e4"] - werte["f3f4"] >= 50
    for tiefe, zug in ((4, "f3h5"), (5, "f3f4"), (6, "f3e4")):
        assert A.suche(fen, A.einstellung(True, True, True, True), tiefe)["zug"] == zug
    assert A.suche(fen, A.einstellung(), 6)["zug"] == "f3e4"


def test_startwerte_in_der_readme():
    ohne, mit = _ergebnisse("Späte stille Züge (Voreinstellung)")
    assert ohne["zug"] == mit["zug"] == "c3d5"
    assert (ohne["knoten"], mit["knoten"]) == (20988, 3953)
    assert "3.953 statt 20.988" in README
    s = mit["statistik"]
    assert (s["rfp"], s["fut"], s["lmp"], s["see_weg"]) == (250, 2942, 1129, 2045)


def test_erklaertext_grenzen_passen_zum_kern():
    """Die Schwellen der Erklärung stehen als Konstanten in bsn_constants; der zweite Rechenweg (Orakel) prüft sie gegen den Kern."""
    assert (C.RFP_TIEFE, C.RFP_MARGE, C.FUT_TIEFE, C.FUT_GRUND, C.FUT_JE, C.LMP_TIEFE) == (3, 120, 2, 100, 150, 3)
    assert [C.lmp_grenze(t) + 1 for t in (1, 2, 3)] == [6, 12, 22]
    for text in ("1,2 Bauern je Halbzug", "ab dem 6., 12. bzw. 22. stillen Zug", "1 Bauern (1 Halbzug) bzw. 2,5 Bauern (2 Halbzüge)"):
        assert text in APPTEXT, text
    assert "1,2 Bauern" in README and "22." in README
