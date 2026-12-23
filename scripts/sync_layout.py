#!/usr/bin/env python3
"""Copy hand edits from config/glove80.keymap into the layout JSON.

Edit the keymap, run this, then review both diffs. It follows added, removed
and reordered layers, and updates key bindings and the two custom sections. A changed
key keeps its visualizer icon but loses its old description and label, because those
described the old key.

Editor-managed combos and macros are not converted: edit those in both files, and
check_keymap_semantics.py will confirm they agree.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from keymap_model import KEYMAP, LAYOUT, POSITIONS, SECTIONS, Keymap, normalize, render, section

ROOT = Path(__file__).resolve().parents[1]
# Behaviors the Layout Editor stores as structured nodes; everything else is a
# `Custom` node holding the devicetree text.
EDITOR = {"&kp", "&mt", "&sk", "&to", "&tog", "&sl", "&none", "&trans", "&mmv", "&mkp", "&rgb_ug",
          "&caps_word", "&lower", "&bt", "&bt_0", "&bt_1", "&bt_2", "&bt_3", "&bootloader", "&out"}


def parameter(text, km):
    if (layer := km.layer(text)) is not None and text.startswith("LAYER_"):
        return {"value": layer}
    found = re.fullmatch(r"([A-Z]\w*)\((.*)\)", text)
    return {"value": found[1], "params": [parameter(found[2], km)]} if found else {"value": text}


def to_node(binding, km):
    """The export node for one keymap binding; the inverse of keymap_model.render."""
    name, *args = binding.split()
    if binding == "&magic LAYER_Magic 0":
        return {"value": "&magic"}
    if binding == "&sys_reset":
        return {"value": "&reset"}
    # The editor cannot resolve codes this keymap defines itself, such as KEY_LH_C2R6.
    local = any(token in km.defines for token in re.findall(r"\w+", " ".join(args)) if not token.startswith("LAYER_"))
    if local or (name not in EDITOR and not name.startswith("&QAT")):
        return {"value": "Custom", "params": [{"value": binding}]}
    return {"value": name, **({"params": [parameter(arg, km) for arg in args]} if args else {})}


def match_layers(km, export):
    """Give the export the keymap's layers in the keymap's order, following each by name."""
    old = export["layer_names"]
    index = {i: km.layers[name] for i, name in enumerate(old) if name in km.layers}
    arrays = dict(zip(old, export["layers"], strict=True))
    export["layer_names"] = list(km.names)
    export["layers"] = [arrays.get(name) or [{"value": "&none"} for _ in range(POSITIONS)] for name in km.names]
    for layer in export["layers"]:
        for node in layer:
            if node["value"] in ("&to", "&tog", "&sl", "&mo"):
                for param in node["params"]:
                    param["value"] = index.get(param["value"], param["value"])
    for combo in export["combos"]:
        combo["layers"] = [index[i] for i in combo["layers"] if i in index]


def sync(km, export):
    """Update `export` in place; return a line for each thing that changed."""
    changed = []
    for name in km.names:
        if (count := len(km.bindings.get(name, []))) != POSITIONS:
            raise ValueError(f"layer {name} has {count} keys in {KEYMAP}; it needs {POSITIONS}")
    if export["layer_names"] != km.names:
        changed.append(f"layers: {export['layer_names']} -> {km.names}")
        match_layers(km, export)
    for name, layer in zip(km.names, export["layers"], strict=True):
        for position, (node, binding) in enumerate(zip(layer, km.bindings[name], strict=True)):
            if normalize(render(node, km.names), km) == normalize(binding, km):
                continue
            new = to_node(binding, km)
            decoration = {k: v for k, v in node.get("decoration", {}).items() if k not in ("description", "label")}
            if decoration and binding not in ("&none", "&trans"):
                new["decoration"] = decoration
            changed.append(f"{name} {position}: {render(node, km.names)} -> {binding}")
            layer[position] = new
    for field, (before, after) in SECTIONS.items():
        text = section(km.text, before, after)
        if text is None:
            raise ValueError(f"cannot find the keymap section for {field}")
        if export[field] != text:
            export[field] = text
            changed.append(field)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    root = parser.parse_args().root
    km = Keymap((root / KEYMAP).read_text(encoding="utf-8"))
    path = root / LAYOUT
    export = json.loads(path.read_text(encoding="utf-8"))
    try:
        changed = sync(km, export)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    path.write_bytes(json.dumps(export, indent=2, ensure_ascii=False).encode("utf-8"))
    print("\n".join(changed) or "already in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
