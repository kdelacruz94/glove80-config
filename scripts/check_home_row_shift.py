#!/usr/bin/env python3
"""Replay f/j typing traces through the firmware's own hold-tap code.

Needs a C compiler and no network. The settings come from the keymap after the C
preprocessor has run, so they are the ones the firmware gets. This is a host
regression check: it does not cover Zephyr scheduling, key scanning or HID reports.

scripts/fixtures/behavior_hold_tap.c is an unmodified copy of ZMK's MIT-licensed
source at the pinned revision. CI compares it with the checkout it builds from, so an
upgrade that changes the file fails until the copy is reviewed and replaced. Use
--source to make the same comparison locally.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from keymap_model import KEYMAP, Keymap

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
HOLD_TAP = FIXTURES / "behavior_hold_tap.c"
TIMEOUT = 120  # seconds for each compiler or replay process


def run(*args, **kwargs):
    return subprocess.run(args, check=True, timeout=TIMEOUT, encoding="utf-8", **kwargs)


def preprocess(keymap):
    """The keymap as the firmware sees it, with every macro and #ifdef resolved."""
    source = re.sub(r"^\s*#\s*include.*$", "", keymap, flags=re.M)
    with tempfile.TemporaryDirectory() as empty:  # older GCC rejects __has_include with no search path
        return run("cc", "-E", "-P", "-w", "-undef", "-nostdinc", "-I", empty, "-x", "assembler-with-cpp", "-",
                   input=source, stdout=subprocess.PIPE).stdout


def number(node, name):
    """An integer property; the preprocessor leaves arithmetic such as `(150 + 30)`."""
    text = re.search(rf"\b{name} = <([^>]*)>;", node)[1]
    if not re.fullmatch(r"[\d\s()+*-]+", text):
        raise ValueError(f"{name} is not a number: {text!r}")
    return eval(text)  # digits and arithmetic only, checked above


HOLD_RANGE = range(100, 501)  # ms: shorter fires while typing, longer feels broken


def check_hold_times(text):
    """Every compiled hold-tap needs a usable hold time, not only f and j."""
    nodes = re.findall(r"(\w+): \w+ \{([^{}]*zmk,behavior-hold-tap[^{}]*)\}", text)
    for label, node in nodes:
        if "tapping-term-ms" in node and number(node, "tapping-term-ms") not in HOLD_RANGE:
            raise ValueError(f"{label} holds after {number(node, 'tapping-term-ms')} ms, "
                             f"outside {HOLD_RANGE.start}-{HOLD_RANGE.stop - 1} ms")
    return len(nodes)


def read_configs(keymap):
    """C initialisers for the f and j hold-taps, taken from the preprocessed keymap."""
    if Keymap(keymap).bilateral:
        raise ValueError("ENFORCE_BILATERAL is on; the replay does not model that mode")
    text = preprocess(keymap)
    check_hold_times(text)
    base = re.search(r"layer_QWERTY \{\s*bindings = <(.*?)>;", text, re.S)[1]
    keys = [" ".join(key.split()) for key in re.split(r"(?=&)", base) if key.strip()]
    configs = []
    for side, position, letter in (("left", 38, "F"), ("right", 41, "J")):
        if not re.fullmatch(rf"&{side}_index [LR]SFT {letter}", keys[position]):
            raise ValueError(f"position {position} is {keys[position]!r}, not the {side}_index Shift key")
        node = re.search(rf"\b{side}_index: \w+ \{{(.*?)\}};", text, re.S)[1]
        if not re.search(r"\bbindings = <&kp>, <&kp>;", node):
            raise ValueError(f"{side}_index must hold and tap &kp")
        if "hold-while-undecided;" in node or "retro-tap;" in node:
            raise ValueError(f"{side}_index uses an option the replay does not model")
        flavor = re.search(r'flavor = "([^"]+)"', node)[1].upper().replace("-", "_")
        positions = re.search(r"hold-trigger-key-positions = <([^>]*)>;", node)[1].split()
        release = "true" if re.search(r"^\s*hold-trigger-on-release;", node, re.M) else "false"
        configs.append(
            f"static const struct behavior_hold_tap_config {side}_cfg = {{"
            f".flavor=FLAVOR_{flavor},.tapping_term_ms={number(node, 'tapping-term-ms')},"
            f".require_prior_idle_ms={number(node, 'require-prior-idle-ms')},"
            f".quick_tap_ms={number(node, 'quick-tap-ms')},.hold_trigger_on_release={release},"
            ".hold_behavior_dev=\"kp\",.tap_behavior_dev=\"kp\","
            f".hold_trigger_key_positions_len={len(positions)},"
            f".hold_trigger_key_positions={{{','.join(positions)}}}}};")
    return configs


def replay(configs):
    # Only platform headers are removed; decision, capture, release and timer code stay intact.
    source = re.sub(r"^#include .*$", "", HOLD_TAP.read_text(encoding="utf-8"), flags=re.M)
    program = (FIXTURES / "home_row_shift.c").read_text(encoding="utf-8")
    program = program.replace("/* PINNED_HOLD_TAP_SOURCE */", source)
    program = program.replace("/* KEYMAP_CONFIG */", "\n".join(configs))
    with tempfile.TemporaryDirectory() as build:
        path = Path(build)
        (path / "replay.c").write_text(program, encoding="utf-8")
        run("cc", "-std=gnu11", "-O0", "-Wall", "-Werror", "-Wno-unused-function", "-Wno-unused-variable",
            str(path / "replay.c"), "-o", str(path / "replay"))
        run(str(path / "replay"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, help="firmware checkout's behavior_hold_tap.c to compare with the copy")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        if args.source and args.source.read_bytes() != HOLD_TAP.read_bytes():
            raise ValueError(f"{args.source} differs from {HOLD_TAP.name}; review it, then replace the copy")
        replay(read_configs((args.root / KEYMAP).read_text(encoding="utf-8")))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"FAIL f/j replay: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
