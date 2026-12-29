"""Presets: vollständig, Werte gültig, Voreinstellung = Standardwerte; die Adresszeile wird geprüft."""

import pytest

import bsn_constants as C
import bsn_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert preset["stellung"] in C.STELLUNGEN
        assert C.TIEFE_MIN <= preset["tiefe"] <= C.TIEFE_MAX
        assert C.KNOTEN_TIEFE_MIN <= preset["knoten_tiefe"] <= C.KNOTEN_TIEFE_MAX
        assert C.SCHRANKE_MIN <= preset["schranke"] <= C.SCHRANKE_MAX
        assert preset["schranke"] % C.SCHRANKE_SCHRITT == 0
        assert all(isinstance(preset[k], bool) for k in C.SCHALTER)


def test_voreinstellung_gleich_standardwerte():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())


def test_setting_specs_decken_alle_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("text, wert", [("1", True), ("true", True), ("False", False), ("0", False)])
def test_wahrheitswerte_aus_der_adresszeile(text, wert):
    assert P.wahrheitswert(text) is wert


@pytest.mark.parametrize("text", ["ja", "2", ""])
def test_unsinn_als_wahrheitswert(text):
    with pytest.raises(ValueError):
        P.wahrheitswert(text)


def test_schranke_wird_auf_halbe_bauern_gerundet():
    assert P.halbe_bauern("0.7") == 0.5 and P.halbe_bauern("-2.9") == -3.0
    for text in ("nan", "inf", "abc"):
        with pytest.raises(ValueError):
            P.halbe_bauern(text)


def test_regler_grenzen_und_adresswert():
    assert P.bounds("tiefe_slider") == (C.TIEFE_MIN, C.TIEFE_MAX)
    assert P.bounds("schranke_slider") == (C.SCHRANKE_MIN, C.SCHRANKE_MAX)
    assert (P.adress_wert(True), P.adress_wert(False), P.adress_wert(0.5)) == ("1", "0", "0.5")
