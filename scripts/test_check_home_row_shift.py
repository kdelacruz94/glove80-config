"""The f/j replay must test the settings the firmware gets, or fail."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_home_row_shift as replay
from keymap_model import KEYMAP

REPO = Path(__file__).resolve().parents[1]
TEXT = (REPO / KEYMAP).read_text(encoding="utf-8")


@unittest.skipUnless(shutil.which("cc"), "needs a C compiler")
class ReplayTests(unittest.TestCase):
    def edit(self, old, new):
        self.assertIn(old, TEXT)
        return TEXT.replace(old, new, 1)

    def test_reads_the_tuned_values(self):
        for config in replay.read_configs(TEXT):
            self.assertIn(".flavor=FLAVOR_TAP_PREFERRED,.tapping_term_ms=200,.require_prior_idle_ms=0", config)
            self.assertIn(".hold_trigger_on_release=true", config)

    def test_value_set_on_the_node_wins_over_the_named_setting(self):
        start = TEXT.index("left_index: homey_left_index {")
        node = TEXT[start:TEXT.index("};", start)]
        changed = TEXT.replace(node, node.replace("<HRM_SHIFT_TAPPING_TERM_MS>", "<(250 + 50)>"), 1)
        self.assertNotEqual(changed, TEXT)
        left, right = replay.read_configs(changed)
        self.assertIn(".tapping_term_ms=300,", left)
        self.assertIn(".tapping_term_ms=200,", right)

    def test_rejects_keys_the_replay_would_not_be_testing(self):
        cases = {
            "f is a plain key": self.edit("&LeftIndex (F, LAYER_QWERTY)", "&kp F"),
            "bilateral mode": self.edit("//#define ENFORCE_BILATERAL ", "#define ENFORCE_BILATERAL "),
            "macro redirected": TEXT.replace("/* Automatically generated keymap */",
                                             "#undef RightIndex\n#define RightIndex(key, layer) kp key\n"
                                             "/* Automatically generated keymap */"),
        }
        for name, text in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                replay.read_configs(text)

    def test_unusable_hold_time_on_any_key_fails(self):
        changed = TEXT.replace("tapping-term-ms = <THUMB_HOLDING_TIME>;", "tapping-term-ms = <2000>;", 1)
        self.assertNotEqual(changed, TEXT)
        with self.assertRaisesRegex(ValueError, "2000 ms"):
            replay.read_configs(changed)

    def test_guide_repeats_the_real_timing(self):
        guide = (REPO / "docs/home-row-shift.md").read_text(encoding="utf-8")
        for field, documented in (("tapping_term_ms", "tapping-term-ms"), ("quick_tap_ms", "quick-tap-ms"),
                                  ("require_prior_idle_ms", "require-prior-idle-ms")):
            value = re.search(rf"\| `{documented}` \| (\d+) \|", guide)[1]
            for config in replay.read_configs(TEXT):
                self.assertIn(f".{field}={value},", config)

    def run_script(self, *args):
        return subprocess.run([sys.executable, str(REPO / "scripts/check_home_row_shift.py"), *args],
                              capture_output=True, encoding="utf-8")

    def test_bad_timing_and_changed_firmware_source_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / KEYMAP).parent.mkdir()
            (root / KEYMAP).write_text(
                self.edit("#define HRM_SHIFT_TAPPING_TERM_MS 200", "#define HRM_SHIFT_TAPPING_TERM_MS 120"),
                encoding="utf-8")
            result = self.run_script("--root", temp)
            self.assertEqual(result.returncode, 1)
            self.assertIn("FAIL", result.stdout + result.stderr)
            source = root / "behavior_hold_tap.c"
            source.write_bytes(replay.HOLD_TAP.read_bytes() + b"\n")
            result = self.run_script("--source", str(source))
            self.assertEqual(result.returncode, 1)
            self.assertIn("differs from behavior_hold_tap.c", result.stderr)

    def test_a_hung_process_is_stopped(self):
        with patch.object(replay, "TIMEOUT", 0.2), self.assertRaises(subprocess.TimeoutExpired):
            replay.run("sleep", "5")


if __name__ == "__main__":
    unittest.main()
