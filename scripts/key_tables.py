"""Check the key tables in the docs against the keymap.

A table preceded by `<!-- key-table: LAYER [complete] [labels] -->` lists keys of one
layer in columns `Position | Key | Sends | ...`. Position, key name and chord must match
the keymap. `complete` also requires a row for every working key on that layer, and
`labels` requires the visualizer description in the export to be `Action (Sends)`.
"""
import re

MARKER = re.compile(r"<!-- key-table: (\w+)((?: \w+)*) -->\n\|.*\|\n\|[-| ]+\|\n((?:\|.*\|\n)+)")
REQUIRED = {"QWERTY", "Terminal", "Magic", "Bitwig", "Bitwig_Keys"}
MODIFIERS = {"LG": "Win", "LC": "Ctrl", "LA": "Alt", "LS": "Shift"}
KEYS = {
    "RET": "Enter", "DEL": "Delete", "PG_UP": "PageUp", "PG_DN": "PageDown", "SPACE": "Space",
    "MINUS": "-", "EQUAL": "=", "COMMA": ",", "DOT": ".", "FSLH": "/", "LBKT": "[", "RBKT": "]",
    "LCTRL": "Ctrl", "LSHFT": "Shift", "RSHFT": "Right Shift", "LALT": "Alt", "CAPS": "Caps Lock",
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
    if name[1:] in km.macros:
        return ", then ".join(sends(km, step) for step in km.macros[name[1:]] if not step.startswith("&macro"))
    return binding


def key_name(km, position):
    for name, value in km.defines.items():
        found = re.fullmatch(r"POS_([LR])H_(\w+)", name)
        if found and value == str(position):
            return f"{'Left' if found[1] == 'L' else 'Right'} {found[2]}"
    return None


def check(km, export, docs):
    documented = set()
    for path, text in docs.items():
        for layer, options, rows in MARKER.findall(text):
            documented.add(layer)
            if layer not in km.layers:
                yield f"key-table:{layer}", f"{path} documents a layer the keymap does not have"
                continue
            listed = set()
            for row in rows.splitlines():
                cells = [cell.strip().replace("`", "") for cell in row.strip("|").split(" | ")]
                position = int(cells[0])
                listed.add(position)
                binding = km.bindings[layer][position]
                expected = [str(position), key_name(km, position), sends(km, binding)]
                if cells[:3] != expected:
                    yield f"key-table:{layer}:{position}", f"{path} says {cells[:3]}, the keymap says {expected}"
                elif "labels" in options.split():
                    action = re.sub(r" \\\*$", "", cells[3])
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
