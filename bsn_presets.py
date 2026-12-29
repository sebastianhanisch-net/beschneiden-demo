"""Permalink (mit Prüfung der Werte) und Presets (Standardmuster aus dem Demo-Portfolio)."""

from dataclasses import dataclass

import streamlit as st

import bsn_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: object
    default: object
    lo: float | None = None
    hi: float | None = None
    optionen: tuple | None = None


def wahrheitswert(text: str) -> bool:
    """"1"/"0" (auch "true"/"false") aus der Adresszeile; alles andere ist ein Fehler."""
    werte = {"1": True, "true": True, "0": False, "false": False}
    if str(text).lower() not in werte:
        raise ValueError(text)
    return werte[str(text).lower()]


def halbe_bauern(text) -> float:
    """Schranke in Schritten von halben Bauern; "nan" und "inf" sind ein Fehler."""
    wert = float(text)
    if wert != wert or wert in (float("inf"), float("-inf")):
        raise ValueError(text)
    return round(wert / C.SCHRANKE_SCHRITT) * C.SCHRANKE_SCHRITT


SETTING_SPECS = {
    "stellung_select": SettingSpec("pos", str, "mittelspiel", optionen=tuple(C.STELLUNGEN)),
    "tiefe_slider": SettingSpec("tiefe", int, C.TIEFE_STANDARD, C.TIEFE_MIN, C.TIEFE_MAX),
    "rfp_toggle": SettingSpec("rfp", wahrheitswert, True),
    "fut_toggle": SettingSpec("fut", wahrheitswert, True),
    "lmp_toggle": SettingSpec("lmp", wahrheitswert, True),
    "see_toggle": SettingSpec("see", wahrheitswert, True),
    "knoten_tiefe_slider": SettingSpec("rest", int, C.KNOTEN_TIEFE_STANDARD, C.KNOTEN_TIEFE_MIN, C.KNOTEN_TIEFE_MAX),
    "schranke_slider": SettingSpec("schranke", halbe_bauern, C.SCHRANKE_STANDARD, C.SCHRANKE_MIN, C.SCHRANKE_MAX),
}
PRESET_KEYS = {
    "stellung": "stellung_select", "tiefe": "tiefe_slider", "rfp": "rfp_toggle", "fut": "fut_toggle", "lmp": "lmp_toggle", "see": "see_toggle",
    "knoten_tiefe": "knoten_tiefe_slider", "schranke": "schranke_slider",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Grenzen begrenzt, Unbekanntes wird übergangen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.optionen is not None and value not in spec.optionen:
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def adress_wert(wert) -> str:
    return str(int(wert)) if isinstance(wert, bool) else str(wert)


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = adress_wert(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler; ein Preset ohne Eintrag meint den Standardwert. Gespielte Züge beginnen neu."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)
    st.session_state.pop("bsn_zuege", None)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
