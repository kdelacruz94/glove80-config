"""Exercise bundle integrity and source pin enforcement without building firmware."""
import copy
import json
import os
import subprocess
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import unittest

import firmware_provenance as provenance


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.bundle = Path(self.temp.name)
        for board, (shield, filename) in provenance.EXPECTED.items():
            (self.bundle / filename).write_bytes(board.encode())
            manifest = f"west-frozen-{board}.yml"
            (self.bundle / manifest).write_text("same pinned source graph\n")
            (self.bundle / f"west-resolved-{board}.yml").write_text("all pins\n")
            data = dict(board=board, shield=shield, firmware=filename, manifest=manifest,
                        source_graph_sha256=provenance.digest(self.bundle / manifest),
                        resolved_graph_sha256=provenance.digest(self.bundle / f"west-resolved-{board}.yml"),
                        firmware_sha256=provenance.digest(self.bundle / filename),
                        config_sha="a" * 40, container="image@sha256:" + "b" * 64,
                        schema_version=1, repository="owner/config", workflow_ref="ref", workflow_sha="c" * 40,
                        workflow_file_sha256="d" * 64, actions=["actions/checkout@" + "e" * 40],
                        run_id="1", run_attempt="1", run_url="https://example.invalid/1", tools={"west": "1"})
            (self.bundle / f"provenance-{board}.json").write_text(json.dumps(data))

    def test_complete_bundle_writes_verifiable_checksums(self):
        provenance.verify(self.bundle)
        lines = (self.bundle / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(lines), 2)
        for line in lines:
            checksum, filename = line.split()
            self.assertEqual(checksum, provenance.digest(self.bundle / filename))

    def test_existing_checksums_are_checked_not_replaced(self):
        provenance.verify(self.bundle)
        provenance.verify(self.bundle)
        (self.bundle / "SHA256SUMS").write_text("damaged", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SHA256SUMS does not match"):
            provenance.verify(self.bundle)

    def test_missing_half_or_metadata_is_fatal(self):
        for filename in ["glove80_rh-zmk.uf2", "provenance-glove80_lh.json"]:
            with self.subTest(filename=filename):
                path = self.bundle / filename
                content = path.read_bytes()
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    provenance.verify(self.bundle)
                path.write_bytes(content)

    def test_rejects_each_mismatched_half_identity_field(self):
        # Keep the firmware and hashes valid. Only one metadata field is wrong.
        checksums = self.bundle / "SHA256SUMS"
        left = "glove80_lh"
        right = "glove80_rh"
        for board, other in ((left, right), (right, left)):
            path = self.bundle / f"provenance-{board}.json"
            original = json.loads(path.read_text())
            peer = json.loads((self.bundle / f"provenance-{other}.json").read_text())
            for field in ("board", "shield", "firmware"):
                with self.subTest(board=board, field=field):
                    checksums.unlink(missing_ok=True)
                    self.assertNotEqual(original[field], peer[field])
                    path.write_text(json.dumps({**original, field: peer[field]}))
                    with self.assertRaisesRegex(ValueError, f"incorrect half identity: {board}"):
                        provenance.verify(self.bundle)
                    self.assertFalse(checksums.exists())
            path.write_text(json.dumps(original))

    def test_modified_firmware_or_manifest_is_fatal(self):
        for filename in ["glove80_rh-zmk.uf2", "west-frozen-glove80_lh.yml",
                         "west-resolved-glove80_rh.yml"]:
            with self.subTest(filename=filename):
                path = self.bundle / filename
                content = path.read_bytes()
                path.write_bytes(b"different")
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    provenance.verify(self.bundle)
                path.write_bytes(content)

    def test_different_dependencies_or_build_environment_is_fatal(self):
        path = self.bundle / "provenance-glove80_rh.json"
        original = json.loads(path.read_text())
        for field in ["container", "config_sha", "source_graph_sha256"]:
            with self.subTest(field=field):
                data = copy.deepcopy(original)
                data[field] = "different"
                if field == "source_graph_sha256":
                    manifest = self.bundle / data["manifest"]
                    manifest.write_text("different pinned graph\n")
                    data[field] = provenance.digest(manifest)
                path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "halves disagree"):
                    provenance.verify(self.bundle)


    def test_field_missing_or_empty_in_both_halves_is_fatal(self):
        """Two equally incomplete halves agree with each other, so agreement alone is not proof."""
        paths = [self.bundle / f"provenance-{board}.json" for board in provenance.EXPECTED]
        originals = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        for field in sorted(provenance.IDENTITY):
            for change in (lambda data, f=field: data.pop(f), lambda data, f=field: data.update({f: ""})):
                with self.subTest(field=field):
                    for path, original in zip(paths, originals, strict=True):
                        data = dict(original)
                        change(data)
                        path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, field):
                        provenance.verify(self.bundle)
                    self.assertFalse((self.bundle / "SHA256SUMS").exists())

    def test_record_packages_actual_uf2_and_required_provenance(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("record integration requires the build image's PyYAML")
        workflow_src = Path(__file__).resolve().parents[1] / ".github/workflows/build.yml"
        repo = self.bundle / "repo"
        (repo / ".github/workflows").mkdir(parents=True)
        (repo / ".github/workflows/build.yml").write_bytes(workflow_src.read_bytes())
        git_env = dict(
            os.environ,
            GIT_AUTHOR_NAME="Fixture",
            GIT_AUTHOR_EMAIL="fixture@example.invalid",
            GIT_COMMITTER_NAME="Fixture",
            GIT_COMMITTER_EMAIL="fixture@example.invalid",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
        )
        subprocess.run(["git", "-C", str(repo), "init", "-q"], env=git_env, check=True)
        subprocess.run(["git", "-C", str(repo), "add", ".github/workflows/build.yml"], env=git_env, check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "fixture"], env=git_env, check=True)
        image = yaml.safe_load((repo / ".github/workflows/build.yml").read_text())["env"]["BUILD_IMAGE"]
        build = self.bundle / "build"
        (build / "zephyr").mkdir(parents=True)
        (build / "sdk").mkdir()
        (build / "sdk/sdk_version").write_text("0.16.9")
        (build / "CMakeCache.txt").write_text(
            f"ZEPHYR_SDK_INSTALL_DIR:PATH={build / 'sdk'}\n")
        compiler_info = build / "CMakeFiles/3.31.1/CMakeCCompiler.cmake"
        compiler_info.parent.mkdir(parents=True)
        compiler_info.write_text('set(CMAKE_C_COMPILER "/compiler")\n')
        for kind in ["frozen", "resolved"]:
            (build / f"west-{kind}-glove80_lh.yml").write_text("source graph")
        env = dict(BOARD="glove80_lh", BUILD_SHIELD="raw_hid_adapter", BUILD_IMAGE=image,
                   GITHUB_WORKSPACE=str(repo), GITHUB_REPOSITORY="owner/config",
                   GITHUB_WORKFLOW_REF="owner/config/.github/workflows/build.yml@ref",
                   GITHUB_WORKFLOW_SHA="a" * 40, GITHUB_RUN_ID="123",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SERVER_URL="https://github.com",
                   GIT_TEST_ASSUME_DIFFERENT_OWNER="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1")
        run_command = provenance.command
        def command(*args):
            return run_command(*args) if args[0] == "git" else "tool identity"
        with patch.dict("os.environ", env), patch.object(provenance, "command", side_effect=command):
            with self.assertRaises(FileNotFoundError):
                provenance.record(build)
            (build / "artifacts").rmdir()
            (build / "zephyr/zmk.uf2").write_bytes(b"actual firmware")
            provenance.record(build)
        metadata = json.loads((build / "artifacts/provenance-glove80_lh.json").read_text())
        self.assertEqual(metadata["tools"]["zephyr_sdk"], "0.16.9")
        self.assertEqual(metadata["container"], image)
        self.assertEqual(metadata["firmware_sha256"], provenance.digest(build / "zephyr/zmk.uf2"))
        self.assertTrue(metadata["actions"])
        self.assertEqual(set(metadata), provenance.IDENTITY | provenance.PER_HALF)


    def test_right_build_does_not_export_empty_shield(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("workflow regression requires PyYAML")
        repo = Path(__file__).resolve().parents[1]
        job = yaml.safe_load((repo / ".github/workflows/build.yml").read_text())["jobs"]["build"]
        step = next(s for s in job["steps"] if s.get("name") == "West Build")
        # Exercise the actual workflow shell with its evaluated right-half env.
        env = dict(os.environ, BOARD="glove80_rh", base_dir="/sources",
                   build_dir="/build", GITHUB_WORKSPACE=str(repo))
        env.pop("SHIELD", None)
        for key in job["env"]:
            if "SHIELD" in key:
                env[key] = ""
        stub = self.bundle / "west"
        stub.write_text('#!/bin/sh\n[ "${SHIELD+x}" != x ] && [ "$#" -eq 10 ]\n')
        stub.chmod(0o755)
        env["PATH"] = str(self.bundle) + os.pathsep + env["PATH"]
        result = subprocess.run(["bash", "-e", "-c", step["run"]], env=env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode())


class SourceTests(unittest.TestCase):
    def test_build_events_and_superseded_run_cancellation(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("workflow regression requires PyYAML")
        repo = Path(__file__).resolve().parents[1]
        # BaseLoader preserves GitHub's `on` key instead of YAML 1.1 boolean coercion.
        workflow = yaml.load((repo / ".github/workflows/build.yml").read_text(),
                             Loader=yaml.BaseLoader)
        self.assertEqual(workflow["on"], {
            "push": {"branches": ["main"]},
            "pull_request": "", "workflow_dispatch": "",
        })
        self.assertEqual(workflow["concurrency"], {
            "group": "${{ github.workflow }}-${{ github.event_name }}-"
                     "${{ github.event.pull_request.number || github.run_id }}",
            "cancel-in-progress": "${{ github.event_name == 'pull_request' }}",
        })

    def test_jobs_are_bounded_pinned_and_read_only_except_the_release(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("workflow regression requires PyYAML")
        workflow = yaml.safe_load((Path(__file__).resolve().parents[1] / ".github/workflows/build.yml")
                                  .read_text(encoding="utf-8"))
        jobs = workflow["jobs"]
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual({name for name, job in jobs.items() if "permissions" in job}, {"release"})
        self.assertEqual(jobs["release"]["if"], "github.event_name == 'push' && github.ref == 'refs/heads/main'")
        self.assertEqual(jobs["release"]["needs"], "bundle")
        for name, job in jobs.items():
            with self.subTest(job=name):
                self.assertLessEqual(job["timeout-minutes"], 45)
                for step in job["steps"]:
                    if "uses" in step:
                        self.assertRegex(step["uses"], r"@[0-9a-f]{40}$")

    def test_source_validation_and_active_freeze(self):
        active = SimpleNamespace(name="zmk", revision="a" * 40, abspath="zmk")
        optional = SimpleNamespace(name="unused", revision="b" * 40, abspath="unused")
        manifest = SimpleNamespace(projects=[None, active, optional],
                                   is_active=lambda p: p is active,
                                   as_yaml=lambda: "full resolved graph")
        factory = SimpleNamespace(from_topdir=lambda: manifest)
        module = SimpleNamespace(Manifest=factory)
        with tempfile.TemporaryDirectory() as temp, \
             patch.dict("sys.modules", {"west.manifest": module}), \
             patch.dict("os.environ", {"BOARD": "glove80_lh"}), \
             patch.object(provenance, "command") as command:
            command.side_effect = [active.revision, "active frozen graph"]
            out = Path(temp)
            provenance.sources(out)
            self.assertEqual((out / "west-frozen-glove80_lh.yml").read_text(),
                             "active frozen graph\n")
            self.assertEqual((out / "west-resolved-glove80_lh.yml").read_text(),
                             "full resolved graph")
            command.assert_any_call("west", "manifest", "--freeze", "--active-only")
            command.side_effect = None
            command.return_value = "c" * 40
            with self.assertRaisesRegex(ValueError, "checkout differs"):
                provenance.sources(out)
            for project in [active, optional]:
                old = project.revision
                project.revision = "main"
                command.return_value = active.revision
                with self.assertRaisesRegex(ValueError, "floating source"):
                    provenance.sources(out)
                project.revision = old


if __name__ == "__main__":
    unittest.main()
