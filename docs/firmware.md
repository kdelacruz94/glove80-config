# Firmware builds, pins and provenance

CI builds both halves for every pull request and every push to `main`. A `main` build is
also published as a permanent [release](https://github.com/kdelacruz94/glove80-config/releases)
named `fw-<run number>`. The keymap and layout checks run before the builds.

## What is pinned

| Input | Pin | Where |
|---|---|---|
| MoErgo ZMK | `ce69e85f585c724142aae37ddf8a7e019ff19e93` | `config/west.yml`, `zmk` |
| Raw HID (ovandongen fork) | `35d3b77f2022f774d856450e2951b094a831fb38` | `config/west.yml`, `zmk-raw-hid` |
| HID visualizer | `6a28994f93aac00d32200ed975ec441736e7d98f` | `config/west.yml`, `zmk-hid-viz` |
| Zephyr | `dacab4875df72109b96cc8977547a0dc04875bcd` | `config/west.yml`, `zephyr` |
| Compiler image | by `sha256` digest | `.github/workflows/build.yml`, `BUILD_IMAGE` |
| GitHub actions | by full commit SHA | `.github/workflows/build.yml` |

The `zephyr` entry repeats MoErgo's imports and exclusions, because top-level definitions
take precedence under
[West's import rules](https://docs.zephyrproject.org/latest/develop/west/manifest.html#manifest-import-details).
CI rejects a floating revision anywhere in the resolved sources, and any checkout that
differs from its pin. GitHub's Ubuntu runner and artifact service are not pinned.

The graph was first proven in
[run 37090566575](https://github.com/kdelacruz94/glove80-config/actions/runs/37090566575).
Two builds of the same files, commits `141c345` and `6929dcb`
([38645294885](https://github.com/kdelacruz94/glove80-config/actions/runs/38645294885),
[38643864962](https://github.com/kdelacruz94/glove80-config/actions/runs/38643864962))
gave byte-identical UF2 files, so the build is reproducible.

### Upgrade a pin

1. Change the revision in `config/west.yml` on its own branch, and copy any change in
   MoErgo's `app/west.yml` imports into the `zephyr` entry.
2. If the build stops at "Compare the replayed hold-tap source", ZMK changed its
   hold-tap code. Review the difference, replace `scripts/fixtures/behavior_hold_tap.c`,
   and rerun `check_home_row_shift.py`.
3. Read [Everforest RGB](#everforest-rgb-firmware-decision) before changing RGB flags.
4. Flash both halves from the pull request's artifact and test by hand before merging.

## What a build contains

| File | Purpose |
|---|---|
| `raw_hid_adapter-glove80_lh-zmk.uf2` | Left half (central), with the visualizer's Raw HID endpoint |
| `glove80_rh-zmk.uf2` | Right half (peripheral) |
| `SHA256SUMS` | Checksums of both UF2 files |
| `provenance-<board>.json` | Config commit, run, workflow, actions, compiler image, tool versions and checksums |
| `west-frozen-<board>.yml` | Exact source revisions used |
| `west-resolved-<board>.yml` | The same plus pinned optional projects West skipped |

Before publishing, CI requires every provenance field and checks that both halves came
from the same commit, sources and tools. To repeat that check on a downloaded set, run
`python3 scripts/firmware_provenance.py verify <folder>` with only one build in the folder. To confirm which commit a file
came from, compare `config_sha` in both provenance files with the release's commit.

## Two traps worth remembering

**Build from MoErgo's fork, not upstream ZMK.** The `glove80_lh` / `glove80_rh`
boards exist only in `moergo-sc/zmk`. The build commands must retain MoErgo's compatible
workflow path: `zmkfirmware/zmk@main` has moved to Zephyr 4.1 hardware-model-v2 and dies
with `KeyError: 'qualifiers'` on these boards, after compiling most of the tree.
MoErgo's own template repo still points at zmkfirmware and is stale for this reason;
the config that actually builds green is
[ovandongen/glove80-zmk-config-west](https://github.com/ovandongen/glove80-zmk-config-west).

**`&kp` shift is `LSHFT`/`RSHFT`.** `LSFT`/`RSFT` are modifier-application tokens,
valid only inside compound bindings like `&mt RSFT X` or `LS(...)`. A standalone
`&kp RSFT` fails editor validation. When writing new bindings, copy keycode tokens
from existing valid ones in this file rather than guessing.

## Everforest RGB firmware decision

The retained Everforest layer/modifier color block is **not active** on the pinned
MoErgo firmware, [ce69e85f585c724142aae37ddf8a7e019ff19e93](https://github.com/moergo-sc/zmk/tree/ce69e85f585c724142aae37ddf8a7e019ff19e93/app).
It lacks `rgb_colors.h`, the `zmk,underglow-layer` binding and per-key driver.
Ordinary underglow support does not implement these layer/modifier colors.
The keymap and editor export now warn during preprocessing rather than silently
omitting the block. CI's `scripts/check_rgb_build.py` checks each half's actual
`zephyr.dts` and `.config`, emits a warning and job summary for missing firmware
support, and rejects supported firmware that omits the node or disables its driver.
A source-level RGB presence check must distinguish this explicit deferral from
effective support; an unpreprocessed block does not prove it reached firmware.

Firmware candidates inspected on 2026-10-13 against both pinned HID modules:

| Revision | Source evidence and result |
|---|---|
| Current MoErgo pin `ce69e85f585c724142aae37ddf8a7e019ff19e93` | Known green for both HID modules; lacks per-key RGB implementation. |
| [PR36 head in darknao/zmk, `db2ba9fcd3dec4c7afcf171f123585a9f8292595`](https://github.com/darknao/zmk/tree/db2ba9fcd3dec4c7afcf171f123585a9f8292595/app) | Has the header, binding and driver; relevant ZMK HID/event APIs and imported West manifest match the current pin. Candidate for both HID modules by source inspection; a full two-half build with this config is still unproven. |
| [Historical MoErgo `aca523dfce9b6447ffd19d833b791d44f1f286de`](https://github.com/moergo-sc/zmk/tree/aca523dfce9b6447ffd19d833b791d44f1f286de/app) | The old keymap citation supplies legacy palette values, not the required per-key header/driver. |
| [Superseded PR30](https://github.com/moergo-sc/zmk/pull/30) | Uses an older raw-array RGB format incompatible with this block's `&ug` bindings; lacks the BLE active-profile API required by the pinned Raw HID module. |

[PR36 remains experimental and unmerged](https://github.com/moergo-sc/zmk/pull/36).
Its candidate preserves the HID APIs but lacks the current pin's input workqueue
fixes and changes split transport. Source inspection is not a hardware or build
compatibility claim. No revision or RGB flag has been changed.

**Decision: defer Everforest per-key RGB and keep the current known-green
firmware.** A trial of the PR36 candidate with both HID modules or a forward port
onto current firmware are separate follow-ups requiring approval and validation.
An approved RGB implementation must produce `underglow-layer` in each generated
devicetree and enable both `CONFIG_ZMK_RGB_UNDERGLOW` and
`CONFIG_EXPERIMENTAL_RGB_LAYER`. Preserve both boards' brightness safety ceiling
of **80**, step/minimum **4**, and initial brightness **16**; do not raise the
ceiling to compensate for palette changes. RGB colors, layer/modifier indicators,
brightness, split synchronization and battery behavior still require a hand test
after flashing both matching UF2s.
