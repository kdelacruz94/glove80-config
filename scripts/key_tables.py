"""Check the key tables in the docs against the keymap.

A table preceded by `<!-- key-table: LAYER [complete] [labels] -->` lists keys of one
layer in columns `Position | Key | Sends | ...`. Position, key name and chord must match
the keymap. `complete` also requires a row for every working key on that layer, and
`labels` requires the visualizer description in the export to be `Action (Sends)`.

The table after `<!-- combo-table -->` lists every combo as `Positions | Keys | Sends | ...`.
"""
import re

TABLE = r"\n\|.*\|\n\|[-| ]+\|\n((?:\|.*\|\n)+)"
MARKER = re.compile(r"<!-- key-table: (\w+)((?: \w+)*) -->" + TABLE)
COMBO_MARKER = re.compile(r"<!-- combo-table -->" + TABLE)
REQUIRED = {"QWERTY", "Terminal", "Magic", "Bitwig", "Bitwig_Keys"}
MODIFIERS = {"LG": "Win", "LC": "Ctrl", "LA": "Alt", "LS": "Shift"}
KEYS = {
    "RET": "Enter", "DEL": "Delete", "PG_UP": "PageUp", "PG_DN": "PageDown", "SPACE": "Space",
    "MINUS": "-", "EQUAL": "=", "COMMA": ",", "DOT": ".", "FSLH": "/", "LBKT": "[", "RBKT": "]",
    "LCTRL": "Ctrl", "LSHFT": "Shift", "RSHFT": "Right Shift", "LALT": "Alt",
    "CAPS": "Caps Lock", "CAPSLOCK": "Caps Lock",
    **{name.upper(): name for name in ("Left", "Right", "Up", "Down", "Home", "End", "Esc", "Tab")},
    **{f"N{digit}": str(digit) for digit in range(10)},
}


def chord(code):
    """`LC(LS(M))` -> `Ctrl+Shift+M`, with modifiers in one fixed order."""
    held = []
    while found := re.fullmatch(r"(L[GCAS])\((.*)\)", code):
        held.append(found[1])
        code = found[2]
    return "+".join([MODIFIERS[m] for m in MODIFIERS if m in held] + [KEYS.get(code, code)])


def sends(km, binding):
    name, _, rest = binding.partition(" ")
    if name == "&kp":
        return chord(rest)
    if name in ("&to", "&tog"):
        return f"to {km.names[km.layer(rest)]}"
    if name == "&mo":
        return f"hold {km.names[km.layer(rest)]}"
    if name[1:] in km.macros:
        steps = km.macros[name[1:]]
        if "&macro_pause_for_release" in steps:  # the rest runs when the key is let go
            steps = steps[:steps.index("&macro_pause_for_release")]
        return ", then ".join(sends(km, step) for step in steps if not step.startswith("&macro"))
    return binding


def key_name(km, position):
    for name, value in km.defines.items():
        found = re.fullmatch(r"POS_([LR])H_(\w+)", name)
        if found and value == str(position):
            return f"{'Left' if found[1] == 'L' else 'Right'} {found[2]}"
    return None


def cells(row):
    return [cell.strip().replace("`", "") for cell in row.strip("|").split(" | ")]


def check_combos(km, path, rows):
    listed = {}
    for row in rows.splitlines():
        positions, keys, sent = cells(row)[:3]
        listed[frozenset(map(int, positions.split("+")))] = (keys, sent)
    actual = {}
    for combo in km.combos:
        actual.setdefault(frozenset(combo.positions), []).append(combo)
    if listed.keys() != actual.keys():
        differ = sorted("+".join(map(str, sorted(keys))) for keys in listed.keys() ^ actual.keys())
        yield "combo-table", f"{path} and the keymap disagree about combos on {differ}"
    for keys, combos in actual.items():
        if keys not in listed:
            continue
        names, sent = listed[keys]
        if set(names.split(" + ")) != {key_name(km, p) for p in keys}:
            yield f"combo-table:{combos[0].name}", f"{path} names the wrong keys: {names}"
        if combos[0].binding.startswith("&kp ") and sent != sends(km, combos[0].binding):
            yield f"combo-table:{combos[0].name}", f"{path} says {sent}, the keymap sends {combos[0].binding}"


def check(km, export, docs):
    documented = set()
    combo_tables = [(path, rows) for path, text in docs.items() for rows in COMBO_MARKER.findall(text)]
    if len(combo_tables) != 1:
        yield "combo-table", f"expected one marked combo table, found {len(combo_tables)}"
    for path, rows in combo_tables:
        yield from check_combos(km, path, rows)
    for path, text in docs.items():
        if text.count("<!-- key-table") != len(MARKER.findall(text)):
            yield f"key-table:{path}", "a marker is not directly followed by a table, so it is not being checked"
        for layer, options, rows in MARKER.findall(text):
            documented.add(layer)
            if layer not in km.layers:
                yield f"key-table:{layer}", f"{path} documents a layer the keymap does not have"
                continue
            listed = set()
            for row in rows.splitlines():
                found = cells(row)
                position = int(found[0])
                listed.add(position)
                binding = km.bindings[layer][position]
                expected = [str(position), key_name(km, position), sends(km, binding)]
                if found[:3] != expected:
                    yield f"key-table:{layer}:{position}", f"{path} says {found[:3]}, the keymap says {expected}"
                elif "labels" in options.split():
                    action = re.sub(r" \\\*$", "", found[3])
                    label = export["layers"][km.layers[layer]][position].get("decoration", {}).get("description")
                    if label != f"{action} ({expected[2]})":
                        yield f"key-label:{layer}:{position}", f"export label {label!r} != {path} {action!r}"
            if "complete" in options.split():
                missing = [p for p, b in enumerate(km.bindings[layer]) if p not in listed
                           and b not in ("&none", "&trans") and not b.startswith("&magic ")]
                if missing:
                    yield f"key-table:{layer}", f"{path} omits positions {missing}"
    for layer in sorted(REQUIRED & km.layers.keys() - documented):
        yield f"key-table:{layer}", "no marked key table documents this layer"
