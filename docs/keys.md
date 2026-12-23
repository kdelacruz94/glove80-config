# Keys and host shortcuts

CI compares the key and combo tables with the keymap: positions, key names and what each
key sends. The Action and Works on columns are written by hand. Keys are named `C<column>R<row>`, with columns counted from the
index finger outward.

## Magic layer

Hold an outer bottom corner: position 64 or 79 on QWERTY, only 79 on Gaming, Maple, LoL,
`Bitwig` and `Bitwig_Keys`, only 64 on Factory. Excel has no Magic key: tap 46 or 68 to
leave Excel first. On `Bitwig_Keys`, tapping 79 also returns to `Bitwig`. Bluetooth clearing, restart and bootloader keys exist only here.

<!-- key-table: Magic complete -->
| Position | Key | Sends | Action |
|---|---|---|---|
| 1 | Left C5R1 | `to QWERTY` | Return to QWERTY |
| 5 | Right C2R1 | `&bt BT_CLR` | Forget the current Bluetooth pairing |
| 9 | Right C6R1 | `&bt BT_CLR_ALL` | Forget **every** Bluetooth pairing |
| 10 | Left C6R2 | `to Excel` | Excel |
| 11 | Left C5R2 | `to Bitwig` | Bitwig Studio |
| 22 | Left C6R3 | `to Gaming` | Gaming (WoW) |
| 23 | Left C5R3 | `to Maple` | Maple |
| 26 | Left C2R3 | `&rgb_ug RGB_BRI` | Underglow brighter |
| 27 | Left C1R3 | `&rgb_ug RGB_TOG` | Underglow on or off |
| 34 | Left C6R4 | `&bootloader` | Bootloader, **left** half |
| 35 | Left C5R4 | `&rgb_ug RGB_SPD` | Underglow effect speed |
| 36 | Left C4R4 | `&rgb_ug RGB_SAD` | Underglow saturation |
| 37 | Left C3R4 | `&rgb_ug RGB_HUD` | Underglow hue |
| 38 | Left C2R4 | `&rgb_ug RGB_BRD` | Underglow dimmer |
| 39 | Left C1R4 | `&rgb_ug RGB_EFF` | Next underglow effect |
| 45 | Right C6R4 | `&bootloader` | Bootloader, **right** half |
| 46 | Left C6R5 | `&sys_reset` | Restart the left half |
| 52 | Left T1 | `&bt_2` | Bluetooth device 3 |
| 53 | Left T2 | `&bt_3` | Bluetooth device 4 |
| 54 | Left T3 | `to Factory` | MoErgo factory layout on or off |
| 63 | Right C6R5 | `&sys_reset` | Restart the right half |
| 65 | Left C5R6 | `&out OUT_TOG` | Switch between USB and Bluetooth |
| 69 | Left T4 | `&bt_0` | Bluetooth device 1 |
| 70 | Left T5 | `&bt_1` | Bluetooth device 2 |
| 71 | Left T6 | `&out OUT_USB` | Use USB |

## Combos

Press the keys together, within 50 ms. The left and right thumbs differ: T1+T5, T2+T5 and
T3+T6 switch windows and tabs on the left but hold modifiers on the right.

