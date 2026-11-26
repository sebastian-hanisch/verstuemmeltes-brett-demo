"""Presets: vollständig, gültige Werte, das erste Preset ist die Standardeinstellung; Permalink-Werte werden begrenzt."""

import vsb_constants as C
import vsb_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[key]
            assert P.parse_value(spec, value) == value, (name, key, value)


def test_default_preset_equals_the_default_settings():
    first = C.PRESETS[next(iter(C.PRESETS))]
    assert all(first[key] == spec.default for key, spec in P.SETTING_SPECS.items())


def test_presets_unterscheiden_sich():
    values = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(values)) == len(values)


def test_permalink_werte_werden_umgewandelt_und_begrenzt():
    spec = P.SETTING_SPECS["e4_k"]
    assert P.parse_value(spec, "99") == C.E4_K_MAX and P.parse_value(spec, "-3") == C.E4_K_MIN
    assert P.parse_value(spec, "abc") is None
    assert P.parse_value(P.SETTING_SPECS["e1_n"], "6") == 6 and P.parse_value(P.SETTING_SPECS["e1_n"], "7") is None
    assert P.parse_value(P.SETTING_SPECS["e3_show"], "False") is False
    assert P.parse_value(P.SETTING_SPECS["e3_show"], "vielleicht") is None
    assert P.parse_value(P.SETTING_SPECS["e3"], "z84") == "z84" and P.parse_value(P.SETTING_SPECS["e3"], "z99") is None


def test_schritt_regler_reicht_bis_zur_tiefsten_teilpflasterung(tables):
    depths = [tables["suche"][str(n)]["depth"] for n in C.E1_SIZES]
    depths += [row["depth"] for rows in tables["nummern"].values() for row in rows]
    assert max(depths) + 1 == C.E1_STEP_MAX
