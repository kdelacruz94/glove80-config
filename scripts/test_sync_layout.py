"""Exercise the keymap-to-export sync on real edits to this repo's layout."""
import copy
import json
import unittest
from pathlib import Path

import check_keymap_semantics as semantics
import sync_layout
from keymap_model import KEYMAP, LAYOUT, Keymap

REPO = Path(__file__).resolve().parents[1]
TEXT = (REPO / KEYMAP).read_text(encoding="utf-8")
EXPORT = json.loads((REPO / LAYOUT).read_text(encoding="utf-8"))


class SyncTests(unittest.TestCase):
    def sync(self, text):
        km, export = Keymap(text), copy.deepcopy(EXPORT)
        changed = sync_layout.sync(km, export)
        self.assertEqual([*semantics.check_shape(km, export), *semantics.check_sync(km, export)], [])
        return changed, export

    def replace(self, old, new, text=TEXT):
        self.assertEqual(text.count(old), 1, old)
        return text.replace(old, new)

    def test_current_files_are_already_in_sync(self):
        changed, export = self.sync(TEXT)
        self.assertEqual((changed, export), ([], EXPORT))

    def test_changed_key_is_encoded_and_loses_its_old_label(self):
        changed, export = self.sync(self.replace("&kp LC(LS(M))  &kp LC(LS(A))", "&kp LC(LS(LBKT))  &kp LC(LS(A))"))
        self.assertEqual(changed, ["Terminal 28: &kp LC(LS(M)) -> &kp LC(LS(LBKT))"])
        key = export["layers"][-1][28]
        self.assertEqual(key["params"], [{"value": "LC", "params": [{"value": "LS", "params": [{"value": "LBKT"}]}]}])
        self.assertNotIn("description", key["decoration"])

    def test_missing_key_names_the_layer(self):
        with self.assertRaisesRegex(ValueError, "layer Terminal has 79 keys"):
            sync_layout.sync(Keymap(self.replace("&kp F13  &none", "&kp F13")), copy.deepcopy(EXPORT))

    def test_comment_inside_a_layer_is_not_a_key(self):
        self.assertEqual(self.sync(self.replace("&kp F13  &none", "&kp F13 // dictate\n  &none"))[0], [])

    def test_custom_section_edit_is_copied(self):
        changed, _ = self.sync(self.replace("#define COMBO_FIRING_DECAY 50", "#define COMBO_FIRING_DECAY 45"))
        self.assertEqual(changed, ["custom_defined_behaviors"])

    def test_every_behavior_survives_a_round_trip(self):
        """Rebuilding the whole export from the keymap gives an equivalent layout."""
        km, export = Keymap(TEXT), copy.deepcopy(EXPORT)
        for name, layer in zip(km.names, export["layers"], strict=True):
            layer[:] = [sync_layout.to_node(binding, km) for binding in km.bindings[name]]
        self.assertEqual(list(semantics.check_sync(km, export)), [])

    def test_removed_layer_renumbers_selectors_and_combos(self):
        start = TEXT.index("        layer_LoL {")
        text = TEXT[:start] + TEXT[TEXT.index("        layer_Bitwig {"):]
        defines = [name for name in Keymap(TEXT).names if name != "LoL"]
        first = text.index("#define LAYER_QWERTY 0")
        text = (text[:first] + "\n".join(f"#define LAYER_{n} {i}" for i, n in enumerate(defines))
                + text[text.index("\n\n", first):])
        changed, export = self.sync(text.replace("LAYER_LoL ", ""))
        self.assertEqual(export["layer_names"], defines)
        self.assertEqual([c for c in changed if not c.startswith(("layers", "custom"))], [])  # keys only renumber
        magic = export["layers"][defines.index("Magic")]
        self.assertEqual(magic[11]["params"], [{"value": defines.index("Bitwig")}])
        self.assertEqual(magic[11]["decoration"]["label"], "Bitwig")


if __name__ == "__main__":
    unittest.main()
