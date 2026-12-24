#!/usr/bin/env python3
"""Run the Windows flash watcher on invented disks: no silent disk, no wrong half.

Two rules hold for every case below, whatever else the case expects:
  * a connected bootloader disk without a drive is named in the output;
  * a file is written only to a half whose serial, drive label and file name agree.
Each rule has controls: copies of the script with the rule broken, which must fail.
No real disk is read or changed. See scripts/fixtures/flash_watch_harness.ps1.
"""
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/flash_watch.ps1"
HARNESS = REPO / "scripts/fixtures/flash_watch_harness.ps1"
SERIALS = {"TEST-LEFT": "LEFT", "TEST-RIGHT": "RIGHT"}
LABELS = {"LEFT": "GLV80LHBOOT", "RIGHT": "GLV80RHBOOT"}
LEFT_FILE, RIGHT_FILE = "raw_hid_adapter-glove80_lh-zmk.uf2", "glove80_rh-zmk.uf2"
FILES = {"LEFT": {"Name": LEFT_FILE, "Hash": "a" * 64}, "RIGHT": {"Name": RIGHT_FILE, "Hash": "b" * 64}}
SWAPPED = {"LEFT": FILES["RIGHT"], "RIGHT": FILES["LEFT"]}
COMBINED = {half: {"Name": "glove80.uf2", "Hash": "c" * 64} for half in FILES}
BOTH_IN_ONE = {half: {"Name": "glove80_lh-glove80_rh.uf2", "Hash": "c" * 64} for half in FILES}


def disk(serial, label, number=7, **changes):
    drives = [{"Root": f"{'XYZ'[number % 3]}:\\", "Label": label}] if label is not None else []
    return {"Number": number, "Serial": serial, "Bus": "USB", "Size": 33_000_000, "Offline": False,
            "ReadOnly": False, "Drives": drives} | changes


LEFT, RIGHT = disk("TEST-LEFT", LABELS["LEFT"]), disk("TEST-RIGHT", LABELS["RIGHT"], 8)
HIDDEN = disk("TEST-RIGHT", None, 8, Offline=True, ReadOnly=True)


def watch(timeline, *, files=FILES, writes=(), said=(), unsaid=(), onlined=(), complete=False, **extra):
    return {"kind": "watch", "timeline": timeline, "serials": SERIALS, "files": files, **extra,
            "expect": {"writes": list(writes), "said": list(said), "unsaid": list(unsaid),
                       "onlined": list(onlined), "complete": complete}}