<!-- combo-table -->
| Positions | Keys | Sends | Action | Works on |
|---|---|---|---|---|
| 53+54 | Left T2 + Left T3 | `&sk _GLOBE` | One-shot Win | QWERTY |
| 56+55 | Right T2 + Right T3 | `&sk _GLOBE` | One-shot Win | QWERTY |
| 52+53 | Left T1 + Left T2 | `&sk RALT` | One-shot AltGr | QWERTY |
| 57+56 | Right T1 + Right T2 | `&sk RALT` | One-shot AltGr | QWERTY |
| 53+70 | Left T2 + Left T5 | `&mod_tab_chord _A_TAB LAYER_Cursor` | Hold to switch windows with Alt+Tab | QWERTY |
| 56+73 | Right T2 + Right T5 | Win+Ctrl+Alt+Shift | Hold all four modifiers | QWERTY |
| 54+71 | Left T3 + Left T6 | `&mod_tab_chord _G_TAB LAYER_Cursor` | Hold to switch with Win+Tab | QWERTY |
| 55+72 | Right T3 + Right T6 | Ctrl+Shift | Hold for Ctrl and Shift | QWERTY |
| 52+70 | Left T1 + Left T5 | `&mod_tab_chord LCTL LAYER_Cursor` | Hold to switch tabs with Ctrl+Tab | QWERTY |
| 57+73 | Right T1 + Right T5 | Ctrl+Alt+Shift | Hold three modifiers | QWERTY |
| 52+69 | Left T1 + Left T4 | `&sticky_key_modtap LSFT LSFT` | One-shot Shift; hold for a normal Shift | QWERTY |
| 57+74 | Right T1 + Right T4 | `&sticky_key_modtap RSFT RSFT` | One-shot Shift; hold for a normal Shift | QWERTY |
| 69+70 | Left T4 + Left T5 | `&caps_word` | Capitals until the end of the word | QWERTY |
| 74+73 | Right T4 + Right T5 | `&caps_word` | Capitals until the end of the word | QWERTY |
| 52+69+70 | Left T1 + Left T4 + Left T5 | Caps Lock | Caps Lock | QWERTY |
| 57+74+73 | Right T1 + Right T4 + Right T5 | Caps Lock | Caps Lock | QWERTY |
| 70+71 | Left T5 + Left T6 | hold Typing | Hold for `Typing`: no home-row modifiers | QWERTY |
| 73+72 | Right T5 + Right T6 | hold Typing | Hold for `Typing`: no home-row modifiers | QWERTY |
| 58+75 | Right C1R5 + Right C2R6 | to Typing | Turn `Typing` on or off, after a 150 ms pause | QWERTY |
| 34+38 | Left C6R4 + Left C2R4 | Shift+F | Capital F with one hand, after a 100 ms pause | QWERTY |
| 34+37 | Left C6R4 + Left C3R4 | Ctrl+D | Ctrl+D with one hand, after a 100 ms pause | QWERTY |
| 34+35 | Left C6R4 + Left C5R4 | Win+A | Win+A with one hand, after a 100 ms pause | QWERTY |
| 34+36 | Left C6R4 + Left C4R4 | Alt+S | Alt+S with one hand, after a 100 ms pause | QWERTY |
| 52+53+54 | Left T1 + Left T2 + Left T3 | to QWERTY | Back to QWERTY | All except Gaming, Maple and Bitwig |
| 57+56+55 | Right T1 + Right T2 + Right T3 | to QWERTY | Back to QWERTY | All except Gaming, Maple and Bitwig |
| 78+79 | Right C5R6 + Right C6R6 | to QWERTY | Back to QWERTY | Gaming, Maple, Bitwig |
| 78+79 | Right C5R6 + Right C6R6 | Caps Lock, then to QWERTY | Back to QWERTY | Bitwig_Keys |

**One-handed Shift+F, Ctrl+D, Win+A and Alt+S.** Holding F, D, A or S gives that key's own
modifier, so the same hand cannot type the pair. Press `=` (position 34) together with the
letter instead. They work only when the previous key was at least 100 ms earlier, so they
stay out of the way during fast typing. After a pause, a single `=`, A, S, D or F (or N, for
the Typing toggle) can still take up to 50 ms to appear, while the keyboard waits for the
second key. To change the pause, edit `COMBO_AFTER_TYPING_MS`. The other way is the
mirrored key on the right hand: hold K (Ctrl) and press D.

## Terminal layer

Hold the **right C2R6 key** (position 75). The **left hand** navigates T3 Code and the
**right hand** sends its agent controls. Tapping that key is still a one-shot Right
Shift, and releasing returns to base.

Every key is one held chord, with no prefix. The chord contract lives in
`t3/keybindings.json` in the private `dotfiles` repo; change a chord there first, then
re-map the key here. Positions 22, 34, 47 and 51 use T3 Code's own defaults.

<!-- key-table: Terminal complete labels -->
| Position | Key | Sends | Action |
|---|---|---|---|
| 4 | Left C2R1 | F13 | Dictation, unchanged from the base layer |
| 11 | Left C5R2 | Ctrl+1 | Thread 1 |
| 12 | Left C4R2 | Ctrl+2 | Thread 2 |
| 13 | Left C3R2 | Ctrl+3 | Thread 3 |
| 14 | Left C2R2 | Ctrl+4 | Thread 4 |
| 15 | Left C1R2 | Ctrl+5 | Thread 5 |
| 22 | Left C6R3 | Ctrl+Alt+B | Show or hide the right panel |
| 23 | Left C5R3 | Ctrl+Shift+W | Settle thread |
| 24 | Left C4R3 | Ctrl+PageUp | Previous thread |
| 25 | Left C3R3 | Alt+K | Previous region |
| 26 | Left C2R3 | Ctrl+PageDown | Next thread |
| 27 | Left C1R3 | Ctrl+Shift+T | New thread |
| 28 | Right C1R3 | Ctrl+Shift+M | Model picker |
| 29 | Right C2R3 | Ctrl+Shift+A | Permissions mode |
| 30 | Right C3R3 | Ctrl+Shift+R | Effort |
| 31 | Right C4R3 | Ctrl+Shift+S | Stop turn |
| 32 | Right C5R3 | Ctrl+Shift+D | Diff panel |
| 34 | Left C6R4 | Ctrl+Shift+F | Search the project |
| 35 | Left C5R4 | Ctrl+Shift+P | Command palette |
| 36 | Left C4R4 | Alt+H | Previous region |
| 37 | Left C3R4 | Alt+J | Next region |
| 38 | Left C2R4 | Alt+L | Next region |
| 39 | Left C1R4 | Ctrl+Shift+S | Stop turn, same as position 31 |
| 40 | Right C1R4 | Ctrl+Shift+[ | Back |
| 41 | Right C2R4 | Ctrl+Shift+J | Show or hide the terminal |
| 42 | Right C3R4 | Ctrl+Shift+B | Sidebar |
| 43 | Right C4R4 | Ctrl+Shift+] | Forward |
| 44 | Right C5R4 | Ctrl+Shift+U | File picker |
| 47 | Left C5R5 | Ctrl+Alt+E | Maximize the right panel |
| 48 | Left C4R5 | Ctrl+Shift+E | Split terminal down (terminal focus only) |
| 49 | Left C3R5 | Ctrl+Shift+O | Split terminal right (terminal focus only) |
| 50 | Left C2R5 | Ctrl+Shift+U | File picker, same as position 44 |
| 51 | Left C1R5 | Ctrl+U | Usage (not from a focused terminal, where Ctrl+U clears the line) |

