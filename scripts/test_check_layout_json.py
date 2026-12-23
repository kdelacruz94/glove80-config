"""Exercise the layout check through its CI command with isolated fixtures."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_layout_json import usable_export
from keymap_model import LAYOUT

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/check_layout_json.py"


def canonical(data):
    return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")


def layout(**changes):
    keys = [{"value": "&none"} for _ in range(80)]
    return {"version": 1, "layer_names": ["QWERTY"], "layers": [keys], "combos": [], "macros": [], **changes}


def with_key(key):
    data = layout()
    data["layers"][0][0] = key
    return data


class LayoutTests(unittest.TestCase):
    def check(self, content=None, name=LAYOUT):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            if content is not None:
                (root / name).parent.mkdir()
                (root / name).write_bytes(content if isinstance(content, bytes) else canonical(content))
            return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)],
                                  capture_output=True, encoding="utf-8")

    def assertRejects(self, content, message):
        result = self.check(content)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stderr)

    def test_minimal_and_current_exports_pass(self):
        for content in (layout(), (REPO / LAYOUT).read_bytes()):
            result = self.check(content)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_default_root_works_from_any_directory(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], cwd=os.path.abspath(os.sep), capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_expected_layout_fails(self):
        for content, name in ((None, LAYOUT), (layout(), "layout/other.json")):
            with self.subTest(name=name):
                result = self.check(content, name)
                self.assertEqual(result.returncode, 1)
                self.assertIn("required layout file missing", result.stderr)

    def test_version_must_be_integer_one_and_first(self):
        missing = layout()
        del missing["version"]
        moved = {**missing, "version": 1}
        for data in (missing, moved, *(layout(version=v) for v in (2, "1", True, 1.0, None))):
            with self.subTest(version=data.get("version"), first=next(iter(data))):
                self.assertRejects(data, "'version' with integer 1")

    def test_layers_must_be_complete(self):
        short = layout()
        short["layers"][0].pop()
        for data in (layout(layers=[]), layout(layers=None), layout(layers={}), layout(layer_names=[]),
                     layout(layer_names=["A", "B"]), layout(layers=[], layer_names=[])):
            with self.subTest(layers=str(data["layers"])[:20], names=data["layer_names"]):
                self.assertRejects(data, "one entry per layer name")
        for data in (layout(layers=[[]]), layout(layers=["invalid"]), short):
            self.assertRejects(data, "must have 80 keys")
        self.assertRejects(with_key({}), "a key without a value")

    def test_modifier_strings_fail_anywhere_in_the_export(self):
        bad = {"value": "&kp", "params": [{"value": "LG(LS(S))"}]}
        for data in (with_key(bad), layout(combos=[{"name": "x", "binding": bad}]),
                     layout(macros=[{"name": "&x", "bindings": [bad]}])):
            self.assertRejects(data, "parenthesised modifier string")

    def test_nested_modifiers_and_custom_values_pass(self):
        for key in ({"value": "&kp", "params": [{"value": "LG", "params": [{"value": "S"}]}]},
                    {"value": "Custom", "params": [{"value": "&kp _C(L)"}]}):
            result = self.check(with_key(key))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_only_the_editor_format_passes(self):
        data = layout()
        for content in (canonical(data) + b"\n", canonical(data).replace(b"\n", b"\r\n"),
                        json.dumps(data, indent=4).encode()):
            self.assertRejects(content, "not in the editor's format")

    def test_unreadable_files_are_reported(self):
        for content in (b"{", b"\xff\xfe", b"[]"):
            self.assertEqual(self.check(content).returncode, 1)
        self.assertTrue(usable_export(Path("/nonexistent.json")))


if __name__ == "__main__":
    unittest.main()
