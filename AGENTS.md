# Project agent memory

This file is the project's committed home for project-intrinsic agent knowledge: build, test, release, architecture, and sharp-edge notes that should travel with the code.

- Add durable project-specific notes here as they are discovered through real work.

## Key positions in the binding rows

`config/glove80.keymap` and `layout/*.json` index the same 80 positions in the same
order, so a keymap edit and its JSON counterpart use the identical index. The six
binding rows split as:

| Row | Left | Thumbs | Right |
|---|---|---|---|
| R1 | 0-4 | - | 5-9 |
| R2 | 10-15 | - | 16-21 |
| R3 | 22-27 | - | 28-33 |
| R4 | 34-39 | - | 40-45 |
| R5 | 46-51 | 52-57 | 58-63 |
| R6 | 64-68 | 69-74 | 75-79 |

MoErgo names keys `C<col>R<row>` with columns numbered **inside-out** -- C1 is the
index-finger column, C6 the outer column. So left C6R3 is position 22 and right C6R6
is position 79. The README and the layout JSON's `notes` field both use that naming.

## Editing a binding

Edit `config/glove80.keymap`, then run `python3 scripts/sync_layout.py`. It copies the
change into `layout/V52-Everforest-QWERTY.json`, including added, removed or reordered
layers, and drops the old key's visualizer label. Commit both files together. Editor-managed
combos and macros (the `Automatically generated` sections, now only the `QAT` macros) still need the same edit by
hand in both files.

`scripts/check_keymap_semantics.py` (CI, gates the builds) compares the two files and
models layer resolution. If it reports `unmodelled:<name>`, teach
`scripts/keymap_model.py` what the new behavior does with its layer.

A doc table under `<!-- key-table: LAYER ... -->` is checked against the keymap: position,
key name and chord. With `labels`, the visualizer description must read
`Action (Sends)`. The `<!-- combo-table -->` table must list every combo. Fix the docs or the label, not the check.

Layer index is precedence (higher wins). Before adding or moving a layer, read README's
"Layer precedence" bands; the checker requires its table to match keymap order. ZMK allows at most 32 layers. Combo
`layers` use the named `COMBO_LAYERS_*` groups, not numbers.

## Home-row Shift tuning

Before tuning the active f/j hold-taps (`left_index` / `right_index`), read
`docs/home-row-shift.md` for the hold requirement, timer and
prior-idle knobs, host replay command, and hand tests. `left_index` /
`right_index` currently use `tap-preferred`, `200 ms` tapping term, `0 ms`
prior idle (no mid-flow lockout), and `hold-trigger-on-release` (matching
Ctrl/Alt/Win so held same-hand Shift and multi-mod chords activate across the
timer while same-hand taps releasing before 200 ms still veto Shift).
Run `sync_layout.py` after a behavior edit.

For Win+Space diagnostics and flash tests, read `docs/keys.md`, "Win+Space".
Space's 200 ms Symbol hold timer applies even with a modifier held; the GUI-aware
wrapper must retain GUI via `keep-mods` so the host sees the shortcut.

## Modifier chords: two different encodings

The keymap and the layout JSON do NOT share the chord syntax. `config/glove80.keymap`
uses ZMK's string form (`&kp LG(LS(S))`); the JSON must use MoErgo's nested params, or
the Layout Editor rejects the whole file on import with `invalid key code`. `Custom`
values (`&kp _C(L)`) are raw devicetree passthrough and keep their parens.
`scripts/check_layout_json.py` (CI job `layout-json`) fails on the wrong form.

## The layout JSON's `version` field

`layout/*.json` must keep top-level `"version": 1` (enforced by
`scripts/check_layout_json.py`, or MoErgoLayerViz silently falls back to stale labels).
Round-trip hand-edits through the Layout Editor if unsure, keeping no trailing newline.

## The JSON's encoding aliases are not key differences