The two app keys on the base layer send `F17` for T3 Brief and `F16` for Flow Launcher.
System-layer app keys are deferred.

### Thumb timing and Shift

Position 75 uses a balanced hold-tap: a 200 ms hold selects Terminal;
the tap sends sticky one-shot Right Shift (expires after 500 ms unused).
The positional trigger list is the left hand plus the ten T3 Code positions
(28-32, 40-44). With `hold-trigger-on-release`, a right-hand key outside that
list must **release before the 200 ms timer** to force the Shift tap. The list
does not prevent a standalone long hold from activating Terminal. Once Terminal
is active, its `&none` keys swallow presses instead of producing shifted letters
(for example, M at position 59). Even a same-hand key pressed before the timer
can be swallowed if it remains held across the timer.

For ordinary held Shift, use the dedicated left C6R5 key (position 46): tap for
sticky one-shot Left Shift, hold at least 200 ms for traditional Left Shift.
It has no layer action. For a one-shot Shift with no timing, chord T1+T4 on
either hand (Esc + Backspace on the left, Enter + Space on the right) and then
type the letter; holding the chord works as a normal Shift. [Combos](#combos) lists them all. The f/j home-row Shifts are another option; their
200 ms timer and hold behavior are described in [home-row-shift.md](home-row-shift.md).

These are expected outcomes from the configured behavior and pinned hold-tap
implementation; physical keyboard confirmation is still required. Start each
isolated test on QWERTY with no modifiers held and at least 300 ms since the
previous thumb press (except the rapid-repeat test).

Use M, not N: after a pause, position 75 and N together toggle Typing.

| Gesture | Expected outcome |
|---|---|
| Tap position 75, release before 200 ms, then tap M within 500 ms | One-shot Shift produces `M`; the following M is lowercase. Terminal stays inactive. |
| Fast same-hand chord: hold 75, press and release M, then release 75, all before 200 ms | Produces `M` via the Shift tap; Terminal stays inactive. This guarantee excludes the ten T3 Code positions. |
| Long hold: hold 75 alone past 200 ms, then press M | Terminal activates; M is `&none` and produces nothing. Release 75, then M works normally. A mapped Terminal key sends its documented chord instead. |
| Rapid tap-then-hold: tap 75, press it again within 300 ms of the first **press**, and hold past 200 ms | The 300 ms `quick-tap-ms` guard forces the second gesture to the Shift tap action; Terminal stays inactive. Waiting more than 300 ms before pressing again permits the normal long hold. |

### Macro prerequisites

These keys send keystrokes to the focused host application; they cannot check
focus, detect a composer, or wait for the host to become ready. Before using them,
apply `t3/keybindings.json` from `dotfiles` on that host
and focus the intended window. Release other modifiers and consume or let any sticky
Shift expire first; extra modifiers can change the chords. Use a disposable tab and
thread for checks, especially close/settle and stop.

The chords are unverified on real hardware. T3 Code ships weekly and appends new
defaults on startup, so a later default can take one of these chords back. Record the OS
and T3 Code version during the hand test; a green firmware build does not verify host
compatibility.

### Hardware hand test

- [ ] Tap: verify one-shot `M`, then lowercase `m`, and unused Shift expiry.
- [ ] Fast same-hand chord: verify `M` with M released before 200 ms; also
      hold M across the timer and confirm the documented suppression.
- [ ] Long hold: verify Terminal activates after 200 ms, M is suppressed,
      a mapped chord fires, and releasing 75 restores QWERTY typing.
- [ ] Rapid tap-then-hold: verify no Terminal activation within the 300 ms
      quick-tap window, then normal activation after waiting beyond it.
- [ ] Dedicated left Shift: verify its sticky tap and traditional held Shift
      without a layer change; check f/j separately with [its own tests](home-row-shift.md).
- [ ] Record the T3 Code version and confirm focus, selection/clipboard, composer
      readiness, modifier state, and representative actions against the chord contract.
- [ ] Try positions 22, 34, 39, 47, 50 and 51, which were remapped together.
- [ ] Combos: type `x=d` quickly and expect all three characters; pause, press `=` and D
      together, and expect Ctrl+D. Roll N into position 75 while typing and expect no mode change.

## Base-layer first row (positions 0 to 4)

<!-- key-table: QWERTY -->
| Position | Key | Sends | Action |
|---|---|---|---|
| 0 | Left C6R1 | Win+Ctrl+Alt+F11 | Monitor to DisplayPort. Needs a host binding |
| 1 | Left C5R1 | Win+Ctrl+Alt+F12 | Monitor to USB-C. Needs a host binding |
| 2 | Left C4R1 | F17 | T3 Brief. Needs a host binding |
| 3 | Left C3R1 | F16 | Flow Launcher. Set Flow's hotkey to `F16` on Windows |
| 4 | Left C2R1 | Win+Shift+S | Screenshot. Native on Windows; on CachyOS bind the chord to `grim`/`slurp` or `hyprshot` |

## T3 Brief

Tap the middle of the five top keys on the left half (C4R1, position 2),
between the second monitor key and the launcher. A single tap sends `F17`.
Bind it to the T3 Brief launcher on each host. Hyprland sees `code:195`
(`XF86Launch8`) on the US evdev map. Check that the recorder opens idle
and that plain `F13` still toggles dictation.

## Flow Launcher

Tap **left C3R1** (base position 3) to send `F16` directly (`&kp F16`), with
no hold-tap or timing. This key sits between T3 Brief and screenshot.

`F13` is dictation, `F14` is mute, and `F15` toggles MoErgoLayerViz. No existing
`F16` binding was found in the keymap, layout JSON, key tables, or the
repo's Windows/CachyOS host notes. Live OS bindings cannot be confirmed here:
the host configurations are outside this repo. On CachyOS, `dotfiles`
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
PowerToys module.** `&win_space` remains unchanged; [Win+Space](#winspace)
documents the legacy path until the remap is retired.

## Other base-layer shortcuts

<!-- key-table: QWERTY -->
| Position | Key | Sends | Action |
|---|---|---|---|
| 5 | Right C2R1 | F15 | Show or hide MoErgoLayerViz |
| 6 | Right C3R1 | Win+Ctrl+Left | Previous workspace |
| 7 | Right C4R1 | Win+Shift+F | Host shortcut |
| 8 | Right C5R1 | Win+Alt+] | Host shortcut (`oem_6` on Windows) |
| 9 | Right C6R1 | Win+Ctrl+Right | Next workspace |
| 10 | Left C6R2 | Ctrl+Shift+P | T3 Code command palette |
| 21 | Right C6R2 | Ctrl+Shift+K | T3 Code palette |
| 22 | Left C6R3 | F13 | Dictation |

Positions 10 and 21 need the Terminal layer's host contract (above). Mute lives on the **Function**
layer (position 45, `F14`) and still needs one. On Windows remap `F14` to `Volume Mute` with [PowerToys Keyboard
Manager](https://learn.microsoft.com/en-us/windows/powertoys/keyboard-manager)
(PowerToys must stay running). On CachyOS, `dotfiles` binds it to
Noctalia's output mute, under the Linux key name in the next section. These
bindings belong in the host configs, outside this repo.

## CachyOS: F13 to F17 need Linux key names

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

The binds live in `dotfiles/cachyos/desktop/hypr/config/keybinds.lua`.
Windows is unaffected: Handy, PowerToys, Flow Launcher and MoErgoLayerViz see the
real F-keys there.

## Monitor input switching

Positions 0 and 1 are **absolute**, not a toggle: each one sets the monitor to one
fixed input, so the same key does the same thing from either machine. Set both up on
**each** machine that drives the monitor (work desktop and work laptop).

1. Put [ControlMyMonitor](https://www.nirsoft.net/utils/control_my_monitor.html)
   (portable, no installer) in `%LOCALAPPDATA%\ControlMyMonitor\ControlMyMonitor.exe`.
2. Read the input values **once**, with the monitor on each input in turn:
   `ControlMyMonitor.exe /GetValue "<monitor-id>" 60`. VCP code `0x60` is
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

## Win+Space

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
