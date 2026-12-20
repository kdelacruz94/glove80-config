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

Edit `config/glove80.keymap` and `layout/<name>.json` in the same commit; they are two
views of one layout. The JSON round-trips through
`json.dumps(d, indent=2, ensure_ascii=False)` with no diff churn, so a scripted
single-index edit stays a single-hunk diff. The JSON's `custom_devicetree` and
`custom_defined_behaviors` must equal the keymap's matching sections byte for byte.

`scripts/check_keymap_semantics.py` (CI, gates the builds) enforces that sync and
models layer resolution: recovery to QWERTY, reset-combo coverage, overlay masking.
Its `PENDING` table holds known findings owned by other cards; a fix that clears one
fails CI until that entry is deleted. Combo `layers` use the named
`COMBO_LAYERS_*` groups, not numbers.

Layer index is precedence (higher wins). Before adding or moving a layer, read
README's "Layer precedence" bands; the checker requires its table to match keymap
order. Reordering means moving the keymap `layer_*` block and the JSON `layers`
entry, renumbering the JSON's numeric `&to`/`&tog`/`&sl` params and combo `layers`,
and any numeric combo lists in the custom DTS.

## Home-row Shift tuning

Before tuning the active f/j hold-taps (`left_index` / `right_index`), read
README's "Home-row Shift" section for the hold requirement, timer and
prior-idle knobs, host replay command, and hand tests. `left_index` /
`right_index` currently use `tap-preferred`, `200 ms` tapping term, `0 ms`
prior idle (no mid-flow lockout), and `hold-trigger-on-release` (matching
Ctrl/Alt/Win so held same-hand Shift and multi-mod chords activate across the
timer while same-hand taps releasing before 200 ms still veto Shift).
Behavior edits must also update the JSON's `custom_defined_behaviors` string.

For Win+Space diagnostics and flash tests, read README's "Win+Space" section.
Space's 200 ms Symbol hold timer applies even with a modifier held; the GUI-aware
wrapper must retain GUI via `keep-mods` so the host sees the shortcut.

## Modifier chords: two different encodings

The keymap and the layout JSON do NOT share the chord syntax. `config/glove80.keymap`
uses ZMK's string form (`&kp LG(LS(S))`); the JSON must use MoErgo's nested params, or
the Layout Editor rejects the whole file on import with `invalid key code`. `Custom`
values (`&kp _C(L)`) are raw devicetree passthrough and keep their parens.
`scripts/check_layout_json.py` (CI job `layout-json`) fails on the wrong form.

## The layout JSON's `version` field

`layout/*.json` must keep the top-level `"version": 1` the Layout Editor writes.
It is the first key in the file and the only thing a hand-built JSON is likely to
miss; without it MoergoLayerViz falls back to stale labels rather than erroring,
so the loss is silent. Round-trip a hand-edit through the editor (import, export)
if you are unsure, and keep the file byte-identical to that export -- no trailing
newline.

## The JSON's encoding aliases are not key differences

The editor writes `&magic` for the keymap's `&magic LAYER_Magic 0`, `&reset` for
`&sys_reset`, and **numeric layer indices** (`&to 17`) where the keymap uses the
`LAYER_*` macros. The index is the position in `layer_names`. Compare the two
files through those aliases (`check_keymap_semantics.py` does); a naive string diff
reports ~23 false mismatches.

## Chords that need a host-side binding

Some keys emit a chord that does nothing until the *host* binds it. Keep this list
current when adding one, because the keymap alone cannot show the dependency:

- `F13` (base pos 22, Terminal pos 4) -- Handy on Windows, hyprwhspr on CachyOS.
- `F15` (base pos 5, right C2R1) -- MoErgoLayerViz toggle via its host hotkey.
- `F16` (base pos 3) -- Flow Launcher on Windows; migration and host caveats in
  README's "Flow Launcher — dedicated key" section.
- `F17` (base pos 2, left C4R1) opens T3 Brief through the host launcher.
- `F14` (Function pos 45 only) -- host mute binding on Windows and CachyOS/Hyprland;
  see the base-layer shortcuts section in `README.md`.
- On CachyOS/Hyprland, `F13`-`F17` arrive as `XF86Tools` / `XF86Launch5`-`8`
  (keycodes 191-195), so a Hyprland bind named `"F13"` never fires. README's
  "CachyOS: F13 to F17 need Linux key names" has the table.
- `LG(LS(S))` (base pos 4) -- native on Windows; on CachyOS/Hyprland the same chord
  must be bound to a `grim`/`slurp` or `hyprshot` command.
- `LC(LA(LG(F11)))` / `LC(LA(LG(F12)))` (base pos 0 / 1) -- absolute monitor input
  select (DisplayPort / USB-C) via ControlMyMonitor VCP `0x60`; per-machine setup in
  `README.md`. Replaced the round-2 single toggle key.
  On CachyOS xkb ignores the Super and reads these as Ctrl+Alt+F11/F12 (switch to an
  empty tty11/12, so the screen looks frozen); dotfiles' xkb option
  `glove80:no_vt_f11_f12` prevents it. Keep any new Ctrl+Alt+F-key chord off Linux VTs.
- Terminal layer and base pos 10 / 21 -- every key is ONE held chord that BOTH
  herdr-app and T3 Code bind to the same concept (herdr tab = T3 thread); right-hand
  T3-only chords are swallowed by herdr-app. The contract is `herdr-app/keys.json` and
  `t3/keybindings.json` in `~/Projects/terminal-config`; change a chord there first
  (both files when it is shared), then re-map the key. README's Terminal table lists
  each chord.

There is no local build. CI (`.github/workflows/build.yml`) is the only acceptance
check. Before editing source pins or the workflow, read README's "Pinned firmware
builds and provenance" and "Two traps worth remembering" sections; imported Zephyr
needs its own override with MoErgo's imports/exclusions preserved.

Everforest per-key RGB is deferred on the current firmware; read README's
"Everforest RGB firmware decision" before changing pins or RGB flags.
`scripts/check_rgb_build.py` validates generated DTS and driver configuration
after each half builds; source-only RGB presence checks cannot establish support.

Raw HID / visualizer settings belong in `config/glove80_lh.conf` (central only).
Read README's "Config-ID limitation and host compatibility" before changing IDs
or report sizing; the host currently requires manual layout JSON selection.

## Maintaining this file

Keep this file for knowledge useful to almost every future agent session in this project.
Do not repeat what the codebase already shows; point to the authoritative file or command instead.
Prefer rewriting or pruning existing entries over appending new ones.
When updating this file, preserve this bar for all agents and keep entries concise.