The editor writes `&magic` for the keymap's `&magic LAYER_Magic 0`, `&reset` for
`&sys_reset`, and **numeric layer indices** (`&to 15`) where the keymap uses the
`LAYER_*` macros. The index is the position in `layer_names`. Compare the two
files through those aliases (`check_keymap_semantics.py` does); a naive string diff
reports ~23 false mismatches.

## The Windows flash watcher

`scripts/flash_watch.ps1` writes firmware to a real device, so it refuses whenever serial,
drive label and file name do not all name one half. `scripts/check_flash_watch.py` runs it
on invented disks and breaks it on purpose; a new rule needs a case and a control there.
Keep Windows calls inside the block the harness replaces. Never commit a serial number:
they live in the ignored `.flash-serials.json`.

## Chords that need a host-side binding

Some keys emit a chord that does nothing until the *host* binds it. Keep this list
current when adding one, because the keymap alone cannot show the dependency:

- `F13` (base pos 22, Terminal pos 4) -- Handy on Windows, hyprwhspr on CachyOS.
- `F15` (base pos 5, right C2R1) -- MoErgoLayerViz toggle via its host hotkey.
- `F16` (base pos 3) -- Flow Launcher on Windows; migration and host caveats in
  `docs/keys.md`, "Flow Launcher".
- `F17` (base pos 2, left C4R1) opens T3 Brief through the host launcher.
- `F14` (Function pos 45 only) -- host mute binding on Windows and CachyOS/Hyprland;
  see `docs/keys.md`, "Other base-layer shortcuts".
- On CachyOS/Hyprland, `F13`-`F17` arrive as `XF86Tools` / `XF86Launch5`-`8`
  (keycodes 191-195), so a Hyprland bind named `"F13"` never fires. `docs/keys.md`,
  "CachyOS: F13 to F17 need Linux key names" has the table.
- `LG(LS(S))` (base pos 4) -- native on Windows; on CachyOS/Hyprland the same chord
  must be bound to a `grim`/`slurp` or `hyprshot` command.
- `LC(LA(LG(F11)))` / `LC(LA(LG(F12)))` (base pos 0 / 1) -- absolute monitor input
  select (DisplayPort / USB-C) via ControlMyMonitor VCP `0x60`; per-machine setup in
  `docs/keys.md`. Replaced the round-2 single toggle key.
  On CachyOS xkb ignores the Super and reads these as Ctrl+Alt+F11/F12 (switch to an
  empty tty11/12, so the screen looks frozen); dotfiles' xkb option
  `glove80:no_vt_f11_f12` prevents it. Keep any new Ctrl+Alt+F-key chord off Linux VTs.
- Terminal layer and base pos 10 / 21: T3 Code binds these Terminal chords
  directly. The contract lives in `t3/keybindings.json` in `dotfiles`;
  change a chord there first, then re-map the key. `docs/keys.md` lists each
  chord.

- `Bitwig` / `Bitwig_Keys` layers: Bitwig Studio's own shortcuts. `Bitwig_Keys` needs
  Caps Lock on, so its enter, leave and reset macros each tap CAPS; keep them paired.
  See `docs/bitwig.md`.

There is no local build. CI (`.github/workflows/build.yml`) is the only acceptance
check. Before editing source pins or the workflow, read
`docs/firmware.md`; imported Zephyr
needs its own override with MoErgo's imports/exclusions preserved.

Everforest per-key RGB is deferred on the current firmware; read
"Everforest RGB firmware decision" in `docs/firmware.md` before changing pins or RGB flags.
`scripts/check_rgb_build.py` validates generated DTS and driver configuration
after each half builds; source-only RGB presence checks cannot establish support.

Raw HID / visualizer settings belong in `config/glove80_lh.conf` (central only).
Read `docs/visualizer.md`, "Config-ID limitation and host compatibility", before changing IDs
or report sizing; the host currently requires manual layout JSON selection.
