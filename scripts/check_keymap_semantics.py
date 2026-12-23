#!/usr/bin/env python3
"""Semantic checks the firmware compiler cannot make: layer shape, export sync,
UUID agreement, persistent-mode recovery, overlay precedence and Magic access.

Per-key RGB presence needs the generated devicetree, so scripts/check_rgb_build.py
checks it after each board build instead.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import key_tables
from keymap_model import (HOME_ROW, KEYMAP, LAYOUT, POSITIONS, SECTIONS, Keymap, Unmodelled,
                          explore, normalize, render, section)

ROOT = Path(__file__).resolve().parents[1]
CONF = "config/glove80_lh.conf"
SHARED_CONF = "config/glove80.conf"
README = "README.md"
WEST = "config/west.yml"
PINS_DOC = "docs/firmware.md"
DOCS = (README, "docs/keys.md", "docs/bitwig.md")


def check_recovery(km, edges):
    reverse = {}
    for state, nexts in edges.items():
        for n in nexts:
            reverse.setdefault(n, set()).add(state)
    home = (frozenset({0}), frozenset())
    safe, todo = set(), [home]
    while todo:
        state = todo.pop()
        if state not in safe:
            safe.add(state)
            todo.extend(reverse.get(state, ()))
    stuck = {max(p) for p, h in edges if not h and (p, h) not in safe}
    for layer in sorted(stuck):
        yield f"recovery:{km.names[layer]}", "no key sequence returns this persistent mode to QWERTY"
    modes = {max(p) for p, h in edges if not h} - {0}
    resets = [combo.layers for combo in km.combos if ("to", 0) in km.actions(combo.binding)]
    for layer in sorted(modes):
        if not any(layer in layers for layers in resets):
            yield f"reset-combo:{km.names[layer]}", "no `&to 0` emergency combo covers this mode"


def check_precedence(km, edges):
    """An overlay held from a persistent base must not be masked by that base.

    Bases are the layers a `&to` selects; a toggled overlay is not a base. Home-row
    helpers serve QWERTY and sit below every other base by design: over another base
    the hold still presses its modifier, and the base keeps its own keys (Maple's
    arrows). See README "Layer precedence".
    """
    targets = [b for layer in km.bindings.values() for b in layer]
    targets += [combo.binding for combo in km.combos]
    bases = {layer for b in targets for kind, layer in km.actions(b) if kind == "to"}
    seen = set()
    for persistent, held in edges:
        base = max(persistent)
        if len(persistent) != 2 or base not in bases:
            continue
        for overlay in sorted(held):
            if km.names[overlay] in HOME_ROW:
                continue
            masked = [p for p in range(POSITIONS) if overlay < base
                      and km.bindings[km.names[overlay]][p] != "&trans"
                      and km.bindings[km.names[base]][p] != "&trans"]
            if masked and (overlay, base) not in seen:
                seen.add((overlay, base))
                yield (f"precedence:{km.names[overlay]}<{km.names[base]}",
                       f"{km.names[overlay]} held from {km.names[base]} is masked at positions {masked}")


def check_magic(km, edges):
    """Magic must sit above every mode it selects and be reachable from each one."""
    if "Magic" not in km.layers:
        return
    magic = km.layers["Magic"]
    selected = {layer: kind for b in km.bindings["Magic"]
                for kind, layer in km.actions(b) if kind in ("to", "tog") and layer != 0}
    for layer in sorted(selected):
        if layer > magic:
            yield f"magic-order:{km.names[layer]}", f"Magic ({magic}) is below {km.names[layer]} ({layer})"
        if selected[layer] != "to":
            continue
        start, seen = (frozenset({0, layer}), frozenset()), set()
        todo = [start] if start in edges else []
        while todo:
            state = todo.pop()
            if state not in seen:
                seen.add(state)
                todo.extend(edges[state])
        if not any(magic in held and magic == max(p | held) for p, held in seen):
            yield f"magic-reach:{km.names[layer]}", f"no key sequence from {km.names[layer]} activates Magic"


PRECEDENCE_HEADING = "### Layer precedence"


def check_precedence_doc(km, readme):
    """README's precedence table must list the layers in keymap order."""
    doc = readme.split(PRECEDENCE_HEADING, 1)[-1].split("\n#", 1)[0] if PRECEDENCE_HEADING in readme else ""
    rows = [(int(i), name) for i, name in re.findall(r"^\| (\d+) \| `(\w+)` \|", doc, re.M)]
    if rows != list(enumerate(km.names)):
        yield "precedence-doc", f"README {PRECEDENCE_HEADING!r} table {rows} != keymap order {km.names}"