# Each poll of the watcher takes the next snapshot; one flash takes three (seen, seen again, gone).
def cases():
    flash_right, flash_left = [[RIGHT], [RIGHT], []], [[LEFT], [LEFT], []]
    found = {
        "both halves in turn": watch([[], *flash_right, [], *flash_left], writes=[RIGHT_FILE, LEFT_FILE],
                                     said=["FLASHED RIGHT", "FLASHED LEFT", "COMPLETE"], complete=True),
        "neither connected": watch([[], [], []], said=["TIMEOUT flashed so far: none"]),
        "both connected": watch([[LEFT, RIGHT]] * 4, said=["REFUSED 2 bootloader disks"]),
        "second half without a drive": watch([[LEFT, HIDDEN]] * 3, said=["NODRIVE disk 8", "REFUSED 2"]),
        "offline disk comes online": watch([[HIDDEN], *flash_right], writes=[RIGHT_FILE], onlined=["TEST-RIGHT"],
                                           said=["NODRIVE disk 8", "ONLINE", "FLASHED RIGHT"]),
        "offline disk stays offline": watch([[HIDDEN]] * 4, onlined=["TEST-RIGHT"], onlineProblem="denied",
                                            said=["problems: denied", "still has no writable drive"]),
        "online disk without a drive": watch([[disk("TEST-RIGHT", None, 8)]] * 3, onlined=["TEST-RIGHT"],
                                             said=["NODRIVE disk 8", "still has no writable drive"]),
        "unknown disk without a drive": watch([[disk("OTHER", None)]] * 3,
                                              said=["NODRIVE disk 7 .unknown half", "not one of the two known"]),
        "serial missing": watch([[disk("", LABELS["LEFT"])]] * 3, said=["not one of the two known"]),
        "copy cut off by the cable": watch(flash_right, writes=[RIGHT_FILE], copyErrors=["device gone"],
                                           said=["UNSURE RIGHT", "TIMEOUT flashed so far: none"], unsaid=["FLASHED"]),
        "cut-off copy tried again": watch([*flash_right, [], *flash_right], writes=[RIGHT_FILE] * 2,
                                          copyErrors=["device gone", None], said=["UNSURE RIGHT", "FLASHED RIGHT"]),
        "drive stays after the copy": watch([[RIGHT]] * 70, writes=[RIGHT_FILE], unsaid=["FLASHED"],
                                            said=["FAILED RIGHT", "already had one copy"]),
        "half returns after its flash": watch([*flash_right, *flash_right], writes=[RIGHT_FILE],
                                              said=["NOTE RIGHT is back"]),
        "cable moved during the pause": watch([[RIGHT], [disk("TEST-LEFT", LABELS["LEFT"], 8)], []]),
        "disks cannot be read": watch(["no answer", *flash_right], writes=[RIGHT_FILE],
                                      said=["ERROR cannot read the disks: no answer"]),
        "files swapped": watch([[RIGHT]] * 3, files=SWAPPED, said=["REFUSED file .* is not for the RIGHT half"]),
        "combined file": watch([[LEFT]] * 3, files=COMBINED, said=["is not for the LEFT half"]),
        "file named for both": watch([[LEFT]] * 3, files=BOTH_IN_ONE, said=["is not for the LEFT half"]),
        "label of the other half": watch([[disk("TEST-LEFT", LABELS["RIGHT"])]] * 3, said=["says LEFT but the drive"]),
        "two drives": watch([[LEFT | {"Drives": LEFT["Drives"] * 2}]] * 3, said=["has 2 drives"]),
        "not a USB disk": watch([[LEFT | {"Bus": "SATA"}]] * 3, said=["not a small USB disk"]),
        "large disk": watch([[LEFT | {"Size": 64 * 1024**2}]] * 3, said=["not a small USB disk"]),
    }
    # Every single disk that differs in serial, label, state or files. Only a full match writes.
    for serial, label, offline, files in itertools.product(
            ["TEST-LEFT", "TEST-RIGHT", "OTHER"], [*LABELS.values(), "OTHER", None], [False, True], [FILES, SWAPPED]):
        one = disk(serial, label, Offline=offline, ReadOnly=offline)
        half = SERIALS.get(serial)
        fits = half and label == LABELS[half] and not offline and files is FILES
        found[f"grid {serial} {label} offline={offline} swapped={files is SWAPPED}"] = watch(
            [[one], [one], []], files=files, writes=[files[half]["Name"]] if fits else [],
            onlined=[serial] if half and (offline or label is None) else [])
    sums = [f"{'a' * 64}  {LEFT_FILE}", f"{'b' * 64}  {RIGHT_FILE}"]
    found |= {
        "checksum list": {"kind": "files", "lines": sums, "expect": {"LEFT": LEFT_FILE, "RIGHT": RIGHT_FILE}},
        "checksum list without the left file": {"kind": "files", "lines": sums[1:], "expect": "one file for the LEFT"},
        "two right files": {"kind": "files", "lines": [*sums, f"{'c' * 64}  old-glove80_rh.uf2"],
                            "expect": "one file for the RIGHT"},
        "path in the checksum list": {"kind": "files", "lines": [sums[0], f"{'b' * 64}  ../{RIGHT_FILE}"],
                                      "expect": "one file for the RIGHT"},
        "serials": {"kind": "serials", "left": " TEST-LEFT ", "right": "TEST-RIGHT", "expect": SERIALS},
        "one serial": {"kind": "serials", "left": "TEST-LEFT", "right": "", "expect": "both the LEFT and the RIGHT"},
        "same serial twice": {"kind": "serials", "left": "SAME", "right": "SAME", "expect": "same serial number"},
    }
    return found


def rule_breaks(case, result):
    """The two rules, checked against what the case fed in rather than what it expected."""
    problems = []
    said = "\n".join(result["said"])
    # The last snapshot repeats, so every snapshot before the end was seen by the loop or its copy wait.
    first = next((snap for snap in case["timeline"] if snap), [])
    for item in first if isinstance(first, list) else []:
        if not item["Drives"] and not re.search(rf"NODRIVE disk {item['Number']} ", said):
            problems.append(f"UNREPORTED disk {item['Number']} without a drive")
    shown = [item for snap in case["timeline"] if isinstance(snap, list) for item in snap]
    for write in result["writes"]:
        targets = {(SERIALS.get(d["Serial"]), v["Label"])
                   for d in shown for v in d["Drives"] if v["Root"] == write["root"]}
        half = {LEFT_FILE: "LEFT", RIGHT_FILE: "RIGHT"}.get(write["file"])
        if targets != {(half, LABELS.get(half))}:
            problems.append(f"WRONG HALF {write['file']} went to {sorted(map(str, targets))}")
    return problems


def problems_in(case, result):
    expect, problems = case["expect"], []
    if case["kind"] != "watch":
        got = result.get("error") or result.get("files") or result.get("serials")
        good = expect in got if isinstance(expect, str) and isinstance(got, str) else got == expect
        return [] if good else [f"expected {expect}, got {got}"]
    said = "\n".join(result["said"])
    for field, got in (("writes", [w["file"] for w in result["writes"]]), ("onlined", result["onlined"]),
                       ("complete", result["complete"])):
        if got != expect[field]:
            problems.append(f"{field}: expected {expect[field]}, got {got}")
    problems += [f"not said: {text}" for text in expect["said"] if not re.search(text, said)]
    problems += [f"must not be said: {text}" for text in expect["unsaid"] if re.search(text, said)]
    return problems + rule_breaks(case, result)


