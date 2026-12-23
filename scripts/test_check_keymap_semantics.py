"""Exercise the semantic checks on mutated copies of the repo and tiny keymaps."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_keymap_semantics as semantics  # noqa: E402
import key_tables  # noqa: E402
import keymap_model as model_of  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FILES = [semantics.KEYMAP, semantics.LAYOUT, semantics.CONF, semantics.SHARED_CONF, semantics.WEST,
         semantics.PINS_DOC, *semantics.DOCS]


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

    def test_mod_morph_and_tap_dance_reach_every_binding(self):
        km = semantics.Keymap(
            "#define LAYER_Base 0\n#define LAYER_Over 1\n"
            'ws: ws { compatible = "zmk,behavior-mod-morph"; bindings = <&mo LAYER_Over>, <&kp SPACE>; };\n'
            "ZMK_TD_LAYER(lower, LAYER_Over)\n"
            "/* Automatically generated keymap */\n")
        self.assertEqual(km.actions("&ws"), [("mo", 1)])
        self.assertEqual(km.actions("&lower"), [("mo", 1), ("to", 1)])

    def test_home_row_macro_holds_its_helper_only_in_bilateral_mode(self):
        text = "{}#define LAYER_QWERTY 0\n#define LAYER_LeftIndex 1\n/* Automatically generated keymap */\n"
        off, on = (semantics.Keymap(text.format(flag)) for flag in ("", "#define ENFORCE_BILATERAL\n"))
        self.assertEqual(off.actions("&LeftIndex (F, LAYER_QWERTY)"), [])
        self.assertEqual(on.actions("&LeftIndex (F, LAYER_QWERTY)"), [("mo", 1)])
        self.assertEqual(on.actions("&LeftIndex (F, LAYER_LeftIndex)"), [])

    def test_unknown_layer_behavior_is_reported_not_guessed(self):
        km = tiny_keymap(("Base", {0: "&surprise LAYER_Mode A"}), ("Mode", {}))
        with self.assertRaises(model_of.Unmodelled):
            km.actions("&surprise LAYER_Mode A")
        self.assertEqual([key for key, _ in semantics.check_modelled(km)], ["unmodelled:surprise"])

    def test_chords_read_the_way_people_write_them(self):
        for code, text in {"LC(LS(M))": "Ctrl+Shift+M", "LS(LC(M))": "Ctrl+Shift+M", "LG(LS(S))": "Win+Shift+S",
                           "LC(LA(LG(F11)))": "Win+Ctrl+Alt+F11", "N7": "7", "LA(LS(COMMA))": "Alt+Shift+,"}.items():
            self.assertEqual(key_tables.chord(code), text)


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

    def test_current_config_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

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
        km = semantics.Keymap((REPO / semantics.KEYMAP).read_text(encoding="utf-8"))
        resets = [c for c in km.combos if ("to", 0) in km.actions(c.binding)]
        self.assertEqual(len(resets), 4)
        thumbs = {52, 53, 54, 55, 56, 57}
        for name in ("Gaming", "Maple", "Bitwig", "Bitwig_Keys"):
            with self.subTest(layer=name):
                layer = km.layers[name]
                self.assertEqual([p for p, b in enumerate(km.bindings[name])
                                  if ("mo", km.layers["Magic"]) in km.actions(b)], [79])
                self.assertEqual([set(c.positions) for c in resets if layer in c.layers], [{78, 79}])
                self.assertEqual([c.name for c in km.combos if layer in c.layers and thumbs & set(c.positions)], [])

    def test_bitwig_keys_always_pairs_caps_lock_with_the_layer(self):
        """Every way in or out through these keys toggles Caps Lock exactly once."""
        km = semantics.Keymap((REPO / semantics.KEYMAP).read_text(encoding="utf-8"))
        for name, target in (("on", "Bitwig_Keys"), ("off", "Bitwig"), ("reset", "QWERTY"), ("magic", "Bitwig")):
            with self.subTest(macro=name):
                steps = km.macros[f"bitwig_keys_{name}"]
                self.assertEqual(steps[:3], ["&macro_tap", "&kp CAPS", f"&to LAYER_{target}"])
                self.assertEqual(steps.count("&kp CAPS"), 1)
        exits = {b for b in km.bindings["Bitwig_Keys"] if km.actions(b)}
        self.assertEqual(exits, {"&bitwig_keys_off", "&bitwig_keys_magic"})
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
            row = "| 23 | Left C5R3 | `to Maple` | Maple |\n"
            self.edit(root, "docs/keys.md", row, row + "| 24 | Left C4R3 | `to LoL` | LoL |\n")
        result = self.check(select)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_precedence_table_drift_fails(self):
        def drift(root):
            self.edit(root, semantics.README, "| 11 | `Maple` |", "| 11 | `Mapel` |")
        self.assertFails(self.check(drift), "precedence-doc")

    # Each case below is a mistake an earlier review found the checks accepting.
    CUSTOM_MISTAKES = {
        "reset position outside the keyboard": (
            "combo-keys:sticky_base_layer_reset_left", "key-positions = <POS_LH_T1 POS_LH_T2 POS_LH_T3>;",
            "key-positions = <POS_LH_T1 POS_LH_T2 99>;"),
        "reset key repeated": (
            "combo-keys:corner_reset", "key-positions = <POS_RH_C5R6 POS_RH_C6R6>;",
            "key-positions = <POS_RH_C5R6 POS_RH_C5R6>;"),
        "reset timeout too short to press": (
            "reset-timeout:corner_reset", "#define COMBO_FIRING_DECAY 50", "#define COMBO_FIRING_DECAY 1"),
        "reset blocked while typing": (
            "reset-idle:corner_reset", "    key-positions = <POS_RH_C5R6 POS_RH_C6R6>;",
            "    require-prior-idle-ms = <60000>;\n    key-positions = <POS_RH_C5R6 POS_RH_C6R6>;"),
        "bootloader on a combo": (
            "risky-key:win_a", "bindings = <&kp LG(A)>;", "bindings = <&bootloader>;"),
        "combo missing from the docs": (
            "combo-table:34+39", "key-positions = <POS_LH_C6R4 POS_LH_C5R4>;",
            "key-positions = <POS_LH_C6R4 POS_LH_C1R4>;"),
        "typing toggle now toggles another layer": (
            "combo-table:58+75", "bindings = <&tog LAYER_Typing>;", "bindings = <&tog LAYER_Mouse>;"),
        "one-shot key changed": (
            "combo-table:52+53", "bindings = <&sk RALT>;", "bindings = <&sk LALT>;"),
        "pause removed from a letter combo": (
            "letter-pause:typing_layer_toggle", "    require-prior-idle-ms = <150>;\n", ""),
        "pause set to nothing": (
            "letter-pause:ctrl_d", "#define COMBO_AFTER_TYPING_MS 100", "#define COMBO_AFTER_TYPING_MS 0"),
        "two combos on the same keys": (
            "combo-clash:sticky_base_layer_reset_right", "key-positions = <POS_RH_C1R5 POS_RH_C2R6>;",
            "key-positions = <POS_RH_T1 POS_RH_T2 POS_RH_T3>;"),
        "combo on an unknown layer": (
            "combo-layers:corner_reset_bitwig_keys", "layers = <LAYER_Bitwig_Keys>;", "layers = <LAYER_Bitwigs>;"),
        "bitwig reset removed": (
            "reset-combo:Bitwig_Keys", "layers = <LAYER_Bitwig_Keys>;", "layers = <LAYER_LoL>;"),
        "terminal chord changed without its docs": (
            "key-table:Terminal:51", "bindings = <&macro_tap &kp LC(U)>;", "bindings = <&macro_tap &kp LC(Y)>;"),
    }

    def test_generated_macro_changed_in_one_file_fails(self):
        def change(root):
            self.edit(root, semantics.KEYMAP, ", <&kp N9>\n                , <&macro_release>",
                      ", <&kp N7>\n                , <&macro_release>")
        self.assertFails(self.check(change), "FAIL sync:macro:&QAT10")

    def test_generated_combo_must_match_and_lose_nothing(self):
        marker = "/* Automatically generated combos definitions */\n/ {\n    combos {\n"
        node = ("combo_x {{ {}key-positions = <POS_LH_C6R4 POS_LH_C2R4>; bindings = <&kp LS(F)>; "
                "layers = <LAYER_LoL>; }};\n")
        export = {"name": "x", "keyPositions": [34, 38], "layers": [12],
                  "binding": {"value": "&kp", "params": [{"value": "LS", "params": [{"value": "G"}]}]}}
        for finding, properties, combos in (("sync:combos", "", []), ("sync:combo:x", "", [export]),
                                            ("sync:combo-props:x", "timeout-ms = <90>; ", [export])):
            with self.subTest(finding):
                def change(root, properties=properties, combos=combos):
                    self.edit(root, semantics.KEYMAP, marker, marker + node.format(properties))
                    self.edit_export(root, lambda d: d.update(combos=combos))
                self.assertFails(self.check(change), f"FAIL {finding}")

    def test_risky_keys_stay_on_magic(self):
        for binding in ("&bootloader", "&bt BT_CLR", "&sys_reset"):
            with self.subTest(binding):
                def change(root, binding=binding):
                    self.edit(root, semantics.KEYMAP, "&kp F13  &none", f"&kp F13  {binding}")
                self.assertFails(self.check(change), "FAIL risky-key:Terminal:5")

    def test_mistakes_made_in_both_files_fail(self):
        for case, (finding, old, new) in self.CUSTOM_MISTAKES.items():
            with self.subTest(case):
                self.assertFails(self.check(lambda root, a=old, b=new: self.edit_keymap(root, a, b)),
                                 f"FAIL {finding}")

    def test_export_only_mistakes_fail(self):
        cases = {
            "sync:macro:&QAT11": lambda d: d["macros"][1]["bindings"].pop(),
            "layer-count": lambda d: d["layers"].append(d["layers"][0]),
            "config:HID_POINTING": lambda d: d["config_parameters"].clear(),
            "key-label:Bitwig:22": lambda d: d["layers"][d["layer_names"].index("Bitwig")][22]["decoration"].update(
                description="Undo (Ctrl+S)"),
        }
        for finding, change in cases.items():
            with self.subTest(finding):
                self.assertFails(self.check(lambda root, c=change: self.edit_export(root, c)), f"FAIL {finding}")

    def test_firmware_switches_are_required(self):
        for conf, flag in ((semantics.SHARED_CONF, "ZMK_MOUSE"), (semantics.CONF, "RAW_HID"),
                           (semantics.CONF, "HID_VIZ")):
            with self.subTest(flag):
                self.assertFails(self.check(lambda root, c=conf, f=flag: self.edit(
                    root, c, f"CONFIG_{f}=y", f"# CONFIG_{f} is not set")), f"FAIL config:{flag}")

    def test_documented_keys_must_match_the_keymap(self):
        cases = {
            "key-table:QWERTY:3": ("docs/keys.md", "| 3 | Left C3R1 | F16 |", "| 3 | Left C3R1 | F17 |"),
            "key-table:Bitwig:11": ("docs/bitwig.md", "| 11 | Left C5R2 | 1 |", "| 11 | Left C4R2 | 1 |"),
            "key-table:Terminal": ("docs/keys.md", "| 23 | Left C5R3 | Ctrl+Shift+W | Settle thread |\n", ""),
            "key-table:docs/keys.md": ("docs/keys.md", "complete labels -->\n", "complete labels -->\n\n"),
            "doc-layers": ("README.md", "| Layers | 29 |", "| Layers | 31 |"),
            "doc-pin:zmk": ("docs/firmware.md", "`ce69e85f", "`de69e85f"),
            "combo-table:34+37": ("docs/keys.md", "| Ctrl+D | Ctrl+D with", "| Ctrl+E | Ctrl+D with"),
        }
        for finding, (path, old, new) in cases.items():
            with self.subTest(finding):
                self.assertFails(self.check(lambda root, args=(path, old, new): self.edit(root, *args)),
                                 f"FAIL {finding}")


if __name__ == "__main__":
    unittest.main()