def check_shape(km, export):
    if export["layer_names"] != km.names:
        yield "layer-names", f"export {export['layer_names']} != keymap defines {km.names}"
    if list(km.bindings) != km.names:
        yield "layer-blocks", f"keymap layer blocks {list(km.bindings)} != defines {km.names}"
    if len(export["layers"]) != len(export["layer_names"]):
        yield "layer-count", f"export has {len(export['layers'])} layers for {len(export['layer_names'])} names"
    for name, layer in zip(export["layer_names"], export["layers"], strict=False):
        if len(layer) != POSITIONS:
            yield f"bindings:json:{name}", f"export layer {name} has {len(layer)} bindings"
    for name, bindings in km.bindings.items():
        if len(bindings) != POSITIONS:
            yield f"bindings:keymap:{name}", f"keymap layer {name} has {len(bindings)} bindings"


def check_modelled(km):
    """Every key and combo that names a layer must be one the layer model understands."""
    bindings = {b for layer in km.bindings.values() for b in layer} | {c.binding for c in km.combos}
    for binding in sorted(bindings):
        try:
            km.actions(binding)
        except Unmodelled as unknown:
            yield f"unmodelled:{unknown}", f"teach keymap_model.actions what {binding!r} does"


# Keys that take the keyboard offline or unpair it; one slip on a typing layer is costly.
RISKY = re.compile(r"&(bootloader|sys_reset|bt BT_(CLR|CLR_ALL|DISC))\b")


def check_risky_keys(km):
    for name, layer in km.bindings.items():
        for position, binding in enumerate(layer):
            if name != "Magic" and RISKY.match(binding):
                yield f"risky-key:{name}:{position}", f"{binding} belongs on the Magic layer only"
    for combo in km.combos:
        if RISKY.match(combo.binding):
            yield f"risky-key:{combo.name}", f"{combo.binding} must not be a combo"


RESET_TIMEOUT = range(30, 101)  # ms: reachable by hand, but not by ordinary typing
LETTER_PAUSE = range(50, 301)  # ms without typing before a combo on a letter key may fire
LETTER = re.compile(r"&(kp [A-Z]|(Left|Right)(Pinky|Ringy|Middy|Index) \(.*\))$")


def check_combos(km):
    seen = []
    for combo in km.combos:
        keys = combo.positions
        if None in keys or not all(0 <= p < POSITIONS for p in keys if p is not None) or len(set(keys)) < 2:
            yield f"combo-keys:{combo.name}", f"needs two or more distinct positions 0-{POSITIONS - 1}, has {keys}"
        if None in combo.layers:
            yield f"combo-layers:{combo.name}", f"names an unknown layer: {combo.properties['layers']}"
        if ("to", 0) in km.actions(combo.binding):
            if combo.timeout not in RESET_TIMEOUT:
                yield (f"reset-timeout:{combo.name}",
                       f"{combo.timeout} ms is outside {RESET_TIMEOUT.start}-{RESET_TIMEOUT.stop - 1} ms")
            if "require-prior-idle-ms" in combo.properties:
                yield f"reset-idle:{combo.name}", "an emergency reset must also work right after a key press"
        elif combo.layers & {0} and None not in keys and any(LETTER.match(km.bindings[km.names[0]][p]) for p in keys
                                                             if p < POSITIONS):
            if km.number(combo.properties.get("require-prior-idle-ms", "0")) not in LETTER_PAUSE:
                yield (f"letter-pause:{combo.name}", "a combo on a letter key needs require-prior-idle-ms of "
                       f"{LETTER_PAUSE.start}-{LETTER_PAUSE.stop - 1}, or it delays typing and fires by accident")
        for other in seen:
            if set(other.positions) == set(keys) and other.layers & combo.layers:
                shared = [km.names[i] for i in sorted((other.layers & combo.layers) - {None})]
                yield f"combo-clash:{combo.name}", f"same keys as {other.name} on {shared}"
        seen.append(combo)


def generated_macros(text):
    """Bindings and timing of the editor-managed macros."""
    body = section(text, "/* Automatically generated macro definitions */",
                   "/* Automatically generated behavior definitions */") or ""
    for node in re.findall(r"\w+: \w+ \{(.*?)\n        \};", body, re.S):
        name = re.search(r'label = "(&\w+)";', node)[1]
        bindings = re.search(r"bindings = (.*?);", node, re.S)[1]
        yield name, {"bindings": re.findall(r"<([^<>]*)>", bindings),
                     **{key: int(value) for key, value in re.findall(r"(wait-ms|tap-ms) = <(\d+)>;", node)}}


