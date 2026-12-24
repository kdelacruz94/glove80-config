"""Runs the flash watcher check in CI, whose workflow has no step of its own for it."""
import os
import unittest

import check_flash_watch


@unittest.skipUnless(os.environ.get("CI"), "gate.toml runs scripts/check_flash_watch.py itself")
class FlashWatchTests(unittest.TestCase):
    def test_no_silent_disk_and_no_wrong_half(self):
        self.assertEqual(check_flash_watch.main(), 0)


if __name__ == "__main__":
    unittest.main()
