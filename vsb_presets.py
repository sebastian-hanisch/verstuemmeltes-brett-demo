"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button. Die Regler stehen bei den
Experimenten; die Presets setzen sie alle."""

import random
from dataclasses import dataclass

import streamlit as st

import vsb_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _parse_bool(raw) -> bool:
    if isinstance(raw, bool):
        return raw
    if str(raw) in ("True", "1", "ja"):
        return True
    if str(raw) in ("False", "0", "nein"):
        return False
    raise ValueError(raw)


_DEFAULT = C.PRESETS[next(iter(C.PRESETS))]


def _choice(url_param, key, choices, caster=str):
    return SettingSpec(url_param, caster, _DEFAULT[key], choices=tuple(choices))


def _number(url_param, key, lo, hi):
    return SettingSpec(url_param, int, _DEFAULT[key], lo, hi)


SETTING_SPECS = {
    "e1_n": _choice("n1", "e1_n", C.E1_SIZES, int),
    "e1_num": _choice("num", "e1_num", C.E1_NUMBERINGS),
    "e1_seed": _number("nseed", "e1_seed", C.NUMBERING_SEEDS[0], C.NUMBERING_SEEDS[-1]),
    "e1_step": _number("schritt", "e1_step", 1, C.E1_STEP_MAX),
    "e2_n": _choice("n2", "e2_n", C.E2_SIZES, int),
    "e3": _choice("brett", "e3", C.E3_BOARDS),
    "e3_show": SettingSpec("menge", _parse_bool, _DEFAULT["e3_show"]),
    "e4_n": _choice("n4", "e4_n", C.E4_SIZES, int),
    "e4_k": _number("k", "e4_k", C.E4_K_MIN, C.E4_K_MAX),
    "e4_seed": _number("seed", "e4_seed", 0, C.SEED_MAX),
    "e4_count": _choice("bretter", "e4_count", C.E4_COUNTS, int),
    "e5": _choice("gebiet", "e5", C.E5_BOARDS),
    "e5_mode": _choice("pruefung", "e5_mode", C.E5_MODES),
    "e6": _choice("graph", "e6", C.GRAPHS),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig -> None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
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
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Experimente laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_numbering_seed():
    st.session_state["e1_seed"] = random.randint(C.NUMBERING_SEEDS[0], C.NUMBERING_SEEDS[-1])


def randomize_hole_seed():
    st.session_state["e4_seed"] = random.randint(0, C.SEED_MAX)


def reset_step():
    """Beim Wechsel von Brettgröße oder Nummerierung steht der Schritt-Regler wieder am Anfang."""
    st.session_state["e1_step"] = 1