def check_sync(km, export):
    names = export["layer_names"]
    for name, layer in zip(names, export["layers"], strict=True):
        for p, (node, binding) in enumerate(zip(layer, km.bindings[name], strict=True)):
            if normalize(render(node, names), km) != normalize(binding, km):
                yield (f"sync:{name}:{p}",
                       f"{name} position {p}: export {render(node, names)!r} != keymap {binding!r}")
    for field, (before, after) in SECTIONS.items():
        if section(km.text, before, after) != export[field]:
            yield f"custom:{field}", f"export {field} differs from the keymap text after {before.strip()!r}"

    keymap_combos = {c.name: c for c in km.combos if c.generated}
    export_combos = {c["name"]: c for c in export["combos"]}
    if sorted(keymap_combos) != sorted(export_combos):
        yield "sync:combos", f"export combos {sorted(export_combos)} != keymap {sorted(keymap_combos)}"
    for name in sorted(keymap_combos.keys() & export_combos.keys()):
        ours, theirs = keymap_combos[name], export_combos[name]
        extra = sorted(set(ours.properties) - {"key-positions", "bindings", "layers"})
        if extra:
            yield f"sync:combo-props:{name}", f"the export cannot carry {extra}"
        if ((ours.positions, ours.layers, normalize(ours.binding, km))
                != (theirs["keyPositions"], set(theirs["layers"]), normalize(render(theirs["binding"], names), km))):
            yield f"sync:combo:{name}", "keys, layers or binding differ between the export and the keymap"

    keymap_macros = {name: {**body, "bindings": [normalize(b, km) for b in body["bindings"]]}
                     for name, body in generated_macros(km.text)}
    export_macros = {}
    for macro in export["macros"]:
        body = {"bindings": [normalize(render(b, names), km) for b in macro["bindings"]]}
        body |= {key: macro[field] for key, field in (("wait-ms", "waitMs"), ("tap-ms", "tapMs"))
                 if macro.get(field) is not None}
        export_macros[macro["name"]] = body
    for name in sorted(keymap_macros.keys() | export_macros.keys()):
        if keymap_macros.get(name) != export_macros.get(name):
            yield f"sync:macro:{name}", f"export {export_macros.get(name)} != keymap {keymap_macros.get(name)}"


def check_uuid(export, conf, readme):
    found = {
        "layout": export.get("uuid"),
        CONF: (re.findall(r'^CONFIG_HID_VIZ_CONFIG_ID="([^"]*)"', conf, re.M) or [None])[0],
        README: (re.findall(r"\| Editor UUID \| `([^`]*)` \|", readme) or [None])[0],
    }
    if len(set(found.values())) != 1 or None in found.values():
        yield "uuid", f"layout UUIDs disagree: {found}"


def check_facts(km, readme, west, pins):
    """Numbers and revisions the docs repeat."""
    if f"| Layers | {len(km.names)} |" not in readme:
        yield "doc-layers", f"{README} must say `| Layers | {len(km.names)} |`"
    for project, revision in re.findall(r"- name: ([\w-]+)\n(?:\s+remote: .*\n)?\s+revision: ([0-9a-f]{40})", west):
        if not re.search(rf"\| `{revision}` \| `{re.escape(WEST)}`, `{project}` \|", pins):
            yield f"doc-pin:{project}", f"{PINS_DOC} does not list the {WEST} revision {revision}"


def check_config(km, export, shared, central):
    """Firmware switches the keymap and the visualizer need."""
    def enabled(text, flag):
        return re.search(rf"^CONFIG_{flag}=y$", text, re.M) is not None

    pointing = {"paramName": "HID_POINTING", "value": "y"} in export["config_parameters"]
    if any(re.match(r"&(mmv|msc|mkp)\b", b) for layer in km.bindings.values() for b in layer):
        if not pointing:
            yield "config:HID_POINTING", "mouse keys need HID_POINTING=y in the export"
        if not enabled(shared, "ZMK_MOUSE"):
            yield "config:ZMK_MOUSE", f"mouse keys need CONFIG_ZMK_MOUSE=y in {SHARED_CONF}"
    for flag in ("RAW_HID", "HID_VIZ"):
        if not enabled(central, flag):
            yield f"config:{flag}", f"the visualizer needs CONFIG_{flag}=y in {CONF}"
        if enabled(shared, flag):
            yield f"config-shared:{flag}", f"CONFIG_{flag} is central-only; keep it out of {SHARED_CONF}"


def findings(root):
    def read(name):
        return (root / name).read_text(encoding="utf-8")

    km = Keymap(read(KEYMAP))
    export = json.loads(read(LAYOUT))
    readme = read(README)
    yield from check_shape(km, export)
    yield from check_uuid(export, read(CONF), readme)
    yield from check_config(km, export, read(SHARED_CONF), read(CONF))
    yield from check_precedence_doc(km, readme)
    yield from check_facts(km, readme, read(WEST), read(PINS_DOC))
    yield from check_risky_keys(km)
    unmodelled = list(check_modelled(km))
    yield from unmodelled
    shaped = (export["layer_names"] == km.names == list(km.bindings)
              and len(export["layers"]) == len(km.names)
              and all(len(b) == POSITIONS for b in [*km.bindings.values(), *export["layers"]]))
    if unmodelled or not shaped:
        return  # the checks below need a keymap the model can read
    yield from check_combos(km)
    yield from check_sync(km, export)
    yield from key_tables.check(km, export, {name: read(name) for name in DOCS if (root / name).is_file()})
    edges = explore(km)
    yield from check_recovery(km, edges)
    yield from check_precedence(km, edges)
    yield from check_magic(km, edges)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    found = dict(findings(args.root))
    for key in sorted(found):
        print(f"FAIL {key}: {found[key]}", file=sys.stderr)
    if found:
        return 1
    print("ok: both files, the docs and the layer rules agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
