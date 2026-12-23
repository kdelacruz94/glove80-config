"""Exercise the semantic checks on mutated copies of the repo and tiny keymaps."""
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_keymap_semantics as semantics  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FILES = [semantics.KEYMAP, semantics.LAYOUT, semantics.CONF, semantics.README]


def tiny_keymap(*layers):
    """A keymap with named layers; each layer is {position: binding}, default &none."""
    defines = "\n".join(f"#define LAYER_{name} {i}" for i, (name, _) in enumerate(layers))
    blocks = "\n".join(
        f"layer_{name} {{\n bindings = <{' '.join(keys.get(p, '&none') for p in range(80))}>;\n}};"
        for name, keys in layers)
    return semantics.Keymap(f"{defines}\n/* Automatically generated keymap */\n{blocks}\n")


def model(km):
    edges = semantics.explore(km)
    return (dict(semantics.check_recovery(km, edges)) | dict(semantics.check_precedence(km, edges))
            | dict(semantics.check_magic(km, edges)))


class ModelTests(unittest.TestCase):
    def test_mode_without_escape_is_a_lockout(self):
        km = tiny_keymap(("Base", {0: "&to 1"}), ("Mode", {}))
        self.assertIn("recovery:Mode", model(km))

    def test_overlay_below_its_base_is_masked(self):
        km = tiny_keymap(("Base", {0: "&to 2"}), ("Over", {1: "&to 0"}),
                         ("Mode", {0: "&mo 1", 1: "&kp A"}))
        found = model(km)
        self.assertIn("precedence:Over<Mode", found)
        self.assertIn("recovery:Mode", found)  # the masked overlay held the only escape

    def test_overlay_above_its_base_is_reachable(self):
        km = tiny_keymap(("Base", {0: "&to 1"}), ("Mode", {0: "&mo 2", 1: "&kp A"}),
                         ("Over", {1: "&to 0"}))
        found = model(km)
        self.assertNotIn("precedence:Over<Mode", found)
        self.assertNotIn("recovery:Mode", found)
        self.assertIn("reset-combo:Mode", found)  # no `&to 0` combo in this keymap

    def test_magic_below_a_mode_it_selects_fails(self):
        km = tiny_keymap(("QWERTY", {0: "&mo 1"}), ("Magic", {1: "&to 2", 2: "&to 0"}),
                         ("Mode", {0: "&mo 1"}))
        found = model(km)
        self.assertIn("magic-order:Mode", found)
        self.assertIn("magic-reach:Mode", found)
        self.assertIn("precedence:Magic<Mode", found)

    def test_magic_above_its_modes_passes(self):
        km = tiny_keymap(("QWERTY", {0: "&mo 2"}), ("Mode", {0: "&mo 2"}),
                         ("Magic", {1: "&to 1", 2: "&to 0"}))
        self.assertEqual(model(km), {"reset-combo:Mode": "no `&to 0` emergency combo covers this mode"})

    def test_home_row_helper_may_be_masked_by_a_base(self):
        km = tiny_keymap(("QWERTY", {0: "&mo 3"}), ("RightIndex", {1: "&kp A"}),
                         ("Mode", {0: "&mo 1", 1: "&kp B", 2: "&mo 3"}), ("Magic", {1: "&to 2", 2: "&to 0"}))
        found = model(km)
        self.assertNotIn("precedence:RightIndex<Mode", found)
        self.assertNotIn("magic-order:Mode", found)

    def test_macro_layer_switch_is_followed(self):
        km = semantics.Keymap(
            "#define LAYER_Base 0\n#define LAYER_Notes 1\n"
            "ZMK_MACRO(notes_on,\n  wait-ms = <15>;\n  bindings = <&macro_tap &kp CAPS &to LAYER_Notes>;\n)\n"
            "ZMK_MACRO(plain,\n  bindings = <&macro_tap &kp A>;\n)\n"
            "/* Automatically generated keymap */\n")
        self.assertEqual(km.actions("&notes_on"), [("to", 1)])
        self.assertEqual(km.actions("&plain"), [])

    def test_mod_morph_reaches_both_bindings(self):
        km = semantics.Keymap(
            "#define LAYER_Base 0\n#define LAYER_Over 1\n"
            'ws: ws { compatible = "zmk,behavior-mod-morph"; bindings = <&mo LAYER_Over>, <&kp SPACE>; };\n'
            "/* Automatically generated keymap */\n")
        self.assertEqual(km.actions("&ws"), [("mo", 1)])


