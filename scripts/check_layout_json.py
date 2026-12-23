#!/usr/bin/env python3
"""Require a layout export that both the Layout Editor and MoErgoLayerViz can load.

MoErgo's Layout Editor rejects `LG(LS(S))` on import; it wants nested params:
`{"value": "LG", "params": [{"value": "LS", "params": [{"value": "S"}]}]}`.
The keymap file keeps the ZMK string form -- only the JSON is affected.

Values starting with `&` (Custom devicetree passthrough, e.g. `&kp _C(L)`) are
not key codes and are left alone.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from keymap_model import LAYOUT, POSITIONS

ROOT = Path(__file__).resolve().parents[1]
BAD = re.compile(r"^[A-Z][A-Z0-9_]*\(")


def bad_codes(node, path=""):
    """Every parenthesised key code anywhere in the export."""
    if isinstance(node, dict):
        value = node.get("value")
        if isinstance(value, str) and BAD.match(value):
            yield f"{path} = {value!r}"
        for key, child in node.items():
            if key != "value":
                yield from bad_codes(child, f"{path}/{key}")
    elif isinstance(node, list):
        for i, child in enumerate(node):
            yield from bad_codes(child, f"{path}[{i}]")


def usable_export(path):
    """Reasons this file would not load as a Glove80 layout; empty when it would."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"cannot read it as UTF-8 JSON: {error}"]
    if not isinstance(data, dict) or not data:
        return ["top level must be an object"]
    problems = []
    version = data.get("version")
    if next(iter(data)) != "version" or type(version) is not int or version != 1:
        problems.append("the first field must be 'version' with integer 1 "
                        "(MoErgoLayerViz silently falls back otherwise)")
    layers, names = data.get("layers"), data.get("layer_names")
    if not isinstance(layers, list) or not layers or not isinstance(names, list) or len(names) != len(layers):
        return [*problems, "layers must be a non-empty array with one entry per layer name"]
    for name, layer in zip(names, layers, strict=True):
        if not isinstance(layer, list) or len(layer) != POSITIONS:
            problems.append(f"layer {name} must have {POSITIONS} keys")
        elif not all(isinstance(key, dict) and "value" in key for key in layer):
            problems.append(f"layer {name} has a key without a value")
    problems += [f"parenthesised modifier string in key code: {bad}; nest it as params instead"
                 for bad in bad_codes(data)]
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    root = parser.parse_args().root
    if not (root / LAYOUT).is_file():
        print(f"required layout file missing: {LAYOUT}", file=sys.stderr)
        return 1
    failed = False
    for path in sorted((root / "layout").glob("*.json")):
        problems = usable_export(path)
        if not problems:
            text = json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=2, ensure_ascii=False)
            if path.read_bytes() != text.encode("utf-8"):
                problems = ["not in the editor's format: two-space indent, LF, no final newline"]
        for problem in problems:
            print(f"{path.relative_to(root)}: {problem}", file=sys.stderr)
        failed |= bool(problems)
    if failed:
        return 1
    print("ok: layout/*.json loads in the editor and the visualizer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
