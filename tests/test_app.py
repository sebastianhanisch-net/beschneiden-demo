"""AppTest: Standard, jedes Preset, jede Stellung, jeder Knopf, Schalter, Ziehen, Spielende, Permalink."""

import os

from streamlit.testing.v1 import AppTest

import bsn_constants as C

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**adresse) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in adresse.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _zugtabelle(at):
    return next(d.value for d in at.dataframe if "Ergebnis" in d.value.columns)


def _alle_texte(at, art):
    return [e.value for e in getattr(at, art)]


def test_start_zeigt_die_weggelassenen_zuege():
    at = _app()
    t = _zugtabelle(at)
    assert len(t) == 46 and list(t["Ergebnis"]).count("weg: zu spät") == 31
    assert any("31 der 46 Züge werden ungesehen weggelassen" in s for s in _alle_texte(at, "success"))
    assert any("Gleicher Zug (Sc3–d5)" in s for s in _alle_texte(at, "success"))
    assert len(at.metric) == 8


def test_preset_zug_bringt_nicht_genug_und_weit_ueber_der_schranke():
    at = _app()
    at.sidebar.button(key="preset_Zug bringt nicht genug").click().run()
    assert list(_zugtabelle(at)["Ergebnis"]).count("weg: zu wenig") == 41
    at.sidebar.button(key="preset_Weit über der Schranke").click().run()
    assert any("keinen einzigen Zug" in s for s in _alle_texte(at, "info"))
    assert not any("Ergebnis" in d.value.columns for d in at.dataframe)


def test_preset_abtausch_zeigt_beide_schlagzuege():
    at = _app()
    at.sidebar.button(key="preset_Abtausch auf einem Feld").click().run()
    tabelle = next(d.value for d in at.dataframe if "Schlagzug" in d.value.columns)
    assert dict(zip(tabelle["Schlagzug"], tabelle["Abtauschwert"])) == {"Sc3×d5": "0,0", "Td1×d5": "-1,8"}
    assert dict(zip(tabelle["Schlagzug"], tabelle["Ruhesuche"])) == {"Sc3×d5": "rechnet", "Td1×d5": "weg"}
    at.selectbox(key="bsn_tauschwahl_tausch_0").set_value("d1d5").run()
    folge = next(d.value for d in at.dataframe if "Bilanz" in d.value.columns)
    assert list(folge["Bilanz"]) == ["+3,2", "+1,8", "-0,8", "+4,0"]


def test_preset_verfehlt_warnt_und_eine_tiefe_weiter_nicht():
    at = _app()
    at.sidebar.button(key="preset_Beschneiden verfehlt den Zug").click().run()
    assert any("Df3×e4" in w and "Df3–f4" in w for w in _alle_texte(at, "warning"))
    at.sidebar.slider(key="tiefe_slider").set_value(6).run()
    assert not any("Df3" in w for w in _alle_texte(at, "warning"))
    assert any("Gleicher Zug (Df3×e4)" in s for s in _alle_texte(at, "success"))


def test_partien_verdikt_warnt_vor_den_spaeten_zuegen():
    at = _app()
    assert any("schwächer** mit: späte stille Züge (volle Engine)" in w for w in _alle_texte(at, "warning"))


def test_jede_stellung_laeuft():
    at = _app()
    for stellung in C.STELLUNGEN:                                  # die Presets drückt test_layout.py alle einmal
        at.sidebar.selectbox(key="stellung_select").set_value(stellung).run()
        assert not at.exception, stellung


def test_alle_schalter_aus():
    at = _app()
    for key in ("rfp_toggle", "fut_toggle", "lmp_toggle", "see_toggle"):
        at.sidebar.toggle(key=key).set_value(False)
    at.run()
    assert not at.exception
    assert any("Kein Schalter ist an" in s for s in _alle_texte(at, "info"))
    assert any("0 Stellungen ohne Zug, 0 Züge" in m.value for m in at.markdown)
    assert not any(e in ("weg: zu wenig", "weg: zu spät") for e in _zugtabelle(at)["Ergebnis"])
    tausch = next(d.value for d in at.dataframe if "Schlagzug" in d.value.columns)
    assert set(tausch["Ruhesuche"]) == {"rechnet"}


def test_regler_an_den_grenzen():
    at = _app(tiefe=str(C.TIEFE_MIN), rest="1", schranke="-6.0", pos="start")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MIN
    assert _app(tiefe=str(C.TIEFE_MAX), rest="3", schranke="6.0", pos="kiwipete").metric
    assert _app(pos="endspiel", rest="3", schranke="0.0").metric


def test_jeder_knopf_im_hauptbereich_laeuft():
    anzahl = len(_app().main.button)
    for i in range(anzahl):
        at = _app()
        if at.main.button[i].disabled:
            continue
        at.main.button[i].click().run()
        assert not at.exception


def test_engine_zieht_und_zurueck():
    at = _app()
    at.button(key="bsn_engine").click().run()
    assert any("Gespielt:" in c.value for c in at.caption)
    at.button(key="bsn_zurueck").click().run()
    assert not any("Gespielt:" in c.value for c in at.caption)


def test_am_ende_einer_partie_ohne_suche():
    """Narrenmatt (f3, e5, g4, Dh4): Die Seite am Zug ist matt, die App rechnet nichts mehr; „Von vorn“ setzt fort."""
    at = _app(pos="start")
    at.session_state["bsn_zuege"] = ["f2f3", "e7e5", "g2g4", "d8h4"]
    at.run()
    assert not at.exception and any("Schachmatt" in s for s in _alle_texte(at, "info")) and not at.metric
    at.button(key="bsn_vorn").click().run()
    assert at.metric


def test_permalink_begrenzt_und_uebergeht_unsinn():
    at = _app(tiefe="99", pos="gibtsnicht", rfp="vielleicht", fut="0", rest="9", schranke="nan")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MAX
    assert at.sidebar.selectbox(key="stellung_select").value == "mittelspiel"
    assert at.sidebar.toggle(key="rfp_toggle").value is True
    assert at.sidebar.toggle(key="fut_toggle").value is False
    assert at.sidebar.slider(key="knoten_tiefe_slider").value == C.KNOTEN_TIEFE_MAX
    assert at.sidebar.slider(key="schranke_slider").value == C.SCHRANKE_STANDARD


def test_adresszeile_spiegelt_die_regler():
    at = _app()
    at.sidebar.button(key="preset_Zug bringt nicht genug").click().run()
    assert at.query_params["schranke"] == "3.0" and at.query_params["rfp"] == "1"
    at.sidebar.toggle(key="rfp_toggle").set_value(False).run()
    assert at.query_params["rfp"] == "0"