class RepoTests(unittest.TestCase):
    def check(self, mutate=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in FILES:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(REPO / name, root / name)
            if mutate:
                mutate(root)
            return subprocess.run(
                [sys.executable, str(REPO / "scripts/check_keymap_semantics.py"), "--root", str(root)],
                capture_output=True, text=True)

    def edit(self, root, name, old, new):
        path = root / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def edit_keymap(self, root, old, new):
        """Edit the keymap and mirror its custom sections into the export, as a real fix must."""
        self.edit(root, semantics.KEYMAP, old, new)
        text = (root / semantics.KEYMAP).read_text(encoding="utf-8")
        self.edit_export(root, lambda d: d.update(
            {field: semantics.section(text, *markers) for field, markers in semantics.SECTIONS.items()}))

    def edit_export(self, root, change):
        path = root / semantics.LAYOUT
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def assertFails(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(message, result.stderr)

    def test_current_config_passes_with_no_pending_findings(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("pending (", result.stdout)

    def test_layer_with_79_bindings_fails(self):
        def drop(root):
            self.edit_export(root, lambda d: d["layers"][d["layer_names"].index("Terminal")].pop())
            self.edit(root, semantics.KEYMAP, "&kp F13  &none", "&kp F13")
        self.assertFails(self.check(drop), "bindings:json:Terminal")

    def test_export_binding_drift_fails(self):
        def drift(root):
            self.edit_export(root, lambda d: d["layers"][0][2].update(value="&trans"))
        self.assertFails(self.check(drift), "sync:QWERTY:2")

    def test_custom_dts_drift_fails(self):
        def drift(root):
            self.edit_export(root, lambda d: d.update(custom_devicetree=d["custom_devicetree"] + "\n"))
        self.assertFails(self.check(drift), "custom:custom_devicetree")

    def test_uuid_drift_fails(self):
        def drift(root):
            self.edit(root, semantics.CONF, 'CONFIG_HID_VIZ_CONFIG_ID="15', 'CONFIG_HID_VIZ_CONFIG_ID="25')
        self.assertFails(self.check(drift), "uuid")

    def test_mode_dropped_from_reset_combos_fails(self):
        def drop(root):
            self.edit_keymap(root, "LAYER_Gaming LAYER_Maple LAYER_Bitwig", "LAYER_Gaming LAYER_Bitwig")
        self.assertFails(self.check(drop), "reset-combo:Maple")

    def test_corner_magic_and_free_thumbs(self):
        """Game and Bitwig layers keep Magic on 79 and reset only from the 78+79 corner."""
        text = (REPO / semantics.KEYMAP).read_text(encoding="utf-8")
        km = semantics.Keymap(text)
        positions = dict(re.findall(r"#define (POS_\w+) (\d+)", text))
        combos = [({int(positions[k]) for k in keys.split()}, binding,
                   set(map(km.layer, km.expand(layers.split()))))
                  for keys, binding, layers in re.findall(
                      r"key-positions = <([^>]*)>;\s*bindings = <([^>]*)>;\s*layers = <([^>]*)>", text)]
        resets = [(keys, layers) for keys, binding, layers in combos if ("to", 0) in km.actions(binding)]
        self.assertEqual(len(resets), 4)
        for name in ("Gaming", "Maple", "Bitwig", "Bitwig_Keys"):
            with self.subTest(layer=name):
                layer = km.layers[name]
                self.assertEqual([p for p, b in enumerate(km.bindings[name]) if b.startswith("&magic ")], [79])
                self.assertEqual([keys for keys, layers in resets if layer in layers], [{78, 79}])
                self.assertEqual([keys for keys, _, layers in combos if layer in layers and keys & {52, 53, 54, 55, 56, 57}], [])

    def test_bitwig_keys_always_pairs_caps_lock_with_the_layer(self):
        """Every way in or out through these keys toggles Caps Lock exactly once."""
        text = (REPO / semantics.KEYMAP).read_text(encoding="utf-8")
        km = semantics.Keymap(text)
        for name, target in (("on", "Bitwig_Keys"), ("off", "Bitwig"), ("reset", "QWERTY")):
            with self.subTest(macro=name):
                steps = km.macros[f"bitwig_keys_{name}"]
                self.assertEqual(steps, ["&macro_tap", "&kp CAPS", f"&to LAYER_{target}"])
        entries = {(name, binding) for name, layer in km.bindings.items() for binding in layer
                   if ("to", km.layers["Bitwig_Keys"]) in km.actions(binding)}
        self.assertEqual(entries, {("Bitwig", "&bitwig_keys_on")})

    def test_typing_access_widened_to_a_base_fails(self):
        def widen(root):
            self.edit_keymap(root, "COMBO_LAYERS_TYPING_ACCESS LAYER_QWERTY LAYER_Typing",
                             "COMBO_LAYERS_TYPING_ACCESS LAYER_QWERTY LAYER_Typing LAYER_Maple")
        self.assertFails(self.check(widen), "FAIL precedence:Typing<Maple")

    def test_reselecting_placeholder_keeps_magic_reachable(self):
        def select(root):
            self.edit(root, semantics.KEYMAP, "&to LAYER_Maple         &none",
                      "&to LAYER_Maple         &to LAYER_LoL")
            self.edit_export(root, lambda d: d["layers"][d["layer_names"].index("Magic")][24].update(
                value="&to", params=[{"value": d["layer_names"].index("LoL")}]))
        result = self.check(select)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_precedence_table_drift_fails(self):
        def drift(root):
            self.edit(root, semantics.README, "| 11 | `Maple` |", "| 11 | `Mapel` |")
        self.assertFails(self.check(drift), "precedence-doc")


if __name__ == "__main__":
    unittest.main()
