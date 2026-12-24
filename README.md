# Glove80: V52 Everforest QWERTY

ZMK firmware config for a MoErgo Glove80, based on the **Glorious Engrammer v52** layout
([sunaku/glove80-keymaps](https://github.com/sunaku/glove80-keymaps)). Keeping it here
makes the layout diffable and lets the firmware carry things the Layout Editor cannot.

| | |
|---|---|
| Layers | 29 |
| Base | QWERTY (alternate alphabets, macOS, World, emoji all removed) |
| Colors | Everforest Dark Hard palette; per-key RGB unsupported by current firmware |
| Editor UUID | `15da8b74-bc9e-47fe-8334-34ea6d2318dc` |

**Guides:** [keys and host shortcuts](docs/keys.md) ·
[Bitwig Studio](docs/bitwig.md) · [home-row Shift timing](docs/home-row-shift.md) ·
[firmware builds and pins](docs/firmware.md) · [on-screen visualizer](docs/visualizer.md)

## Get firmware and flash it

1. Open [Releases](https://github.com/kdelacruz94/glove80-config/releases) and pick the
   highest `fw-` number. Every build of `main` is kept there, so older ones are your rollback.
2. Download both `.uf2` files and `SHA256SUMS` into an empty folder, then check them.
   On Linux: `sha256sum -c --ignore-missing SHA256SUMS`. In Windows PowerShell:

   ```powershell
   Get-Content SHA256SUMS | ForEach-Object {
       $hash, $file = $_ -split '\s+', 2
       if ((Get-FileHash -Algorithm SHA256 $file).Hash -ne $hash) { throw "Checksum mismatch: $file" }
   }
   ```

3. Flash the **right** half with `glove80_rh-zmk.uf2`: plug USB into it, hold Magic and tap
   position 45 (right C6R4). A drive named `GLV80RHBOOT` appears; copy the file onto it.
4. Flash the **left** half with `raw_hid_adapter-glove80_lh-zmk.uf2`: move the USB cable,
   hold Magic and tap position 34 (left C6R4). The drive is `GLV80LHBOOT`. The files
   differ: never copy one to both halves.
5. Load the release's layout JSON in the [visualizer](docs/visualizer.md).

If a drive does not appear, look at the red light by that half's power switch.

**Not pulsing slowly:** the half is not in its bootloader. Switch it off, hold its two keys
below, and switch it on. This works even with broken firmware
([MoErgo's guide](https://docs.moergo.com/glove80-user-guide/customizing-key-layout/)).

<!-- key-table: QWERTY -->
| Position | Key | Sends | Hold for |
|---|---|---|---|
| 64 | Left C6R6 | `&magic LAYER_Magic 0` | Left half |
| 25 | Left C3R3 | E | Left half |
| 79 | Right C6R6 | `&magic LAYER_Magic 0` | Right half |
| 30 | Right C3R3 | I | Right half |

**Pulsing slowly, but no drive on Windows:** the keys worked, and Windows may be keeping the
disk offline. That happens when `(Get-StorageSetting).NewDiskPolicy` is `OfflineAll`. Bring
only the keyboard's disk online, in PowerShell as administrator:

```powershell
$disk = Get-Disk | Where-Object Model -match 'nRF UF2'
Set-Disk -Number $disk.Number -IsReadOnly $false
Set-Disk -Number $disk.Number -IsOffline $false
```

### Let Windows copy the files

`scripts/flash_watch.ps1` waits for each half and copies the right file to it. It needs
PowerShell 7 and the folder from step 2. Run it as administrator so it can also bring an
offline keyboard disk online.

1. Once per PC, put one half in its bootloader and run `pwsh scripts/flash_watch.ps1 -List`.
   It changes nothing and shows that half's serial number. Repeat for the other half.
2. Save both numbers as `.flash-serials.json` in the repository folder. Git ignores that
   file; this repository is public, so never commit a serial number.

   ```json
   {"LEFT": "<left serial>", "RIGHT": "<right serial>"}
   ```

3. Run `pwsh scripts/flash_watch.ps1 -FirmwareDir <folder>`, then put one half at a time in
   its bootloader.

It copies only when the serial number, the drive label and the file name all name the same
half. Otherwise it says why and copies nothing:

| What it finds | What it does |
|---|---|
| Nothing connected | Waits, 29 minutes by default |
| A disk without a drive | Says `NODRIVE`; for a known half, tries once to bring it online |
| Both halves, or any second bootloader disk | Refuses until one is unplugged |
| An unknown serial number, or a label for the other half | Refuses |
| A file name or checksum that does not fit the half | Refuses |
| A copy that breaks off | Says `UNSURE` or `FAILED`, never `FLASHED`; reconnect that half to try again |

To try a pull request before merging, download the `firmware` artifact from its build
instead: `gh run download RUN_ID -n firmware -D <empty folder>`. Artifacts expire after
90 days. [Firmware builds](docs/firmware.md) explains how to trace a file to its commit.

## Change a key

1. Edit `config/glove80.keymap`. Position numbers and rows are in `AGENTS.md`.
2. Run `python3 scripts/sync_layout.py` to copy the change into `layout/*.json`.
3. Update the key's row if a guide documents it, and its visualizer description if the
   check asks for one.
4. Run the checks below, commit both files together, and open a pull request.

You can also edit in the [Layout Editor](https://my.glove80.com): export both files over
the ones here. A new export has a new UUID; put it in `config/glove80_lh.conf` and the
table above.

| To change | Edit |
|---|---|
| A key on a layer | The layer's block near the end of the keymap (search `layer_<Name>`) |
| Emergency resets and thumb combos | `combos {` near the top (search `COMBO_LAYERS_`) |
| f/j Shift timing | `HRM_SHIFT_TAPPING_TERM_MS`; read [home-row Shift](docs/home-row-shift.md) first |
| T3 Code and Bitwig macros | Search `Terminal layer` and `bitwig_keys_on` |
| Layer order | See [Layer precedence](#layer-precedence) first |
| Firmware version | `config/west.yml`; see [firmware](docs/firmware.md) |

Most of the keymap between those places is Engrammer's own settings and macros, kept
unchanged so it can still be compared with upstream. Much of it is switched off by
`#define` settings near the top of `Custom Defined Behaviors`.

## Checks

```text
python3 scripts/check_layout_json.py        # the export loads in the editor and visualizer
python3 scripts/check_keymap_semantics.py   # both files, the docs and the layer rules agree
python3 scripts/check_home_row_shift.py     # f/j typing traces through ZMK's own code (needs cc)
python3 scripts/check_flash_watch.py        # the Windows flash watcher on invented disks (needs pwsh)
python3 -m unittest discover -s scripts -p 'test_*.py'
uvx ruff@0.14.10 check scripts
```

`cc` is a C compiler. Windows has none by that name; Zig includes one. Install it once with:

```powershell
scoop install zig
scoop shim add cc zig cc
```

Only the last check downloads anything, and CI runs them all before building. The two firmware
builds in CI are the real acceptance test: there is no local build. Nothing here tests
the physical keyboard.

`check_keymap_semantics.py` proves what compiling cannot: every layer has 80 keys, both
files and the documented key tables agree, every mode has a way back to QWERTY and an
emergency reset that can be pressed, no two combos fight over the same keys, risky keys
stay on Magic, no layer is hidden behind the one that opens it, and Magic can be reached
from every mode.

## Layers

Layers beyond stock Engrammer: **Excel**, the games **Gaming** (WoW), **Maple** and
**LoL**, and two for Bitwig Studio, **Bitwig** and **Bitwig_Keys**
([docs/bitwig.md](docs/bitwig.md)). Hold **Magic** and tap a selector to switch:

<!-- key-table: Magic -->
| Position | Key | Sends |
|---|---|---|
| 1 | Left C5R1 | to `QWERTY` |
| 10 | Left C6R2 | to `Excel` |
| 11 | Left C5R2 | to `Bitwig` |
| 22 | Left C6R3 | to `Gaming` |
| 23 | Left C5R3 | to `Maple` |

[The Magic layer](docs/keys.md#magic-layer) also holds Bluetooth, USB, restart and
bootloader keys. LoL is still an empty placeholder with no selector. Add the selector at
position 24 in the same change that gives it keys.

**Emergency return to QWERTY:** press the three upper thumb keys of either hand
together (T1+T2+T3). On Gaming, Maple, Bitwig and Bitwig_Keys those thumbs are in use,
and a combo would delay each press by up to 50 ms, so **press the two bottom-right corner
keys together instead** (right C5R6+C6R6, positions 78+79: Magic and the key beside it).

### Layer precedence

ZMK resolves a key on the **highest-numbered active layer** whose binding is not
`&trans`, so a layer's index decides what it masks. The order is banded:

1. **QWERTY and its helpers** (0-9). Typing and the home-row-mod layers serve
   QWERTY only. Over any other base a home-row hold still presses its modifier, but
   the base keeps its own keys (Maple's arrows stay arrows under a held J).
2. **Persistent bases** (10-14), selected from Magic with `&to`. Each sits below
   every overlay it can hold.
3. **Thumb overlays and toggled modes** (15-26), held or toggled on top of a base.
4. **Magic** (27), above every mode it selects, so its selectors always resolve.
5. **Terminal** (28), held from QWERTY only.

| Index | Layer | Role |
|---|---|---|
| 0 | `QWERTY` | default base |
| 1 | `Typing` | QWERTY-only: plain home row and thumbs; T5+T6 holds it, RH C1R5+C2R6 toggles it after a pause |
| 2 | `LeftPinky` | home-row-mod helper |
| 3 | `LeftRingy` | home-row-mod helper |
| 4 | `LeftMiddy` | home-row-mod helper |
| 5 | `LeftIndex` | home-row-mod helper |
| 6 | `RightIndex` | home-row-mod helper |
| 7 | `RightMiddy` | home-row-mod helper |
| 8 | `RightRingy` | home-row-mod helper |
| 9 | `RightPinky` | home-row-mod helper |
| 10 | `Gaming` | base (WoW); Magic on position 79 |
| 11 | `Maple` | base; Lower, System, Mouse and Symbol thumbs, Magic on 79 |
| 12 | `LoL` | placeholder base |
| 13 | `Bitwig` | base; Bitwig Studio navigation, 75 opens `Bitwig_Keys` |
| 14 | `Bitwig_Keys` | base; Bitwig note input with Caps Lock on, 75 returns to `Bitwig` |
| 15 | `Cursor` | thumb overlay |
| 16 | `Number` | thumb overlay |
| 17 | `Function` | thumb overlay |
| 18 | `Symbol` | thumb overlay |
| 19 | `Mouse` | thumb overlay |
| 20 | `System` | thumb overlay |
| 21 | `Excel` | thumb overlay and base; positions 46 and 68 toggle it off |
| 22 | `Factory` | MoErgo factory layout, toggled from Magic |
| 23 | `Lower` | thumb overlay; double tap locks it from Factory |
| 24 | `Mouse_slow` | held from Mouse |
| 25 | `Mouse_fast` | held from Mouse |
| 26 | `Mouse_warp` | held from Mouse |
| 27 | `Magic` | mode selector, held on 64/79 |
| 28 | `Terminal` | held from QWERTY position 75 |

Excel's own keys cover both Magic positions, so from Excel switch modes in two
steps: tap 46 or 68 to toggle Excel off, then hold Magic. Typing is restricted to
QWERTY by design: its T5+T6 hold combo fires only on QWERTY and Typing, so on other
layers those two thumbs type their own keys. `scripts/check_keymap_semantics.py`
keeps this table in keymap order and checks the rules above.

## Files

| Path | What it is |
|---|---|
| `config/glove80.keymap` | The keymap and the source of truth |
| `layout/*.json` | The Layout Editor export, used by [MoergoLayerViz](https://github.com/ovandongen/moergo-layer-viz) |
| `config/glove80.conf`, `config/glove80_lh.conf` | Firmware options for both halves, and for the left half only |
| `config/west.yml` | Firmware source and modules, pinned |
| `build.yaml`, `zephyr/`, `boards/` | Build matrix and Zephyr module scaffold |
| `scripts/keymap_model.py` | Reads the keymap and models how layers resolve; the checks build on it |
| `scripts/` | Checks, the sync tool, release publishing and the visualizer installer |

In the JSON, `custom_defined_behaviors` and `custom_devicetree` are single very long
lines. Read the keymap for changes there; it holds the same text.

GitHub `main` is authoritative. Work from a clone in `~/Projects/glove80-config` on
CachyOS or `P:/Projects/glove80-config` on Windows.

## Credits

The layout and most of the keymap's macros are from
[sunaku/glove80-keymaps](https://github.com/sunaku/glove80-keymaps) v52. The firmware is
[MoErgo's ZMK fork](https://github.com/moergo-sc/zmk), and
`scripts/fixtures/behavior_hold_tap.c` is an unmodified file from it under the MIT
license named in its header. This repository does not grant a license of its own.