def run(pwsh, scripts, todo):
    """The problems of every case, for each script. One PowerShell process runs them all."""
    request = json.dumps({"scripts": [str(script) for script in scripts], "cases": list(todo.values())})
    out = subprocess.run([pwsh, "-NoProfile", "-NonInteractive", "-File", str(HARNESS)], input=request,
                         capture_output=True, text=True, encoding="utf-8", timeout=120)
    if out.returncode:
        raise RuntimeError(f"harness failed: {out.stderr or out.stdout}")
    per_script = json.loads(out.stdout)
    if [len(results) for results in per_script] != [len(todo)] * len(scripts):
        raise RuntimeError(f"{len(scripts)} scripts with {len(todo)} cases each gave other results")
    return [{name: found for (name, case), result in zip(todo.items(), results, strict=True)
             if (found := problems_in(case, result))} for results in per_script]


# Name, text to break, replacement, and the words the check must then report.
CONTROLS = [
    ("a disk without a drive is not reported", "if (@($d.Drives).Count -eq 0) {", "if ($false) {", "UNREPORTED disk"),
    ("only offline disks are reported", "if (@($d.Drives).Count -eq 0) {",
     "if (@($d.Drives).Count -eq 0 -and $d.Offline) {", "UNREPORTED disk"),
    ("only known disks are reported", "if (@($d.Drives).Count -eq 0) {",
     'if (@($d.Drives).Count -eq 0 -and $Serials["$($d.Serial)"]) {', "UNREPORTED disk"),
    ("the drive label is not compared", "if ($drives[0].Label -ne $Halves[$half].Label) {", "if ($false) {",
     "WRONG HALF"),
    ("the file name is not compared", "if (-not (Test-HalfFile $half $Files[$half].Name)) {", "if ($false) {",
     "WRONG HALF"),
    ("an unknown serial counts as the right half", '$half = $Serials["$($disk.Serial)"]',
     '$half = $Serials["$($disk.Serial)"] ?? \'RIGHT\'', "WRONG HALF"),
    ("the disk is not looked at again before the copy", "-or $again.Half -ne $now.Half", "",
     "WRONG HALF"),
    ("two connected halves are accepted", "if ($Disks.Count -gt 1) {", "if ($false) {", "both connected"),
    ("a broken copy counts as flashed", "$CopyError ? 'UNSURE' : 'FLASHED'", "'FLASHED'", "copy cut off"),
]


def copy_cases(folder):
    """The real copy function, between ordinary folders."""
    source = folder / RIGHT_FILE
    source.write_bytes(b"invented firmware")
    good = hashlib.sha256(source.read_bytes()).hexdigest()
    found = {}
    for name, digest, expect in (("good", good, None), ("bad", "0" * 64, "nothing was copied")):
        (folder / name).mkdir()
        found[f"copy with a {name} checksum"] = {"kind": "copy", "source": str(source), "root": str(folder / name),
                                                 "hash": digest, "expect": expect}
    return found


def check_repository():
    """The repository is public: serial numbers stay in the ignored local file."""
    files = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, text=True).splitlines()
    failed = {}
    if ".flash-serials.json" in files or subprocess.run(
            ["git", "check-ignore", "-q", ".flash-serials.json"], cwd=REPO, check=False).returncode:
        failed[".flash-serials.json"] = ["Git must ignore it"]
    for name in files:
        path = REPO / name
        if path.is_file() and re.search(rb"GLV80-[0-9A-Fa-f]{8,}", path.read_bytes()):
            failed[name] = ["holds a keyboard serial number"]
    return failed


def main():
    failed = check_repository()
    pwsh = shutil.which("pwsh")
    if not pwsh and (os.name == "nt" or os.environ.get("CI")):
        failed["pwsh"] = ["PowerShell 7 is needed to run this check"]
    if failed or not pwsh:
        report(failed)
        print("SKIPPED: no PowerShell 7 here; CI runs the watcher cases")
        return 0
    text = SCRIPT.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        scripts = [SCRIPT]
        for number, (control, old, new, _) in enumerate(CONTROLS):
            if text.count(old) != 1:
                report({control: [f"control is out of date, expected once in the script: {old}"]})
            scripts.append(folder / f"broken{number}.ps1")
            scripts[-1].write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        todo = cases() | copy_cases(folder)
        real, *broken = run(pwsh, scripts, todo)
        report(real)
        if [path.name for path in folder.glob("*/*")] != [RIGHT_FILE] or (
                (folder / "good" / RIGHT_FILE).read_bytes() != b"invented firmware"):
            report({"copy result": ["only the good copy may exist, with the same bytes"]})
        for (control, _, _, word), found in zip(CONTROLS, broken, strict=True):
            if word not in json.dumps(found):
                report({control: [f"this break must be caught as '{word}', got {found or 'nothing'}"]})
    print(f"ok: {len(todo)} flash watcher cases; {len(CONTROLS)} deliberate breaks all caught")
    return 0


def report(failed):
    if failed:
        for name, problems in failed.items():
            print(f"FAIL {name}: {'; '.join(problems)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    sys.exit(main())
