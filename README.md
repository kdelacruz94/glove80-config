# Glove80 — V52 Everforest QWERTY

ZMK config for a MoErgo Glove80, built from the **Glorious Engrammer v52**
base ([sunaku/glove80-keymaps](https://github.com/sunaku/glove80-keymaps))
and reskinned to Everforest Dark Hard.

This repo exists so the layout can be **diffed across iterations** and so the
firmware can carry things the Layout Editor cannot express.

## Layout

| | |
|---|---|
| Layers | 31 |
| Base | QWERTY (alternate alphabets, macOS, World, emoji all removed) |
| Colors | Everforest Dark Hard palette; per-key RGB unsupported by current firmware |
| Editor UUID | `15da8b74-bc9e-47fe-8334-34ea6d2318dc` |

Layer families beyond stock Engrammer: an **Excel** family (Excel, Excel_WordPP,
Excel_Code, Excel_TBD) for Office/dev contexts, and a **Gaming** family (Gaming/WoW,
Maple, LoL, Gaming_TBD). Both are switched from the **Magic** layer with persistent
`&to`, using the same mechanism Engrammer uses for base-alphabet switching.

Only Excel, Gaming/WoW and Maple are selectable today. Excel_WordPP, Excel_Code,
Excel_TBD, LoL and Gaming_TBD are still all-`&none` placeholders, so their Magic
selectors are `&none` until each layer gets bindings; the layers stay in place so
layer numbers do not shift. Restore the selector in the same change that fills the
layer.

**Emergency return to QWERTY:** press the three upper thumb keys of either hand
together (T1+T2+T3) to run `&to 0` from any layer, 0-30.

### Layer precedence

ZMK resolves a key on the **highest-numbered active layer** whose binding is not
`&trans`, so a layer's index decides what it masks. The order is banded:

1. **QWERTY and its helpers** (0-9). Typing and the home-row-mod layers serve
   QWERTY only. Over any other base a home-row hold still presses its modifier, but
   the base keeps its own keys (Maple's arrows stay arrows under a held J).
2. **Persistent bases** (10-16), selected from Magic with `&to`. Each sits below
   every overlay it can hold.
3. **Thumb overlays and toggled modes** (17-28), held or toggled on top of a base.
4. **Magic** (29), above every mode it selects, so its selectors always resolve.
5. **Terminal** (30), held from QWERTY only.

| Index | Layer | Role |
|---|---|---|
| 0 | `QWERTY` | default base |
| 1 | `Typing` | QWERTY-only: plain home row and thumbs; T5+T6 holds it, RH C1R5+C2R6 toggles it |
| 2 | `LeftPinky` | home-row-mod helper |
| 3 | `LeftRingy` | home-row-mod helper |
| 4 | `LeftMiddy` | home-row-mod helper |
| 5 | `LeftIndex` | home-row-mod helper |
| 6 | `RightIndex` | home-row-mod helper |
| 7 | `RightMiddy` | home-row-mod helper |
| 8 | `RightRingy` | home-row-mod helper |
| 9 | `RightPinky` | home-row-mod helper |
| 10 | `Gaming` | base (WoW); Magic on position 63 |
| 11 | `Maple` | base; Lower, System, Mouse and Symbol thumbs, Magic on 79 |
| 12 | `LoL` | placeholder base |
| 13 | `Gaming_TBD` | placeholder base |
| 14 | `Excel_WordPP` | placeholder base |
| 15 | `Excel_Code` | placeholder base |
| 16 | `Excel_TBD` | placeholder base |
| 17 | `Cursor` | thumb overlay |
| 18 | `Number` | thumb overlay |
| 19 | `Function` | thumb overlay |
| 20 | `Symbol` | thumb overlay |
| 21 | `Mouse` | thumb overlay |
| 22 | `System` | thumb overlay |
| 23 | `Excel` | thumb overlay and base; positions 46 and 68 toggle it off |
| 24 | `Factory` | MoErgo factory layout, toggled from Magic |
| 25 | `Lower` | thumb overlay; double tap locks it from Factory |
| 26 | `Mouse_slow` | held from Mouse |
| 27 | `Mouse_fast` | held from Mouse |
| 28 | `Mouse_warp` | held from Mouse |
| 29 | `Magic` | mode selector, held on 64/79 |
| 30 | `Terminal` | held from QWERTY position 75 |

Excel's own keys cover both Magic positions, so from Excel switch modes in two
steps: tap 46 or 68 to toggle Excel off, then hold Magic. Typing is restricted to
QWERTY by design: its T5+T6 hold combo fires only on QWERTY and Typing, so on other
layers those two thumbs type their own keys. `scripts/check_keymap_semantics.py`
keeps this table in keymap order and checks the rules above.

### Everforest RGB firmware decision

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

### Home-row Shift (f/j)

The base f/j keys (positions 38/41, left/right C2R4) hold Shift. Only their
active `left_index` / `right_index` behaviors receive this tuning; the other
home-row modifiers keep their existing settings.

| ZMK setting | Value | Effect |
|---|---|---|
| `flavor` | `tap-preferred` | An overlapping or nested letter tap cannot select Shift before the timer. |
| `tapping-term-ms` | 150 | Activate Shift after a short deliberate hold. |
| `require-prior-idle-ms` | 100 | A non-modifier press less than 100 ms before f/j forces a letter, even on a long hold. |
| `quick-tap-ms` | 0 | No additional same-key repeat guard. |
| `hold-trigger-key-positions` | opposite hand | Check the first other **press**, including a same-hand key held across the timeout. |
| `hold-trigger-on-release` | omitted (false) | A held same-hand letter can veto Shift before the timer expires. |

PR #10's `hold-preferred` setting selected Shift on an opposite-hand press.
PR #13's `balanced` setting instead selected Shift on an opposite-hand release:
`f-down → o-down → o-up → f-up` could still produce `O`, losing f.
With release-time position checks, `j-down → u-down → timer → j-up → u-up`
could produce `U`, losing j: no target position had been recorded when the
280 ms timer fired, even though u is on j's own hand. A prior idle over 100 ms
allowed both bugs; the old streak guard masked them only during faster typing.

The current `tap-preferred` setting prevents overlap or nested taps from
selecting Shift before the timer.
Press-time positional checks also make same-hand overlaps tap regardless of
how long f/j linger, provided the same-hand press precedes the timer.
Increasing prior idle alone cannot protect a word after a long pause.
PR #16 used 400 ms to protect longer rolls. After flashing it, deliberate
`Quality` / `Inventory` required too much waiting. The current tuning lowers
only the f/j timer to 150 ms; the PR #16 decision rule stays intact.
A later change lowered prior idle from 200 to 100 ms so a mid-sentence capital
needs a shorter pause (sunaku's v52 development snapshot uses 80 ms, stock v52
150 ms). The cost is accepted on purpose: 100 ms protects word-final f/j only
during fast bursts. At normal typing gaps (120 ms or more), an `if`/`of`/`off`
whose f is held for 150 ms or longer loses that f; the replay records these cases.
For capitals in flowing text, the thumb one-shot Shift combo (T1+T4) needs no
pause.

**Deliberate Shift:** pause at least 150 ms after the previous letter press,
hold f/j alone for **150–250 ms**, then press the target. Either release
order produces a capital. This also supports same-hand Shift and Shift-click
once Shift has activated. An f/j + letter gesture released before 150 ms
types both letters; use the deliberate hold for capitalization.

This is a timing distinction, not a way to infer intention. After a long idle,
a word-start f/j held **at least 150 ms** can now select Shift where 400 ms
previously kept a letter. An opposite-hand target pressed before the timer
can capitalize when f/j remains down across it, even if the target releases
first. A same-hand target only vetoes Shift if its press precedes 150 ms.
For example, a slow `for` can become `Or` or `OR`; `just` can become `Ust`
when u arrives at or after 150 ms. The f/j disappears in these cases; a long
standalone hold released before the target can also lose f/j without a capital.
Rolls that release f/j before 150 ms stay lowercase in either release order.
The replay keeps the 60–180 ms inter-key gaps and f/j dwells through 320 ms,
with explicit expectations for these newly capitalized or missing-letter cases.

The behavior was checked against the [pinned MoErgo hold-tap source](https://github.com/moergo-sc/zmk/blob/ce69e85f585c724142aae37ddf8a7e019ff19e93/app/src/behaviors/behavior_hold_tap.c)
and its [matching documentation](https://github.com/moergo-sc/zmk/blob/ce69e85f585c724142aae37ddf8a7e019ff19e93/docs/docs/keymaps/behaviors/hold-tap.mdx).
Run `python3 scripts/check_home_row_shift.py` to replay the actual pinned C
implementation with host event/timer adapters. It downloads that immutable
source, checks its SHA256, and reads the keymap's active settings and position
lists; it also checks the JSON's f/j behavior copies. An offline source copy
can be supplied with `--source <behavior_hold_tap.c>`. The replay excludes other
behaviors, transport/scanning, Zephyr scheduling, and real HID reports; both CI
firmware builds and keyboard testing are still required.

After flashing **each half's matching UF2**, test in a plain text editor:

1. Pause about 150 ms, hold j alone for 150–250 ms, and type
   `Quality`; repeat with f for `Inventory`. Expect no leading j/f. Try both
   release orders; also check f + r / j + u after the hold and Shift-click.
2. Type `for just of` at normal speed; expect lowercase words with every f/j.
   Repeat slower after a pause to check the 150 ms tradeoff described above.
3. Overlap f→o and j→w, releasing f/j before 150 ms in each release order:
   expect `fo` and `jw`. Overlap j→u and f→r with the target held beyond the
   timer: expect `ju` and `fr` if the target was pressed before 150 ms.
4. Type `of off if` rapidly; expect the exact lowercase text. At a relaxed
   pace with a lingering f, expect the documented f loss. Check ordinary
   Ctrl/Alt/Super shortcuts too.

The calibration knobs are `HRM_SHIFT_TAPPING_TERM_MS` (150) and
`HRM_SHIFT_PRIOR_IDLE_MS` (100) near the top of the keymap and in the JSON's
`custom_defined_behaviors`. Synchronize both files, rebuild, and repeat the
checklist after any adjustment.

### Win+Space

On Windows, both home-row pinkies hold **LGUI** (Win); the middle fingers hold
Ctrl. Hold Win alone for at least 300 ms before testing shortcuts. The left
pinky's opposite-hand position list includes every right thumb, including
Space at position 74 (`KEY_RH_T4`).

Space normally taps Space or holds Symbol after 200 ms. That timer also used
to select Symbol with Win held, consuming a lingering Win+Space without sending
Space to the host. `&win_space` now uses
[mod-morph with `keep-mods`](https://github.com/moergo-sc/zmk/blob/ce69e85f585c724142aae37ddf8a7e019ff19e93/docs/docs/keymaps/behaviors/mod-morph.md#keep-mods)
to send Space immediately while LGUI is active, retaining Win for the host's
Win+Space → LWin+LAlt+P remap. Ordinary Space/Symbol and f/j tuning are unchanged.

After flashing both matching UF2s on the Windows work desktop:

1. Hold a Win pinky for 300 ms, then press Space. Test a quick tap and a
   350 ms press, with both release orders. Repeat with the other Win pinky.
   Expect the action bound to LWin+LAlt+P each time, without Symbol activation.
2. Test Win+E (Explorer), Win alone (Start), and Space alone (a space).
   Without Win, hold Space and type a symbol to confirm Symbol access.
3. Pause at least half a second before each word, then type `first` and `just`
   quickly several times. Expect exactly those lowercase words, without
   missing f/j or stray capitals.

### Terminal layer (layer 30, `Terminal`)

Hold the **right C2R6 thumb** (position 75). The **left hand** sends shared
navigation, and the **right hand** sends T3 Code agent controls. Tapping that key is
still a one-shot Right Shift, and releasing returns to base.

One key means one concept in both apps: a herdr-app tab is a T3 Code thread, and a
herdr pane is a T3 focus region. Each app binds the same held chord to its own version
of the concept, so a key does the matching thing in whichever window has focus. Every
key is one held chord, with no prefix. herdr-app swallows the right-hand T3 chords, so
a misfire there does nothing instead of falling through to a terminal program. The
chord contract lives in terminal-config: [`herdr-app/keys.json`](https://github.com/kdelacruz94/terminal-config/blob/main/herdr-app/keys.json)
(table: `herdr-app/TUI-MIGRATION.md` "Direct chord map") and
[`t3/keybindings.json`](https://github.com/kdelacruz94/terminal-config/blob/main/t3/keybindings.json).
This layer only maps keys to it. Replaces the round-2 `AI_Claude` layer and the
TUI-era herdr layout.

| Position | Key | Sends: herdr-app / T3 Code |
|---|---|---|
| 11-15 | Left 1-5 | tab 1-5 / thread 1-5 `ctrl+1`..`ctrl+5` |
| 22, 34 | Left C6R3, C6R4 | previous / next agent `alt+up` `alt+down` (herdr only) |
| 23 | Left Q | close tab / settle thread `ctrl+shift+w` |
| 24, 26 | Left W, R | previous / next tab or thread `ctrl+pageup` `ctrl+pagedown` |
| 27 | Left T | new tab / new thread `ctrl+shift+t` |
| 25, 36-38 | Left E, S D F | focus up, left, down, right `alt+k` `alt+h` `alt+j` `alt+l` (T3: previous/next region) |
| 35 | Left A | command palette `ctrl+shift+p` |
| 39 | Left G | space/tab picker / T3 palette `ctrl+shift+k` |
| 47 | Left Z | pane zoom `ctrl+shift+z` (herdr only) |
| 48, 49 | Left X, C | split down / right `ctrl+shift+e` `ctrl+shift+o` (T3: terminal split, terminal focus only) |
| 50, 51 | Left V, B | previous / next space `ctrl+shift+pageup/pagedown` (herdr only) |
| 28-32 | Right Y U I O P | T3 model picker `ctrl+shift+m` · permissions mode `ctrl+shift+a` · effort `ctrl+shift+r` · stop turn `ctrl+shift+s` · diff panel `ctrl+shift+d` |
| 40-44 | Right H J K L ; | T3 back `ctrl+shift+[` · terminal toggle `ctrl+shift+j` · sidebar (both apps) `ctrl+shift+b` · forward `ctrl+shift+]` · file picker `ctrl+shift+u` |
| 4 | Left C2R1 | `F13` dictation, unchanged |

The two app keys on the base layer send `F17` for T3 Brief and `F16` for Flow Launcher.
System-layer app keys are deferred.

#### Thumb timing and Shift

The former AI thumb uses a balanced hold-tap: a 200 ms hold selects Terminal;
the tap sends sticky one-shot Right Shift (expires after 500 ms unused).
The positional trigger list is the left hand plus the ten T3 Code positions
(28-32, 40-44). With `hold-trigger-on-release`, a right-hand key outside that
list must **release before the 200 ms timer** to force the Shift tap. The list
does not prevent a standalone long hold from activating Terminal. Once Terminal
is active, its `&none` keys swallow presses instead of producing shifted letters
(for example, N at position 58). Even a same-hand key pressed before the timer
can be swallowed if it remains held across the timer.

For ordinary held Shift, use the dedicated left C6R5 key (position 46): tap for
sticky one-shot Left Shift, hold at least 200 ms for traditional Left Shift.
It has no layer action. For a one-shot Shift with no timing, chord T1+T4 on
either hand (Esc + Backspace on the left, Enter + Space on the right) and then
type the letter; holding the chord works as a normal Shift. Thumb combos follow
sunaku's v52 development snapshot: CapsLock T1+T4+T5, Alt-Tab T2+T5, Ctrl-Tab
T1+T5, CapsWord T4+T5. The f/j home-row Shifts are another option; their
150 ms timer and prior-idle requirements are described [above](#home-row-shift-fj).

These are expected outcomes from the configured behavior and pinned hold-tap
implementation; physical keyboard confirmation is still required. Start each
isolated test on QWERTY with no modifiers held and at least 300 ms since the
previous thumb press (except the rapid-repeat test).

| Gesture | Expected outcome |
|---|---|
| Tap position 75, release before 200 ms, then tap N within 500 ms | One-shot Shift produces `N`; the following N is lowercase. Terminal stays inactive. |
| Fast same-hand chord: hold 75, press and release N, then release 75, all before 200 ms | Produces `N` via the Shift tap; Terminal stays inactive. This guarantee excludes the ten T3 Code positions. |
| Long hold: hold 75 alone past 200 ms, then press N | Terminal activates; N is `&none` and produces nothing. Release 75, then N works normally. A mapped Terminal key sends its documented chord instead. |
| Rapid tap-then-hold: tap 75, press it again within 300 ms of the first **press**, and hold past 200 ms | The 300 ms `quick-tap-ms` guard forces the second gesture to the Shift tap action; Terminal stays inactive. Waiting more than 300 ms before pressing again permits the normal long hold. |

#### Macro prerequisites

These keys send keystrokes to the focused host application; they cannot check
focus, detect a composer, or wait for the host to become ready. Before using them,
apply terminal-config's `herdr-app/keys.json` and `t3/keybindings.json` on that host
and focus the intended window. Release other modifiers and consume or let any sticky
Shift expire first; extra modifiers can change the chords. Use a disposable tab and
thread for checks, especially close/settle and stop.

No minimum herdr-app or T3 Code version, host OS, or key-press-tested matrix is
recorded here: the chords are unverified on real hardware. Both apps ship weekly, and
T3 Code appends new defaults on startup, so a later default can take one of these
chords back. Record the OS and both app versions during the hand test; a green
firmware build does not verify host compatibility.

#### Captain hardware hand test

- [ ] Tap: verify one-shot `N`, then lowercase `n`, and unused Shift expiry.
- [ ] Fast same-hand chord: verify `N` with N released before 200 ms; also
      hold N across the timer and confirm the documented suppression.
- [ ] Long hold: verify Terminal activates after 200 ms, N is suppressed,
      a mapped chord fires, and releasing 75 restores QWERTY typing.
- [ ] Rapid tap-then-hold: verify no Terminal activation within the 300 ms
      quick-tap window, then normal activation after waiting beyond it.
- [ ] Dedicated left Shift: verify its sticky tap and traditional held Shift
      without a layer change; check f/j separately using the tests above.
- [ ] Record host versions and confirm focus, selection/clipboard, composer
      readiness, modifier state, and representative herdr-app and T3 Code
      actions against the installed chord contract, including one T3-only key
      pressed in herdr-app (expect nothing).

### Base-layer first row (positions 0–4)

| Position | Key | Output | Needs a host binding |
|---|---|---|---|
| 0 | Left C6R1 | Win+Ctrl+Alt+F11 | yes — monitor input → DisplayPort |
| 1 | Left C5R1 | Win+Ctrl+Alt+F12 | yes — monitor input → USB-C |
| 2 | Left C4R1 | `F17` for T3 Brief | yes, launch T3 Brief on the host |
| 3 | Left C3R1 | `F16` — Flow Launcher | yes — set Flow's hotkey to `F16` on Windows |
| 4 | Left C2R1 | Win+Shift+S | native on Windows; on CachyOS/Hyprland bind the chord to `grim`/`slurp` or `hyprshot` |

### T3 Brief

Tap the middle of the five top keys on the left half (C4R1, position 2),
between the second monitor key and the launcher. A single tap sends `F17`.
Bind it to the T3 Brief launcher on each host. Hyprland sees `code:195`
(`XF86Launch8`) on the US evdev map. Check that the recorder opens idle
and that plain `F13` still toggles dictation.

### Flow Launcher — dedicated key

Tap **left C3R1** (base position 3) to send `F16` directly (`&kp F16`), with
no hold-tap or timing. This key sits between T3 Brief and screenshot.

`F13` is dictation, `F14` is mute, and `F15` toggles MoErgoLayerViz. No existing
`F16` binding was found in the keymap, layout JSON, README key tables, or the
repo's Windows/CachyOS host notes. Live OS bindings cannot be confirmed here:
the host configurations are outside this repo. On CachyOS, `terminal-config`
binds it to the Noctalia launcher; see
[CachyOS: F13 to F17 need Linux key names](#cachyos-f13-to-f17-need-linux-key-names).

Migration on the Windows work desktop, in order:

1. Flash **both halves** with matching firmware from the PR's passing CI build.
2. Set Flow Launcher's hotkey to **F16**. If the installed Flow version requires
   a modifier, change this binding to `&kp LA(F16)` and the JSON to its nested
   `LA` encoding, rebuild and flash both halves, then set Flow to **Alt+F16**.
3. Test the dedicated key while an **elevated window**, such as an admin terminal,
   has focus.
4. Only after that succeeds, remove the **Win+Space** remap in the **PowerToys UI
   by hand**.

**Never script PowerToys settings, because scripted edits can reset every
PowerToys module.** `&win_space` remains unchanged; the Win+Space section above
documents the legacy path until the remap is retired.

### Base-layer shortcuts (positions 5–10)

| Position | Key | Output |
|---|---|---|
| 5 | Right C2R1 | `F15` · Toggle MoErgoLayerViz |
| 6 | Right C3R1 | Win+Ctrl+Left — previous workspace |
| 7 | Right C4R1 | Win+Shift+F |
| 8 | Right C5R1 | Win+Alt+] (`oem_6` on Windows) |
| 9 | Right C6R1 | Win+Ctrl+Right |
| 10 | Left C6R2 | command palette `ctrl+shift+p` in herdr-app and T3 Code (was the old Ctrl+B prefix) |

Position 10 needs the Terminal layer's host contract (above); position 21 at the
other edge is the picker `ctrl+shift+k`. Mute lives on the **Function** layer (position 45, `F14`) and still
needs one — on Windows remap `F14` to `Volume Mute` with [PowerToys Keyboard
Manager](https://learn.microsoft.com/en-us/windows/powertoys/keyboard-manager)
(PowerToys must stay running). On CachyOS, `terminal-config` binds it to
Noctalia's output mute, under the Linux key name in the next section. These
bindings belong in the host configs, outside this repo.

### CachyOS: F13 to F17 need Linux key names

Linux's `us` keymap does not call these keys F13 to F17, so a Hyprland bind
written as `"F13"` or `"F16"` never fires. Bind the keysym or the keycode instead
(check with `xkbcli compile-keymap --layout us`):

| Key | Keycode | Keysym | CachyOS action |
|---|---|---|---|
| `F13` | 191 | `XF86Tools` | hyprwhspr dictation toggle |
| `F14` | 192 | `XF86Launch5` | Noctalia output mute |
| `F15` | 193 | `XF86Launch6` | MoErgoLayerViz overlay (bound as `code:193`) |
| `F16` | 194 | `XF86Launch7` | Noctalia launcher (bound as `code:194`) |
| `F17` | 195 | `XF86Launch8` | T3 Brief (bound as `code:195`) |

The binds live in `terminal-config/cachyos/desktop/hypr/config/keybinds.lua`.
Windows is unaffected: Handy, PowerToys, Flow Launcher and MoErgoLayerViz see the
real F-keys there.

### Monitor input switching — host setup

Positions 0 and 1 are **absolute**, not a toggle: each one sets the monitor to one
fixed input, so the same key does the same thing from either machine. Set both up on
**each** machine that drives the monitor (work desktop and work laptop).

1. Put [ControlMyMonitor](https://www.nirsoft.net/utils/control_my_monitor.html)
   (portable, no installer) in `%LOCALAPPDATA%\ControlMyMonitor\ControlMyMonitor.exe`.
2. Read the input values **once**, with the monitor on each input in turn:
   `ControlMyMonitor.exe /GetValue "<monitor-id>" 60` — VCP code `0x60` is
   *Input Select*. Note the number for DisplayPort and the number for USB-C; they are
   monitor-specific (commonly `15` for DP and `27` for USB-C, but do not assume).
   `ControlMyMonitor.exe /smonitors` lists monitor IDs.
3. Create two `.cmd` scripts next to the exe, substituting the values from step 2:

   ```bat
   rem monitor-dp.cmd
   "%LOCALAPPDATA%\ControlMyMonitor\ControlMyMonitor.exe" /SetValue Primary 60 15
   ```

   ```bat
   rem monitor-usbc.cmd
   "%LOCALAPPDATA%\ControlMyMonitor\ControlMyMonitor.exe" /SetValue Primary 60 27
   ```

4. In **PowerToys Keyboard Manager → Remap a shortcut**, add two entries of type
   *Run program*:

   | Shortcut | Runs |
   |---|---|
   | Win+Ctrl+Alt+F11 | `monitor-dp.cmd` |
   | Win+Ctrl+Alt+F12 | `monitor-usbc.cmd` |

   PowerToys must stay running for these to work.

**CachyOS:** these chords do nothing useful there, and stock xkb ignores the Win key
and reads them as Ctrl+Alt+F11/F12, the switch to tty11/tty12. The screen then looks
frozen until Ctrl+Alt+F1. dotfiles sets the xkb option `glove80:no_vt_f11_f12`
(`cachyos/desktop/xkb/`) to remove that VT switch from F11/F12 only.

This replaces the round-2 single toggle key (Win+Ctrl+Alt+F12 on the System layer),
which asked the host script to guess which input to move to.

## Files

| Path | What it is |
|---|---|
| `config/glove80.keymap` | The keymap. **This is the diff surface** — real DTS, diffs line by line. |
| `layout/*.json` | The Layout Editor export. Feeds [MoergoLayerViz](https://github.com/ovandongen/moergo-layer-viz). |
| `config/glove80.conf` | Shared Kconfig: pointing. |
| `config/glove80_lh.conf` | Central-only Kconfig: Raw HID, visualizer config ID. |
| `config/west.yml` | Firmware source + modules. |
| `build.yaml` | Board/shield matrix. |
| `zephyr/module.yml`, `boards/shields/.gitkeep` | Zephyr module scaffold. CI passes this repo as `-DZMK_EXTRA_MODULES` (`.github/workflows/build.yml`), and `board_root: .` points at `boards/`. No custom shields yet, so `boards/shields/` holds only the placeholder. |

The `.json` is pretty-printed, so key bindings, layer names, combos and macros all
diff line by line. Two lines are the exception and will show as whole-line churn:

| Line | Field | Size |
|---|---|---|
| 31 | `custom_defined_behaviors` | ~123 KB |
| 32 | `custom_devicetree` | ~23 KB |

That's where the Engrammer hold-taps, combos and RGB indicator blocks live. When a
change lands in either, read `config/glove80.keymap` instead — it carries the same
content as real DTS and diffs properly.

## Where this repo lives

The authoritative copy is WSL `~/Projects/glove80-config` plus GitHub. Any
OneDrive/VS Code copy is Windows-only, kept fast-forwarded from that source,
and never edited directly — see the code source-of-truth policy in
[`Schema/operator-context.md`](https://github.com/kdelacruz94/AI-Brain/blob/main/Schema/operator-context.md)
([AI-Brain#99](https://github.com/kdelacruz94/AI-Brain/pull/99)).

## Workflow

1. Edit in the [Layout Editor](https://my.glove80.com).
2. Export **both** the `.keymap` and the `.json`.
3. Drop them in as `config/glove80.keymap` and `layout/<name>.json`, commit, push.
4. CI builds; from this repo's checkout, find the latest main-branch build
   (these `gh` commands work in fish, nushell, and PowerShell):

   ```text
   gh run list --branch main --limit 1
   ```

   Copy the numeric ID from the `ID` column. Replace `RUN_ID` below with it;
   confirm the run completed successfully and note its full `headSha`:

   ```text
   gh run view RUN_ID --json conclusion,headSha,url
   gh run download RUN_ID -n firmware -D ~/glove80-fw
   cd ~/glove80-fw
   ```

   Use an empty download directory for each build. `gh` extracts the combined
   `firmware` artifact directly there. In fish or nushell on Linux, verify both
   UF2s against the included checksums; both must report `OK`:

   ```text
   sha256sum -c SHA256SUMS
   ```

   In Windows PowerShell, use the native equivalent (any mismatch throws):

   ```powershell
   Get-Content SHA256SUMS | ForEach-Object {
       $hash, $file = $_ -split '\s+', 2
       if ((Get-FileHash -Algorithm SHA256 $file).Hash -ne $hash) {
           throw "Checksum mismatch: $file"
       }
   }
   ```

   Open `provenance-glove80_lh.json` and `provenance-glove80_rh.json` in a text
   editor. In **both**, compare `config_sha` with the run's full `headSha` and
   the main-branch commit you intend to flash; compare `run_id` and `run_url`
   with the selected run. `SHA256SUMS` checks the UF2 bytes, while this provenance
   comparison checks which configuration commit they came from. See
   [Pinned firmware builds and provenance](#pinned-firmware-builds-and-provenance)
   for the optional deeper metadata check.
5. Flash `raw_hid_adapter-glove80_lh-zmk.uf2` to the **left** half and `glove80_rh-zmk.uf2` to the
   **right**. Unlike the editor's combined download, these are **per-half — do not
   flash the same file to both.**

If you export a new layout (new UUID), update `CONFIG_HID_VIZ_CONFIG_ID` in
`config/glove80_lh.conf` to match.

## Pinned firmware builds and provenance

`config/west.yml` pins the known-green source graph from
[run 37090566575](https://github.com/kdelacruz94/glove80-config/actions/runs/37090566575),
including imported Zephyr and the Raw HID static-buffer fix. The Zephyr override
retains MoErgo's imports and exclusions; top-level definitions take precedence
under [West's import rules](https://docs.zephyrproject.org/latest/develop/west/manifest.html#manifest-import-details).
Dependency upgrades are reviewed manifest edits. CI rejects floating revisions
throughout the resolved graph and active checkouts that differ from their pins.

The pins were rechecked after the RGB deferral and visualizer changes against
[main run 38645294885](https://github.com/kdelacruz94/glove80-config/actions/runs/38645294885)
(config `141c3453385c5e6d4b14ec57d02d50ec2a1ca1df`). These are the existing
PR #11 pins, retained without a firmware upgrade:

| Input | Full revision | Evidence in the downloaded `firmware` archive |
|---|---|---|
| MoErgo ZMK | `ce69e85f585c724142aae37ddf8a7e019ff19e93` | `west-frozen-glove80_lh.yml`, project `zmk` |
| Raw HID (ovandongen fork) | `35d3b77f2022f774d856450e2951b094a831fb38` | Same manifest, project `zmk-raw-hid` |
| HID visualizer | `6a28994f93aac00d32200ed975ec441736e7d98f` | Same manifest, project `zmk-hid-viz` |
| Imported Zephyr | `dacab4875df72109b96cc8977547a0dc04875bcd` | Same manifest, project `zephyr` |
| `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262` | `provenance-glove80_lh.json`, `actions` |
| `actions/upload-artifact` | `ea165f8d65b6e75b540449e92b4886f43607fa02` | Same metadata, `actions` |
| `actions/download-artifact` | `d3f86a106a0bac45b974a628896c90dbdf5c8093` | Same metadata, `actions` |

The right-half manifest and metadata must report the same revisions. The remaining
imported projects are frozen in those manifests too. The workflow is maintained
locally rather than calling a moving reusable workflow; its exact file hash and
config commit are recorded in each provenance JSON.

`.github/workflows/build.yml` owns the compatible MoErgo build commands at
`ce69e85f585c724142aae37ddf8a7e019ff19e93`, pins every action to a full SHA,
and uses the baseline compiler image by digest for matrix parsing and compilation.
The hosted Ubuntu runner, Docker execution, and artifact service remain external
infrastructure. These pins establish input identity. The comparison below verifies
byte identity for two tested builds; compare UF2 checksums again after changes.

Each downloaded `firmware` archive includes both board-specific UF2s,
`SHA256SUMS`, and a `provenance-<board>.json` for each half. Metadata records the
config commit, workflow ref/SHA/file hash, action SHAs, container digest, board and
shield, tool versions, run ID/attempt/URL, source graph hashes, and UF2 checksum.
`west-frozen-<board>.yml` freezes actual active checkouts;
`west-resolved-<board>.yml` also records pinned optional projects disabled by West's
group filters. CI compares both graphs and the build identities between halves
before publishing the final archive; either missing UF2 fails packaging.

Download the combined **`firmware`** artifact for flashing. The per-half artifacts
are named `artifact-glove80_lh` and `artifact-glove80_rh`; their files also appear
in the combined archive with these exact names:

| Half | UF2 to flash | Frozen manifest retained alongside it |
|---|---|---|
| Left / central | `raw_hid_adapter-glove80_lh-zmk.uf2` | `west-frozen-glove80_lh.yml` |
| Right / peripheral | `glove80_rh-zmk.uf2` | `west-frozen-glove80_rh.yml` |

The left filename includes the `raw_hid_adapter` shield. Keep that name in hand-test
instructions; it identifies the central firmware with the visualizer endpoint.

Both halves built successfully in main run `38645294885` and
[PR #20 run 38643864962](https://github.com/kdelacruz94/glove80-config/actions/runs/38643864962).
Their firmware inputs and per-half UF2 SHA-256 hashes are identical:

```text
b94637bb5a115baff4a9545a68b37890bb70d758560fad0a6fb97b79bb7d9eb3  raw_hid_adapter-glove80_lh-zmk.uf2
5cbd91b3efd2bdf4a103079a2d4d6097378b864f52a260a5e32bd76c28f9099e  glove80_rh-zmk.uf2
```

This pin/artifact audit changes documentation only and requires no additional
hardware testing. Existing RGB and visualizer hardware checks remain as documented
in their sections; matching hashes do not establish those features' behavior.

After extracting an archive, verify its UF2s with `sha256sum -c SHA256SUMS`.
To also check metadata, both graphs, and agreement between halves, run
`python3 scripts/firmware_provenance.py verify <extracted-directory>` from this repo.
Local checks are `python3 scripts/check_layout_json.py`,
`python3 scripts/check_keymap_semantics.py`,
`python3 -m unittest discover -s scripts -p 'test_*.py'`, and `actionlint` when installed.
The actual firmware acceptance check remains the two CI board builds.

`check_keymap_semantics.py` gates the board builds. It checks what compiling cannot:
80 bindings per layer, keymap/export binding, combo, macro and custom-section sync,
one UUID across the export, `glove80.conf` and this README, a keyboard-only way back
to QWERTY from every persistent mode (and a `&to 0` reset combo covering it), that a
`&to`-selected base never masks an overlay held from it (home-row helpers excepted by
design), that Magic sits above and is reachable from every mode it selects, and that
the "Layer precedence" table matches keymap order. Per-key RGB presence is
checked after each board build by `check_rgb_build.py`. Known failures awaiting a fix are listed in its `PENDING` table
with the owning card; once a fix lands the entry fails as stale until it is deleted.

## Two traps worth remembering

**Build from MoErgo's fork, not upstream ZMK.** The `glove80_lh` / `glove80_rh`
boards exist only in `moergo-sc/zmk`. The build commands must retain MoErgo's compatible
workflow path — `zmkfirmware/zmk@main` has moved to Zephyr 4.1 hardware-model-v2 and dies
with `KeyError: 'qualifiers'` on these boards, after compiling most of the tree.
MoErgo's own template repo still points at zmkfirmware and is stale for this reason;
the config that actually builds green is
[ovandongen/glove80-zmk-config-west](https://github.com/ovandongen/glove80-zmk-config-west).

**`&kp` shift is `LSHFT`/`RSHFT`.** `LSFT`/`RSFT` are modifier-application tokens,
valid only inside compound bindings like `&mt RSFT X` or `LS(...)`. A standalone
`&kp RSFT` fails editor validation. When writing new bindings, copy keycode tokens
from existing valid ones in this file rather than guessing.

## Visualizer

On-screen layer tracking needs the Raw HID endpoint (usage page `0xFF60`, usage
`0x61`), which **stock editor-built firmware does not expose** — hence the
`zmk-raw-hid` + `zmk-hid-viz` modules and the `raw_hid_adapter` shield on the
central (left) half. Firmware from this repo supports MoergoLayerViz v2.x; editor
firmware is limited to v1.2.4, which is one-way and cannot track layers.

`config/glove80.conf` keeps pointing enabled on both halves. Raw HID, visualizer
reporting, and the config ID live in `config/glove80_lh.conf`: Raw HID depends on
the central role, so assigning these settings on the right half causes Kconfig
dependency warnings. The pinned firmware loads both the shared and board-specific
configuration files.

`zmk-raw-hid` is pulled from **ovandongen's fork**, not zzeneg upstream, for a
static-HID-report-buffer fix that upstream lacks.

### Point the viz at the repo file, not a Downloads export

MoergoLayerViz reads a layout JSON for its key labels. Select **this repo's**
copy manually, so it stays aligned with what CI flashes:

1. Use the toolbar's **Load layout JSON** button and choose
   `layout/V52-Everforest-QWERTY.json` from the checkout matching the flashed build.
   If the app is on another machine, download that JSON from the same commit.
   The current default-branch copy is available at
   [this raw URL](https://raw.githubusercontent.com/kdelacruz94/glove80-config/main/layout/V52-Everforest-QWERTY.json).
   The inspected app opens local files; download the URL before selecting it.
2. Confirm Glove80 is selected and the expected layer names and key labels appear.
3. After updating the matching firmware and JSON, use the toolbar's **Refresh**
   button to reload the file. The app remembers the selected path per keyboard
   profile; moving the file requires selecting it again.

After a keymap change, refresh it by pushing the `config/glove80.keymap` +
`layout/*.json` pair (they change in the same commit — see `AGENTS.md`) and
reloading the viz. A one-off editor export sitting in `Downloads` is not a source:
it goes stale the moment the next binding lands.
On the home desktop, [docs/viz-layout-install.md](docs/viz-layout-install.md) replaces
that `Downloads` copy with links into a checkout's `layout/` via
`scripts/install_viz_layout.py`, including PR-worktree previews and rollback.

### Config-ID limitation and host compatibility

The pinned Raw HID module uses **32-byte reports**. The pinned visualizer module's
legacy `0xFB` query returns a single `0xFA` report with at most 31 ID bytes: this
layout's 36-character UUID becomes `15da8b74-bc9e-47fe-8334-34ea6d2`.
That is not the full layout ID. Keep the full UUID in the config; shortening it
would lose its correspondence with the editor export.

The same pinned firmware already supports full IDs through `0xF9` manifest queries
and `0xF8` continuation reports, with a six-byte header and 26-byte chunks at the
existing report size ([legacy response](https://github.com/ovandongen/zmk-hid-viz/blob/6a28994f93aac00d32200ed975ec441736e7d98f/src/command_handler.c#L65),
[manifest framing](https://github.com/ovandongen/zmk-hid-viz/blob/6a28994f93aac00d32200ed975ec441736e7d98f/src/capabilities.h#L90)).
`HID_VIZ_MANIFEST` defaults to enabled when visualizer reporting is enabled.

Host source checked on 2026-10-13: MoergoLayerViz at
`5e5b7911f8676525674a2d6a49f2b3df9abff60b`, with its protocol submodule at
`c63590c54329a9d4a5cde380d4cfb757d42eefd0`, has no manifest query or continuation
parser. Its [protocol constants](https://github.com/ovandongen/zmk-hid-protocol/blob/c63590c54329a9d4a5cde380d4cfb757d42eefd0/src/ZmkHidProtocol/Protocol/HidConstants.cs)
fix reports at 32 bytes and support the legacy ID query; the app exposes that
query only in its [diagnostic plumbing](https://github.com/ovandongen/moergo-layer-viz/blob/5e5b7911f8676525674a2d6a49f2b3df9abff60b/src/MoergoLayerViz.App/ViewModels/MainWindowViewModel.cs#L734).
The Settings [Testing tab is hidden](https://github.com/ovandongen/moergo-layer-viz/blob/5e5b7911f8676525674a2d6a49f2b3df9abff60b/src/MoergoLayerViz.App/Views/SettingsWindow.axaml#L484)
in that source (`IsVisible="False"`), so a normal build need not expose the query.
Layout loading uses a local file picker and a saved path, with no UUID-based
automatic matching ([file picker](https://github.com/ovandongen/moergo-layer-viz/blob/5e5b7911f8676525674a2d6a49f2b3df9abff60b/src/MoergoLayerViz.App/App.axaml.cs#L194)).

Full-ID retrieval and matching-layout selection are therefore **unresolved host
integration work**. A future host implementation could consume the existing
manifest chunks without enlarging reports. This config preserves the HID report
size, usage IDs, UUID, dependency pins, and wire protocol. Source inspection and
CI builds do not verify USB behavior: after flashing both matching UF2s, check
manual loading, live layer/key tracking on each hand, the saved path after an app
restart, and, if diagnostics are exposed, the truncated config ID. No end-to-end automatic selection or
hardware test has been performed for this change.
