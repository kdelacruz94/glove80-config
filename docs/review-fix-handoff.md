# Handoff: Glove80 config fixes

**Status: finished.** Kept as history. Its layer numbers and line references describe the old
commit below, not the current keymap.

**Repository:** `glove80-config` (paths relative to the checkout root)

**Reviewed commit:** `8f4979f`

**Request:** Create prioritized cards and dispatch implementation, validation, and documentation updates.

## Context

The reviewed config passes CI, but compilation misses several layer-resolution problems. Review found matching JSON/keymap exports: **31 layers, 2,480 bindings**, matching custom DTS sections, and matching UUID.

**No config files were changed during review. No hardware testing or fresh local firmware build was performed.** Reverify findings against the current branch and dependency revisions before implementing. Line references below refer to the reviewed commit.

## Card 1 — Prevent keyboard lockout

**Priority: P1; dispatch first**

Affected:
- `config/glove80.keymap:1260–1273`
- `config/glove80.keymap:10781–10847`

Placeholder layers 25–29 disable nearly every key. Their Magic key activates layer 23, which they mask. Emergency base-reset combos only allow layers 0–26, excluding Excel_TBD, LoL, and Gaming_TBD.

**Work**
- Give every persistent mode a reliable QWERTY escape.
- Extend emergency reset coverage to all persistent modes.
- Remove unfinished modes from Magic’s selectors until usable.

**Acceptance**
- Every selectable persistent mode can return to QWERTY using the keyboard alone.
- No selectable mode disables typing without a working escape.
- JSON and keymap remain synchronized.

## Card 2 — Correct layer precedence

**Priority: P1; depends on Card 1**

ZMK resolves higher-numbered active layers first:
- Maple 24 and placeholders 25–29 mask Magic 23.
- Maple masks its inherited Mouse/Symbol/System/Lower overlays.
- Excel 17 masks lower overlays where Excel is nontransparent.
- Typing 1 cannot override higher persistent modes.

**Work**
- Define and document intended precedence.
- Reorder persistent bases below their intended overlays; place Magic above selectable modes.
- Audit all numeric references, combo restrictions, behavior parameters, and RGB layer IDs.

**Acceptance**
- Test Magic switching from every implemented persistent mode.
- Test intended overlays against each applicable base.
- Confirm Typing behavior is either functional or explicitly restricted by design.
- Preserve existing bindings unless a change is necessary and documented.

## Card 3 — Restore or explicitly defer Everforest RGB

**Priority: P1; firmware decision required**

Affected: `config/glove80.keymap:113`, `config/west.yml`.

The RGB block is silently excluded when `rgb_colors.h` is absent. Reviewed MoErgo `main` lacks the required per-key implementation.

**Work**
- Identify a compatible firmware revision supporting per-key RGB and both HID modules.
- Add validation preventing silent feature omission.
- If no compatible revision exists, document the limitation and present options rather than blindly enabling a flag.

**Acceptance**
- Generated devicetree contains the expected `underglow-layer` node if RGB support is implemented.
- Both halves build.
- Hardware RGB verification is recorded as completed or outstanding.
- Preserve board brightness safety limits.
- If deferred, explicitly document the unsupported feature and the decision needed.

## Card 4 — Fix visualizer configuration

**Priority: P2**

Affected: `config/glove80.conf`, HID modules, README.

The legacy config-ID response has only 31 payload bytes; the UUID has 36 characters. Shared HID settings also produce dependency warnings on the peripheral.

**Work**
- Verify the host application’s full-ID manifest/chunking support.
- Fix the supported firmware/host path, or document manual selection.
- Do not change report size without checking host compatibility.
- Move central-only HID settings into `config/glove80_lh.conf`.

**Acceptance**
- Verify full-ID retrieval and matching-layout selection end to end, or explicitly document manual selection and the unresolved integration limitation.
- Right-half HID dependency warnings are eliminated.

## Card 5 — Clarify AI-thumb behavior and macro assumptions

**Priority: P2**

Affected: `config/glove80.keymap:10189–10199`, AI layer, README.

After the 200 ms hold timer resolves, position 75 activates AI even when the next key is outside its positional trigger list. Such keys may become `&none`, not shifted letters.

**Work**
- Correct claims that same-hand Shift is always preserved.
- Document the other dedicated Shift and macro prerequisites: correct focus, composer state, supported host versions.
- Propose—not silently impose—a separate AI trigger or independent timing changes if needed.

**Acceptance**
- Test tap, fast same-hand chord, long hold, and rapid tap-then-hold.
- Document expected outcomes and remaining hardware checks.

## Card 6 — Make builds reproducible and correct artifact docs

**Priority: P2; finalize pins after dependency-changing cards**

Affected: `config/west.yml`, workflow, build matrix, README.

**Work**
- Pin tested firmware/module/workflow SHAs.
- Retain a frozen West manifest with artifacts.
- Correct the left artifact name to `raw_hid_adapter-glove80_lh-zmk.uf2`, or explicitly normalize it through `artifact-name`.

**Acceptance**
- Both halves build from pinned dependencies.
- README filenames match actual artifacts.

## Card 7 — Add semantic regression checks

**Priority: P2; start alongside Card 1**

Add automated checks for:
- 80 bindings per layer.
- JSON/keymap/custom-DTS consistency.
- UUID consistency.
- Persistent-mode recovery.
- Intended overlay precedence.
- Required RGB feature presence.

Replace brittle numeric combo lists with named groups where practical.

**Acceptance:** Checks catch the reviewed failures and run before firmware builds.

## Card 8 — Prune unused features

**Priority: P3; after correctness fixes**

Remove or conditionally compile unused World/Emoji definitions, approximately 6,000 lines.

**Acceptance**
- No active binding loses a dependency.
- Both exports stay synchronized.
- Both halves build.
- Record warning-count and flash/RAM comparisons.

## Dispatch and completion rules

- Use small, reviewable PRs with explicit card dependencies.
- Do not upgrade firmware blindly or redesign ergonomics without approval.
- Require automated checks and both-half CI builds.
- Separate **verified behavior** from **hardware testing still required**.
- Final report: cards completed, decisions needed, dependency SHAs, artifact names, and outstanding hardware checks.
