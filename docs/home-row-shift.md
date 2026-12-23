# Home-row Shift (f/j)

The base f/j keys (positions 38/41, left/right C2R4) hold Shift. Only their
active `left_index` / `right_index` behaviors receive this tuning; the other
home-row modifiers keep their existing settings.

| ZMK setting | Value | Effect |
|---|---|---|
| `flavor` | `tap-preferred` | An overlapping or nested letter tap cannot select Shift before the timer. |
| `tapping-term-ms` | 200 | Activate Shift after a deliberate hold, matching Ctrl's calm feel (210 ms) and staying above normal typing dwell. |
| `require-prior-idle-ms` | 0 | No mid-flow lockout: holding f/j deliberately right after Space or mid-word still activates Shift. |
| `quick-tap-ms` | 0 | No additional same-key repeat guard. |
| `hold-trigger-key-positions` | opposite hand | Opposite-hand keys allow timeout Shift; a same-hand key released before 200 ms forces a tap. |
| `hold-trigger-on-release` | enabled (true) | Wait for release (matching Ctrl/Alt/Win) so held same-hand Shift and multi-mod chords (`F+D`, `J+K`, `J+Enter`) activate across the timer. |

PR #10's `hold-preferred` setting selected Shift on an opposite-hand press.
PR #13's `balanced` setting instead selected Shift on an opposite-hand release:
`f-down → o-down → o-up → f-up` could still produce `O`, losing f.
PR #16 switched to `tap-preferred` at 400 ms (too sluggish for deliberate
`Quality` / `Inventory`), PR #17 lowered the timer to 150 ms, and PR #35
lowered prior idle to 100 ms. In practice, 150 ms still sat inside lingering
index-finger dwell during fast typing, while omitting `hold-trigger-on-release`
vetoed deliberate same-hand Shift and Shift-first multi-mod chords (`F+D`,
`J+K`, `J+Enter`) and the 100 ms prior-idle guard still locked out deliberate
mid-flow Shift even on long holds.

The current tuning keeps `tap-preferred`, raises the timer to **200 ms**
(comparable to `D`/`K` Ctrl at 210 ms), restores `hold-trigger-on-release`, and
sets `require-prior-idle-ms` to **0 ms**. Because 200 ms sits above normal
typing dwell, fast staggered and nested rolls stay lowercase without needing a
prior-idle lockout; restoring `hold-trigger-on-release` lets deliberately held
same-hand keys and multi-mod chords register across the timer while a same-hand
key that finishes before 200 ms still vetoes Shift.

**Deliberate Shift:** hold f/j for at least **200 ms** (no prior pause needed),
then press or release the target in either order. Holding f/j together with a
same-hand modifier (`F+D` Ctrl+Shift, `J+K`) or same-hand key (`J+Enter`,
`J+Tab`, `f+r`, `j+u`) across 200 ms activates Shift, as does Shift-click once
Shift activates. Any f/j + letter roll released before 200 ms stays lowercase.

This is a timing distinction, not a way to infer intention. Any f/j held
**at least 200 ms** without a same-hand key releasing first selects Shift,
losing f/j (for example, a slow `for` held past 200 ms becomes `Or`/`OR`, and a
lingering word-final `f` held 200 ms or longer in `if`/`of`/`off` is lost).
Rolls that release f/j before 200 ms stay lowercase in either release order,
including `f`/`j` dwells through 170 ms across all tested gaps (60 to 180 ms)
in the host replay.

The behavior was checked against the [pinned MoErgo hold-tap source](https://github.com/moergo-sc/zmk/blob/ce69e85f585c724142aae37ddf8a7e019ff19e93/app/src/behaviors/behavior_hold_tap.c)
and its [matching documentation](https://github.com/moergo-sc/zmk/blob/ce69e85f585c724142aae37ddf8a7e019ff19e93/docs/docs/keymaps/behaviors/hold-tap.mdx).
Run `python3 scripts/check_home_row_shift.py` to replay the actual pinned C
implementation with host event/timer adapters. It uses the copy in
`scripts/fixtures/behavior_hold_tap.c`, which CI compares with the source it builds, and
reads the settings after the C preprocessor has run, so they are the ones the firmware
gets. It also rejects any hold time outside 100-500 ms. The replay excludes other
behaviors, transport/scanning, Zephyr scheduling, and real HID reports; both CI
firmware builds and keyboard testing are still required.

After flashing **each half's matching UF2**, test in a plain text editor:

1. Hold j for ~200-250 ms and type `Quality`; repeat with f for `Inventory`.
   Try both release orders and try immediately after Space or mid-word
   (`camelCase`) with no pause. Expect no leading j/f and no mid-flow lockout.
2. Test deliberate held same-hand Shift and multi-mod chords: hold `F+D`
   (Ctrl+Shift) and `J+K` across 200 ms, plus `J+Enter`, `J+Tab`, `f+r`, `j+u`,
   and Shift-click. Expect Shift to activate cleanly.
3. Type `for just of off if fun jump` at normal and fast speeds; expect exact
   lowercase words with every f/j intact.
4. Overlap `f→o` and `j→w`, releasing f/j before 200 ms in each release order:
   expect `fo` and `jw`. Tap `f→r` or `j→u` where `r`/`u` releases before
   200 ms even if f/j lingers: expect `fr` and `ju`.

The calibration knobs are `HRM_SHIFT_TAPPING_TERM_MS` (200) and
`HRM_SHIFT_PRIOR_IDLE_MS` (0) near the top of the keymap and in the JSON's
`custom_defined_behaviors`. After any adjustment, run `scripts/sync_layout.py`, update
the expected results in `scripts/fixtures/home_row_shift.c`, rebuild, and repeat the
checklist.
