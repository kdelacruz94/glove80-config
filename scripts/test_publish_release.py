"""Exercise the release script against a stand-in `gh`."""
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "publish_release.sh"
COMMIT = "a" * 40


@unittest.skipUnless(shutil.which("bash") and shutil.which("sha256sum"), "needs bash and sha256sum")
class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / "firmware"
        self.bundle.mkdir()
        (self.bundle / "left.uf2").write_bytes(b"left")
        (self.bundle / "SHA256SUMS").write_text(
            f"{hashlib.sha256(b'left').hexdigest()}  left.uf2\n", encoding="utf-8", newline="\n")
        self.log = self.root / "log"

    def publish(self, draft=None):
        """Run the script; `draft` is what `gh release view` answers, None for no release."""
        gh = self.root / "gh"
        answer = "exit 1" if draft is None else f"echo {draft}"
        gh.write_text(f'#!/bin/sh\necho "$@" >> "{self.log.as_posix()}"\nif [ "$2" = view ]; then {answer}; fi\n',
                      encoding="utf-8", newline="\n")
        gh.chmod(0o755)
        # No login, so a real `gh` could never publish if the stand-in were missed.
        env = dict(os.environ, PATH=f"{self.root}{os.pathsep}{os.environ['PATH']}",
                   GH_TOKEN="stand-in", GH_CONFIG_DIR=str(self.root / "no-login"))
        shell = [shutil.which("bash")] if os.name == "nt" else []  # Windows cannot start a .sh file itself
        return subprocess.run([*shell, SCRIPT.as_posix(), self.bundle.as_posix(), "fw-7", COMMIT], env=env,
                              cwd=SCRIPT.parents[1], capture_output=True)

    def test_publishes_every_file_at_the_built_commit(self):
        self.assertEqual(self.publish().returncode, 0)
        create = self.log.read_text(encoding="utf-8").splitlines()[-1]
        self.assertTrue(create.startswith("release create fw-7 "))
        self.assertIn(f"--target {COMMIT}", create)
        for name in ("left.uf2", "SHA256SUMS"):
            self.assertIn((self.bundle / name).as_posix(), create)
        self.assertIn("layout/V52-Everforest-QWERTY.json", create)

    def test_existing_release_is_never_replaced(self):
        self.assertEqual(self.publish(draft="false").returncode, 0)
        self.assertNotIn("create", self.log.read_text(encoding="utf-8"))

    def test_unfinished_draft_is_replaced(self):
        self.assertEqual(self.publish(draft="true").returncode, 0)
        calls = [line.split()[1] for line in self.log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(calls, ["view", "delete", "create"])

    def test_damaged_firmware_is_not_published(self):
        (self.bundle / "left.uf2").write_bytes(b"damaged")
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
